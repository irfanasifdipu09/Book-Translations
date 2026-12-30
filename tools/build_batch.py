#!/usr/bin/env python3
"""Build one dictionary batch JSON from a compact source file.

Source file: the-alchemist-bn/dict_batches/batch_NN.src.txt (gitignored)
One entry per line, pipe-separated:
  en|pos|pronBn|bn|explainBn|exampleEn|exampleBn|level

The script:
  * checks the entry order matches vocab_candidates.json for that batch range;
  * merges `sections` and `freq` from vocab_candidates.json (never typed by hand);
  * runs the strict Bengali allowlist scan on every Bengali field;
  * checks required/unknown keys, duplicates, levels and section ids;
  * writes batch_NN.json and regenerates DICT_PROGRESS.md.

Usage: python3 tools/build_batch.py 2 [3 ...]
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOOK_DIR = ROOT / "the-alchemist-bn"
BATCH_DIR = BOOK_DIR / "dict_batches"
CANDIDATES = BOOK_DIR / "vocab_candidates.json"
PROGRESS = BOOK_DIR / "DICT_PROGRESS.md"

BATCH_SIZE = 100
KEYS = ["en", "pos", "pronBn", "bn", "explainBn", "exampleEn", "exampleBn", "level"]

BENGALI_FIELD_ASCII = set(".,!?;:'\"()-/+%") | set("0123456789")
BENGALI_FIELD_SYMBOLS = {
    "\u0964", "\u200c", "\u200d",
    "\u2013", "\u2014", "\u2018", "\u2019", "\u201c", "\u201d",
    "\u2026", "\u00b7", "\u2022",
}


def strict_bad_chars(text: str) -> dict[str, int]:
    bad: dict[str, int] = {}
    for ch in text:
        code = ord(ch)
        if ch in " \n\r\t":
            continue
        if 0x0980 <= code <= 0x09FF:
            continue
        if ch in BENGALI_FIELD_ASCII or ch in BENGALI_FIELD_SYMBOLS:
            continue
        bad[ch] = bad.get(ch, 0) + 1
    return bad


def load_candidates() -> list[dict]:
    return json.loads(CANDIDATES.read_text(encoding="utf-8"))


def build(batch_no: int, candidates: list[dict], valid_sections: set[str]) -> tuple[list[dict], list[str]]:
    errors: list[str] = []
    start = (batch_no - 1) * BATCH_SIZE
    end = min(start + BATCH_SIZE, len(candidates))
    expected = candidates[start:end]
    src_path = BATCH_DIR / f"batch_{batch_no:02d}.src.txt"
    out_path = BATCH_DIR / f"batch_{batch_no:02d}.json"

    if not src_path.exists():
        return [], [f"{src_path}: source file not found"]
    lines = [ln for ln in src_path.read_text(encoding="utf-8").splitlines() if ln.strip()]

    if len(lines) != len(expected):
        errors.append(f"{src_path}: has {len(lines)} lines, expected {len(expected)}")
        return [], errors

    entries: list[dict] = []
    for idx, (line, cand) in enumerate(zip(lines, expected)):
        parts = line.split("|")
        if len(parts) != len(KEYS):
            errors.append(f"{src_path}:{idx + 1}: expected {len(KEYS)} fields, got {len(parts)}")
            continue
        entry = {k: p.strip() for k, p in zip(KEYS, parts)}
        en = entry["en"]
        if en != cand["en"]:
            errors.append(f"{src_path}:{idx + 1}: en '{en}' != candidate '{cand['en']}'")
        for key in KEYS:
            if not entry[key]:
                errors.append(f"{src_path}:{idx + 1} ({en}): empty '{key}'")
        if entry["level"] not in ("core", "hard"):
            errors.append(f"{src_path}:{idx + 1} ({en}): bad level '{entry['level']}'")
        for field in ("pronBn", "bn", "explainBn", "exampleBn"):
            for ch, count in strict_bad_chars(entry[field]).items():
                name = unicodedata.name(ch, "unknown")
                errors.append(
                    f"{src_path}:{idx + 1} ({en}) {field}: disallowed {ch!r} U+{ord(ch):04X} ({name}) x{count}"
                )
        if entry["en"] in {e["en"] for e in entries}:
            errors.append(f"{src_path}:{idx + 1}: duplicate en '{entry['en']}'")
        entry["sections"] = cand["sections"]
        entry["freq"] = cand["freq"]
        for s in entry["sections"]:
            if s not in valid_sections:
                errors.append(f"{src_path}:{idx + 1} ({en}): invalid section '{s}'")
        entries.append({k: entry[k] for k in KEYS + ["sections", "freq"]})

    if errors:
        return [], errors
    out_path.write_text(json.dumps(entries, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return entries, []


def write_progress(candidates: list[dict]) -> None:
    total = len(candidates)
    batches = (total + BATCH_SIZE - 1) // BATCH_SIZE
    done = []
    for n in range(1, batches + 1):
        p = BATCH_DIR / f"batch_{n:02d}.json"
        done.append(n if p.exists() else 0)
    done_count = sum(1 for d in done if d)
    words = sum(1 for c in candidates if c["type"] == "word")
    idioms = total - words
    last_count = total - (batches - 1) * BATCH_SIZE
    lines = [
        "# DICT_PROGRESS — English–Bengali Learner's Dictionary",
        "",
        "Book: `the-alchemist-bn`",
        "Source: `tools/extract_vocab.py` → `the-alchemist-bn/vocab_candidates.json` (gitignored)",
        "",
        "## Totals",
        "",
        "| Item | Count |",
        "|---|---|",
        f"| Single-word candidates | {words:,} |",
        f"| Idiom / phrasal-verb candidates | {idioms} |",
        f"| **Total candidates** | **{total:,}** |",
        "| Batch size | 100 entries |",
        f"| **Planned batches** | **{batches}** (last batch has {last_count} entries) |",
        f"| Batches done | {done_count} / {batches} |",
        "",
        "## Batches",
        "",
        "| Batch | Candidate range | Entries | Status |",
        "|---|---|---|---|",
    ]
    for n in range(1, batches + 1):
        start = (n - 1) * BATCH_SIZE + 1
        end = min(n * BATCH_SIZE, total)
        count = end - start + 1
        status = "DONE" if done[n - 1] else "pending"
        if n == 1 and done[n - 1]:
            status = "DONE — approved by user"
        lines.append(f"| batch_{n:02d} | {start}–{end} | {count} | {status} |")
    lines += [
        "",
        "## Rules for every batch",
        "",
        "- `sections` and `freq` come from `vocab_candidates.json` through Python merge — never typed by hand.",
        "- `bn`, `explainBn`, `exampleBn`: simple, warm চলিত বাংলা for a 12-year-old.",
        "- `bn`: short everyday Bengali word — avoid long bookish compounds.",
        "- `exampleEn` / `exampleBn`: 100% original everyday sentences — never from The Alchemist.",
        "- `pronBn`: natural Bengali pronunciation, no IPA.",
        "- `level`: `core` (everyday useful) or `hard` (rarer / literary / advanced).",
        "- Build each batch with `python3 tools/build_batch.py <batch_no>` from `dict_batches/batch_NN.src.txt`.",
        "- Every batch must pass the strict Bengali-field scan (no Greek/Cyrillic/etc.).",
        "",
        "## Next step",
        "",
        "After batch_24: merge all batches into `public/data/books/the-alchemist-bn/dictionary.json`,",
        "update `meta.json` and `CONTENT_SCHEMA.md`, then run `python3 tools/validate_library.py`.",
        "",
    ]
    PROGRESS.write_text("\n".join(lines), encoding="utf-8")


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 1
    candidates = load_candidates()
    meta = json.loads((ROOT / "public/data/books/the-alchemist-bn/meta.json").read_text(encoding="utf-8-sig"))
    valid_sections = {s["id"] for s in meta["sections"]}
    rc = 0
    for arg in argv:
        try:
            n = int(arg)
        except ValueError:
            print(f"[FAIL] bad batch number: {arg}")
            rc = 1
            continue
        entries, errors = build(n, candidates, valid_sections)
        if errors:
            rc = 1
            print(f"[FAIL] batch_{n:02d}: {len(errors)} problem(s)")
            for e in errors:
                print("  - " + e)
        else:
            core = sum(1 for e in entries if e["level"] == "core")
            print(f"[OK] batch_{n:02d}: {len(entries)} entries ({core} core, {len(entries) - core} hard)")
    write_progress(candidates)
    return rc


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
