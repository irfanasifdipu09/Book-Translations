#!/usr/bin/env python3
"""Validate the generated book JSON library (public/data).

Checks:
  * every JSON file parses;
  * catalog.json, meta.json, sections/*.json and glossary.json match the schema;
  * section counts match between catalog.json, meta.json and section files;
  * every section has non-empty storyParagraphs, 12–18 wordHelper items,
    non-empty keyIdeaBn, and exactly 2 questionsBn;
  * every dictionary.json (when present) has the exact entry schema, unique
    'en', valid levels and section ids, non-empty text fields;
  * no stray non-Bengali foreign characters in any JSON file;
  * strict allowlist scan for Bengali fields (bn, explainBn, exampleBn, pronBn):
    only Bengali script, spaces, basic punctuation/quotes/dashes and digits.

Exit code 0 = all checks passed, 1 = at least one problem.
"""
from __future__ import annotations

import argparse
import json
import sys
import unicodedata
from pathlib import Path

DEFAULT_DATA_DIR = "public/data"

CATALOG_REQUIRED = [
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

# Bengali danda (U+0964) is the standard Bengali full stop.
# ZWNJ / ZWJ (U+200C / U+200D) are valid Bengali orthography characters.
# Typographic punctuation (dashes, quotes, ellipsis, bullets) is allowed.
ALLOWED_NON_BENGALI_CHARS = {
    "\u0964", "\u200c", "\u200d",  # danda, ZWNJ, ZWJ
    "\u2013", "\u2014", "\u2018", "\u2019", "\u201c", "\u201d",  # – — ‘ ’ “ ”
    "\u2026", "\u00b7", "\u2022",  # … · •
}


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


# Strict allowlist for Bengali text fields: no other script is allowed.
BENGALI_FIELD_ASCII = set(".,!?;:'\"()-/+%") | set("0123456789")
# Bengali field punctuation: danda, ZWNJ, ZWJ, dashes, curly quotes, ellipsis.
BENGALI_FIELD_SYMBOLS = {
    "\u0964", "\u200c", "\u200d",
    "\u2013", "\u2014", "\u2018", "\u2019", "\u201c", "\u201d",
    "\u2026", "\u00b7", "\u2022",
}

DICTIONARY_KEYS = [
    "en", "pos", "pronBn", "bn", "explainBn",
    "exampleEn", "exampleBn", "level", "sections", "freq",
]
DICTIONARY_LEVELS = {"core", "hard"}


def find_disallowed_in_bengali(text: str) -> dict[str, int]:
    """Strict scan for Bengali fields: flag any char outside the allowlist."""
    bad: dict[str, int] = {}
    for ch in text:
        code = ord(ch)
        if ch in " \n\r\t":
            continue
        if 0x0980 <= code <= 0x09FF:  # Bengali block
            continue
        if ch in BENGALI_FIELD_ASCII or ch in BENGALI_FIELD_SYMBOLS:
            continue
        bad[ch] = bad.get(ch, 0) + 1
    return bad


def find_foreign_chars(text: str) -> dict[str, int]:
    bad: dict[str, int] = {}
    for ch in text:
        code = ord(ch)
        if ch in "\n\r\t":
            continue
        if 0x20 <= code <= 0x7E:
            continue
        if 0x0980 <= code <= 0x09FF:  # Bengali block
            continue
        if ch in ALLOWED_NON_BENGALI_CHARS:
            continue
        bad[ch] = bad.get(ch, 0) + 1
    return bad


def is_non_empty_str(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data-dir", default=DEFAULT_DATA_DIR)
    args = parser.parse_args(argv)

    data_dir = Path(args.data_dir)
    errors: list[str] = []
    notes: list[str] = []

    if not data_dir.is_dir():
        print(f"[FAIL] Data folder not found: {data_dir}")
        return 1

    # 1. Parse every JSON file.
    json_files = sorted(data_dir.rglob("*.json"))
    parsed: dict[Path, object] = {}
    for path in json_files:
        try:
            parsed[path] = read_json(path)
        except Exception as exc:  # noqa: BLE001 - report every parse error
            errors.append(f"{path}: JSON parse error: {exc}")

    # 2. Stray foreign character scan over all generated JSON files.
    foreign_total = 0
    foreign_report: list[str] = []
    strict_total = 0
    strict_report: list[str] = []
    for path in json_files:
        text = path.read_text(encoding="utf-8-sig")
        bad = find_foreign_chars(text)
        if not bad:
            continue
        for ch, count in sorted(bad.items(), key=lambda item: -item[1]):
            foreign_total += count
            name = unicodedata.name(ch, "unknown")
            foreign_report.append(f"{path}: {ch!r} U+{ord(ch):04X} ({name}) x{count}")

    # 3. Catalog checks.
    catalog_path = data_dir / "catalog.json"
    catalog = parsed.get(catalog_path)
    if not isinstance(catalog, list) or not catalog:
        errors.append(f"{catalog_path}: must be a non-empty JSON array")
        catalog = []

    seen_ids: set[str] = set()
    for index, entry in enumerate(catalog):
        label = f"catalog[{index}]"
        if not isinstance(entry, dict):
            errors.append(f"{label}: must be an object")
            continue
        for field in CATALOG_REQUIRED:
            if field not in entry or entry[field] in (None, ""):
                errors.append(f"{label}: missing or empty field '{field}'")
        entry_id = entry.get("id")
        if not isinstance(entry_id, str) or not entry_id:
            continue
        if entry_id in seen_ids:
            errors.append(f"{label}: duplicate book id '{entry_id}'")
        seen_ids.add(entry_id)
        if not isinstance(entry.get("totalSections"), int) or entry.get("totalSections", 0) < 1:
            errors.append(f"{label} ({entry_id}): totalSections must be a positive integer")

    books_dir = data_dir / "books"
    if not books_dir.is_dir():
        errors.append(f"{books_dir}: books folder not found")

    # 4. Per-book checks.
    total_sections_seen = 0
    for entry in catalog:
        if not isinstance(entry, dict) or not entry.get("id"):
            continue
        book_id = entry["id"]
        book_dir = books_dir / book_id
        meta_path = book_dir / "meta.json"
        meta = parsed.get(meta_path)
        if not isinstance(meta, dict):
            errors.append(f"{meta_path}: missing or not a JSON object")
            continue

        for field in CATALOG_REQUIRED:
            if field not in meta or meta[field] in (None, ""):
                errors.append(f"{meta_path}: missing or empty field '{field}'")
            elif field != "totalSections" and field in entry and meta[field] != entry[field]:
                errors.append(f"{meta_path}: field '{field}' differs from catalog.json")

        sections_meta = meta.get("sections")
        if not isinstance(sections_meta, list) or not sections_meta:
            errors.append(f"{meta_path}: 'sections' must be a non-empty array")
            sections_meta = []

        if meta.get("totalSections") != entry.get("totalSections"):
            errors.append(
                f"{book_id}: totalSections mismatch: catalog.json={entry.get('totalSections')} "
                f"meta.json={meta.get('totalSections')}"
            )
        if meta.get("totalSections") != len(sections_meta):
            errors.append(
                f"{book_id}: totalSections={meta.get('totalSections')} but meta.sections has {len(sections_meta)} items"
            )

        sections_dir = book_dir / "sections"
        if not sections_dir.is_dir():
            errors.append(f"{sections_dir}: sections folder not found")
            section_files = []
        else:
            section_files = sorted(sections_dir.glob("*.json"))

        expected_ids = []
        orders_seen = set()
        for sm in sections_meta:
            if not isinstance(sm, dict):
                errors.append(f"{meta_path}: each section entry must be an object")
                continue
            for field in ("id", "order", "labelBn", "titleBn"):
                if field not in sm or sm[field] in (None, ""):
                    errors.append(f"{meta_path}: section entry missing '{field}': {sm}")
            sid = sm.get("id")
            if sid:
                if sid in expected_ids:
                    errors.append(f"{meta_path}: duplicate section id '{sid}'")
                expected_ids.append(sid)
            order = sm.get("order")
            if not isinstance(order, int) or order in orders_seen:
                errors.append(f"{meta_path}: bad or duplicate section order '{order}' (id {sid})")
            else:
                orders_seen.add(order)

        if len(section_files) != len(sections_meta):
            errors.append(
                f"{book_id}: sections folder has {len(section_files)} files, "
                f"but meta.sections lists {len(sections_meta)}"
            )

        file_ids = {p.stem for p in section_files}
        for sid in sorted(set(expected_ids) - file_ids):
            errors.append(f"{book_id}: missing section file sections/{sid}.json")
        for sid in sorted(file_ids - set(expected_ids)):
            errors.append(f"{book_id}: extra section file sections/{sid}.json not listed in meta.json")

        for sm in sections_meta:
            sid = sm.get("id") if isinstance(sm, dict) else None
            if not sid:
                continue
            sec_path = sections_dir / f"{sid}.json"
            section = parsed.get(sec_path)
            if not isinstance(section, dict):
                errors.append(f"{sec_path}: missing or not a JSON object")
                continue
            total_sections_seen += 1

            if section.get("id") != sid:
                errors.append(f"{sec_path}: id '{section.get('id')}' does not match file/meta id '{sid}'")
            if section.get("order") != sm.get("order"):
                errors.append(f"{sec_path}: order '{section.get('order')}' != meta order '{sm.get('order')}'")
            if section.get("labelBn") != sm.get("labelBn"):
                errors.append(f"{sec_path}: labelBn differs from meta.json")
            if section.get("titleBn") != sm.get("titleBn"):
                errors.append(f"{sec_path}: titleBn differs from meta.json")

            story = section.get("storyParagraphs")
            if not isinstance(story, list) or not story or not all(is_non_empty_str(p) for p in story):
                errors.append(f"{sec_path}: storyParagraphs must be a non-empty array of non-empty strings")

            helper = section.get("wordHelper")
            if not isinstance(helper, list):
                errors.append(f"{sec_path}: wordHelper must be an array")
            else:
                if not (12 <= len(helper) <= 18):
                    errors.append(f"{sec_path}: wordHelper has {len(helper)} items (must be 12–18)")
                for i, item in enumerate(helper):
                    if not isinstance(item, dict):
                        errors.append(f"{sec_path}: wordHelper[{i}] must be an object")
                        continue
                    for field in ("en", "bn", "hintBn"):
                        if not is_non_empty_str(item.get(field)):
                            errors.append(f"{sec_path}: wordHelper[{i}].{field} is missing or empty")

            if not is_non_empty_str(section.get("keyIdeaBn")):
                errors.append(f"{sec_path}: keyIdeaBn is missing or empty")

            questions = section.get("questionsBn")
            if not isinstance(questions, list) or len(questions) != 2 or not all(is_non_empty_str(q) for q in questions):
                errors.append(f"{sec_path}: questionsBn must contain exactly 2 non-empty strings")

        # Glossary checks.
        glossary_path = book_dir / "glossary.json"
        glossary = parsed.get(glossary_path)
        if not isinstance(glossary, list) or not glossary:
            errors.append(f"{glossary_path}: must be a non-empty JSON array")
        else:
            for i, item in enumerate(glossary):
                if not isinstance(item, dict):
                    errors.append(f"{glossary_path}: term[{i}] must be an object")
                    continue
                for field in ("en", "bn", "noteBn"):
                    if not is_non_empty_str(item.get(field)):
                        errors.append(f"{glossary_path}: term[{i}].{field} is missing or empty")

        # Dictionary checks.
        dict_path = book_dir / "dictionary.json"
        dict_count = None
        if dict_path.exists():
            dictionary = parsed.get(dict_path)
            if not isinstance(dictionary, list) or not dictionary:
                errors.append(f"{dict_path}: must be a non-empty JSON array")
                dictionary = []
            dict_count = len(dictionary)
            seen_en: set[str] = set()
            valid_sections = set(expected_ids)
            for i, item in enumerate(dictionary):
                label = f"{dict_path}: entry[{i}]"
                if not isinstance(item, dict):
                    errors.append(f"{label}: must be an object")
                    continue
                missing = [k for k in DICTIONARY_KEYS if k not in item]
                extra = [k for k in item if k not in DICTIONARY_KEYS]
                if missing:
                    errors.append(f"{label}: missing keys {missing}")
                if extra:
                    errors.append(f"{label}: unknown keys {extra}")
                for field in ("en", "pos", "pronBn", "bn", "explainBn", "exampleEn", "exampleBn"):
                    if not is_non_empty_str(item.get(field)):
                        errors.append(f"{label}: '{field}' is missing or empty")
                en = item.get("en")
                if isinstance(en, str) and en:
                    if en in seen_en:
                        errors.append(f"{label}: duplicate en '{en}'")
                    seen_en.add(en)
                if item.get("level") not in DICTIONARY_LEVELS:
                    errors.append(f"{label}: level must be 'core' or 'hard', got {item.get('level')!r}")
                freq = item.get("freq")
                if not isinstance(freq, int) or isinstance(freq, bool) or freq < 1:
                    errors.append(f"{label}: freq must be a positive integer")
                secs = item.get("sections")
                if not isinstance(secs, list) or not secs or not all(isinstance(s, str) for s in secs):
                    errors.append(f"{label}: sections must be a non-empty array of strings")
                else:
                    if len(set(secs)) != len(secs):
                        errors.append(f"{label}: sections has duplicates")
                    bad_secs = [s for s in secs if s not in valid_sections]
                    if bad_secs:
                        errors.append(f"{label}: invalid section id(s) {bad_secs}")
                for field in ("pronBn", "bn", "explainBn", "exampleBn"):
                    value = item.get(field)
                    if not isinstance(value, str):
                        continue
                    bad = find_disallowed_in_bengali(value)
                    for ch, count in sorted(bad.items(), key=lambda kv: -kv[1]):
                        strict_total += count
                        name = unicodedata.name(ch, "unknown")
                        strict_report.append(
                            f"{label} en={en!r} field={field}: {ch!r} U+{ord(ch):04X} ({name}) x{count}"
                        )
            if meta.get("hasDictionary") is not True:
                errors.append(f"{meta_path}: hasDictionary must be true when dictionary.json exists")
            if meta.get("dictionaryCount") != dict_count:
                errors.append(
                    f"{meta_path}: dictionaryCount={meta.get('dictionaryCount')!r} "
                    f"but dictionary.json has {dict_count} entries"
                )
        else:
            if meta.get("hasDictionary") is True:
                errors.append(f"{book_id}: hasDictionary is true but dictionary.json is missing")

        dict_note = f", {dict_count} dictionary entries" if dict_count is not None else ""
        notes.append(
            f"[OK] {book_id}: {len(sections_meta)} sections, "
            f"{len(glossary) if isinstance(glossary, list) else 0} glossary terms{dict_note}"
        )

    # 5. Report.
    for line in notes:
        print(line)
    print(f"JSON files parsed: {len(json_files)}")

    if foreign_report:
        print(f"[FAIL] Foreign character scan: {foreign_total} stray character(s) found")
        for line in foreign_report:
            print("  " + line)
        errors.append(f"foreign character scan found {foreign_total} stray character(s)")
    else:
        print(f"[OK] Foreign character scan: 0 stray characters in {len(json_files)} JSON files")

    if strict_report:
        print(f"[FAIL] Bengali field strict scan: {strict_total} disallowed character(s) found")
        for line in strict_report[:200]:
            print("  " + line)
        if len(strict_report) > 200:
            print(f"  ... and {len(strict_report) - 200} more")
        errors.append(f"Bengali field strict scan found {strict_total} disallowed character(s)")
    else:
        print("[OK] Bengali field strict scan: 0 disallowed characters")

    if errors:
        print(f"[FAIL] Validation failed with {len(errors)} error(s):")
        for error in errors:
            print("  - " + error)
        return 1

    print(f"[OK] Validation passed: {len(catalog)} book(s), {total_sections_seen} section files checked")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
