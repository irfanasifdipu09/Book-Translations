#!/usr/bin/env python3
"""Convert a Bengali study-guide book folder into JSON for the reading website.

Example:
    python3 tools/md_to_book_json.py \
        --book-dir the-alchemist-bn \
        --id the-alchemist-bn \
        --title-bn "অ্যালকেমিস্ট" \
        --title-en "The Alchemist" \
        --author "Paulo Coelho" \
        --type study_companion \
        --language bn \
        --age-group "12+" \
        --minutes-per-section 8 \
        --accent-color "#C9A227" \
        --short-description-bn "..."

It reads:
    <book-dir>/study_guide/guide_*.md   (sections)
    <book-dir>/STYLE_AND_GLOSSARY.md    (glossary, optional)

It writes:
    <out-dir>/catalog.json
    <out-dir>/books/<id>/meta.json
    <out-dir>/books/<id>/glossary.json
    <out-dir>/books/<id>/sections/<section-id>.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

BENGALI_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
DEFAULT_OUT_DIR = "public/data"

CATALOG_FIELDS = [
    "id",
    "titleBn",
    "titleEn",
    "author",
    "type",
    "language",
    "ageGroup",
    "totalSections",
    "estimatedMinutesPerSection",
    "accentColor",
    "shortDescriptionBn",
]

REQUIRED_META_FIELDS = [
    "id",
    "titleBn",
    "titleEn",
    "author",
    "type",
    "language",
    "ageGroup",
    "estimatedMinutesPerSection",
    "accentColor",
    "shortDescriptionBn",
]


def to_bengali_number(value: int) -> str:
    return str(value).translate(BENGALI_DIGITS)


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")


def split_paragraphs(text: str) -> list[str]:
    """Split markdown body text into clean paragraphs (one string each)."""
    paragraphs = []
    for raw in re.split(r"\n\s*\n", text.strip()):
        lines = []
        for line in raw.splitlines():
            line = line.strip()
            if line.startswith(">"):
                line = line.lstrip(">").strip()
            if line:
                lines.append(line)
        if lines:
            paragraphs.append(" ".join(lines))
    return paragraphs


def split_table_row(line: str) -> list[str]:
    parts = re.split(r"(?<!\\)\|", line.strip())
    parts = [p.replace("\\|", "|").strip() for p in parts]
    if parts and parts[0] == "":
        parts = parts[1:]
    if parts and parts[-1] == "":
        parts = parts[:-1]
    return parts


def is_separator_row(cells: list[str]) -> bool:
    return bool(cells) and all(re.fullmatch(r":?-{2,}:?", c) for c in cells)


def parse_word_helper(body: str) -> list[dict]:
    items = []
    for line in body.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = split_table_row(line)
        if not cells or is_separator_row(cells):
            continue
        if cells[0].lower() in ("english", "ইংরেজি শব্দ", "ইংরেজি শব্দ / বাক্যাংশ"):
            continue
        if cells[0].startswith("ইংরেজি"):
            continue
        en = cells[0].strip()
        bn = cells[1].strip() if len(cells) > 1 else ""
        hint = " ".join(c.strip() for c in cells[2:] if c.strip())
        if not en:
            continue
        items.append({"en": en, "bn": bn, "hintBn": hint})
    return items


def parse_key_idea_and_questions(body: str) -> tuple[str, list[str]]:
    parts = re.split(r"\*\*ভাবো তো[^\*]*\*\*", body, maxsplit=1)
    key_part = parts[0]
    question_part = parts[1] if len(parts) > 1 else ""
    key_idea = "\n\n".join(split_paragraphs(key_part))

    questions: list[str] = []
    for line in question_part.splitlines():
        match = re.match(r"^\s*\d+[\.\)]\s+(.*)$", line)
        if match:
            questions.append(match.group(1).strip())
        elif questions and line.strip():
            questions[-1] += " " + line.strip()
    return key_idea, questions


def parse_guide(path: Path) -> dict:
    number_match = re.search(r"(\d+)", path.stem)
    if not number_match:
        raise ValueError(f"Cannot read a guide number from file name: {path.name}")
    number = int(number_match.group(1))

    text = read_text(path)
    lines = text.splitlines()

    heading = next((l[2:].strip() for l in lines if l.startswith("# ")), None)
    if heading:
        if "—" in heading:
            label_bn, title_bn = [p.strip() for p in heading.split("—", 1)]
        else:
            label_bn, title_bn = heading, heading
    else:
        label_bn = f"গাইড {to_bengali_number(number)}"
        title_bn = path.stem

    section_bodies: dict[str, list[str]] = {}
    current = None
    for line in lines:
        match = re.match(r"^##\s*([১২৩])\.\s*(.*)$", line)
        if match:
            current = match.group(1)
            section_bodies[current] = []
            continue
        if line.startswith("# ") and current is None:
            continue
        if current is not None:
            section_bodies[current].append(line)

    missing = [k for k in ("১", "২", "৩") if k not in section_bodies]
    if missing:
        raise ValueError(f"{path.name}: missing section(s): {', '.join(missing)}")

    story = split_paragraphs("\n".join(section_bodies["১"]))
    word_helper = parse_word_helper("\n".join(section_bodies["২"]))
    key_idea, questions = parse_key_idea_and_questions("\n".join(section_bodies["৩"]))

    return {
        "id": f"{number:02d}",
        "order": number,
        "labelBn": label_bn,
        "titleBn": title_bn,
        "storyParagraphs": story,
        "wordHelper": word_helper,
        "keyIdeaBn": key_idea,
        "questionsBn": questions,
    }


def parse_glossary(path: Path) -> list[dict]:
    """Extract two-column English/Bengali tables from STYLE_AND_GLOSSARY.md."""
    if not path.exists():
        return []

    terms: list[dict] = []
    seen: set[str] = set()
    current_heading = ""

    def note_for_heading(heading: str) -> str:
        if "নাম" in heading or "Name" in heading:
            return "চরিত্র ও জায়গার নামের বানান"
        if "শব্দকোষ" in heading or "Glossary" in heading:
            return "বইজুড়ে একই বাংলা প্রতিশব্দ"
        return "পরিভাষা"

    table: list[list[str]] = []

    def flush_table() -> None:
        nonlocal table
        if len(table) >= 2:
            header = [c.lower() for c in table[0]]
            if header and header[0] == "english" and len(header) > 1 and header[1].startswith("বাংলা"):
                note = note_for_heading(current_heading)
                for cells in table[1:]:
                    if not cells or not cells[0]:
                        continue
                    en = cells[0].replace("**", "").strip()
                    bn = cells[1].replace("**", "").strip() if len(cells) > 1 else ""
                    extra = " ".join(c.strip() for c in cells[2:] if c.strip())
                    if not en or not bn or en in seen:
                        continue
                    seen.add(en)
                    terms.append({"en": en, "bn": bn, "noteBn": extra or note})
        table = []

    for line in read_text(path).splitlines():
        stripped = line.strip()
        if stripped.startswith("## "):
            flush_table()
            current_heading = stripped[3:].strip()
            continue
        if stripped.startswith("|"):
            cells = split_table_row(stripped)
            if is_separator_row(cells):
                continue
            table.append(cells)
        else:
            flush_table()
    flush_table()
    return terms


def discover_guides(book_dir: Path) -> list[Path]:
    guide_dir = book_dir / "study_guide"
    if not guide_dir.is_dir():
        raise FileNotFoundError(f"Study guide folder not found: {guide_dir}")
    guides = list(guide_dir.glob("guide_*.md"))
    if not guides:
        raise FileNotFoundError(f"No guide_*.md files found in {guide_dir}")

    def sort_key(p: Path):
        match = re.search(r"(\d+)", p.stem)
        return (int(match.group(1)) if match else 10**6, p.name)

    return sorted(guides, key=sort_key)


def build_meta(args, existing_entry: dict | None, total_sections: int) -> dict:
    meta = {
        "id": args.id,
        "titleBn": None,
        "titleEn": None,
        "author": None,
        "type": None,
        "language": "bn",
        "ageGroup": None,
        "estimatedMinutesPerSection": None,
        "accentColor": None,
        "shortDescriptionBn": None,
    }
    if existing_entry:
        meta.update({k: v for k, v in existing_entry.items() if k in meta and v is not None})
    if args.meta_json:
        loaded = json.loads(read_text(Path(args.meta_json)))
        meta.update({k: v for k, v in loaded.items() if k in meta and v is not None})

    cli_values = {
        "id": args.id,
        "titleBn": args.title_bn,
        "titleEn": args.title_en,
        "author": args.author,
        "type": args.book_type,
        "language": args.language,
        "ageGroup": args.age_group,
        "estimatedMinutesPerSection": args.minutes_per_section,
        "accentColor": args.accent_color,
        "shortDescriptionBn": args.short_description_bn,
    }
    for key, value in cli_values.items():
        if value is not None:
            meta[key] = value

    meta["totalSections"] = total_sections
    missing = [f for f in REQUIRED_META_FIELDS if meta.get(f) in (None, "")]
    if missing:
        raise ValueError(
            "Missing book metadata: " + ", ".join(missing)
            + ". Pass them as CLI flags, --meta-json, or reuse an existing catalog id."
        )
    return {key: meta[key] for key in CATALOG_FIELDS}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--book-dir", required=True, help="Book folder, e.g. the-alchemist-bn")
    parser.add_argument("--out-dir", default=DEFAULT_OUT_DIR, help="Output data folder (default: public/data)")
    parser.add_argument("--id", help="Book id (default: book folder name)")
    parser.add_argument("--meta-json", help="Optional JSON file with catalog metadata fields")
    parser.add_argument("--title-bn")
    parser.add_argument("--title-en")
    parser.add_argument("--author")
    parser.add_argument("--type", dest="book_type")
    parser.add_argument("--language")
    parser.add_argument("--age-group")
    parser.add_argument("--minutes-per-section", type=int)
    parser.add_argument("--accent-color")
    parser.add_argument("--short-description-bn")
    parser.add_argument("--catalog-id", help="Catalog id to reuse/update (default: same as --id)")
    args = parser.parse_args(argv)

    book_dir = Path(args.book_dir)
    if not book_dir.is_dir():
        print(f"ERROR: book folder not found: {book_dir}", file=sys.stderr)
        return 1
    args.id = args.id or book_dir.name
    catalog_lookup_id = args.catalog_id or args.id
    out_dir = Path(args.out_dir)
    catalog_path = out_dir / "catalog.json"

    guides = discover_guides(book_dir)
    sections = [parse_guide(path) for path in guides]

    catalog: list[dict] = []
    existing_entry = None
    if catalog_path.exists():
        loaded = json.loads(read_text(catalog_path))
        if not isinstance(loaded, list):
            raise ValueError(f"{catalog_path} must contain a JSON array")
        catalog = loaded
        for entry in catalog:
            if entry.get("id") == catalog_lookup_id:
                existing_entry = entry
                break

    meta_entry = build_meta(args, existing_entry, len(sections))

    # Write catalog.json (replace matching entry or append).
    replaced = False
    for index, entry in enumerate(catalog):
        if entry.get("id") == meta_entry["id"]:
            catalog[index] = meta_entry
            replaced = True
            break
    if not replaced:
        catalog.append(meta_entry)
    write_json(catalog_path, catalog)

    book_out = out_dir / "books" / args.id
    sections_out = book_out / "sections"
    sections_out.mkdir(parents=True, exist_ok=True)

    plain_meta = {
        "id": args.id,
        "titleBn": meta_entry["titleBn"],
        "titleEn": meta_entry["titleEn"],
        "author": meta_entry["author"],
        "type": meta_entry["type"],
        "language": meta_entry["language"],
        "ageGroup": meta_entry["ageGroup"],
        "totalSections": meta_entry["totalSections"],
        "estimatedMinutesPerSection": meta_entry["estimatedMinutesPerSection"],
        "accentColor": meta_entry["accentColor"],
        "shortDescriptionBn": meta_entry["shortDescriptionBn"],
        "sections": [
            {
                "id": s["id"],
                "order": s["order"],
                "labelBn": s["labelBn"],
                "titleBn": s["titleBn"],
            }
            for s in sections
        ],
    }
    write_json(book_out / "meta.json", plain_meta)

    glossary_path = book_dir / "STYLE_AND_GLOSSARY.md"
    glossary = parse_glossary(glossary_path)
    write_json(book_out / "glossary.json", glossary)

    written = set()
    for section in sections:
        write_json(sections_out / f"{section['id']}.json", section)
        written.add(f"{section['id']}.json")

    for stale in sections_out.glob("*.json"):
        if stale.name not in written:
            stale.unlink()

    print(f"Book:            {args.id}")
    print(f"Sections:        {len(sections)}")
    print(f"Word helper:     {min(len(s['wordHelper']) for s in sections)}–{max(len(s['wordHelper']) for s in sections)} items per section")
    print(f"Glossary terms:  {len(glossary)}")
    print(f"Catalog:         {catalog_path}")
    print(f"Book output:     {book_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
