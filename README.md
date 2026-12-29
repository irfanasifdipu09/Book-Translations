# Book-Translations

A multi-book Bengali reading and study companion library. The content is packaged as clean UTF-8 JSON in `public/data/`, ready for a Vercel frontend (for example, a Google AI Studio Build app).

## What is here

- `public/data/catalog.json` — list of all books for the library home page.
- `public/data/books/<book-id>/meta.json` — book metadata and the ordered section list.
- `public/data/books/<book-id>/glossary.json` — recurring names and terms with fixed Bengali spellings.
- `public/data/books/<book-id>/sections/<id>.json` — one study guide section: Bengali retelling, 12–18 word-helper items, key idea and 2 questions.
- `<book-id>/study_guide/guide_*.md` — source markdown for each section (not served by the website).
- `<book-id>/STYLE_AND_GLOSSARY.md` — language rules, names and glossary tables.
- `<book-id>/The_*_Study_Guide_*.md` — all guides joined in one file for offline reading.

Current book: `the-alchemist-bn` — *The Alchemist* by Paulo Coelho, 26 sections (guides 01–25 plus the Epilogue in guide 26).

## Schema and workflow

See [CONTENT_SCHEMA.md](CONTENT_SCHEMA.md) for the full JSON schema and the exact steps to add a new book.

## Reusable commands

Convert a book's markdown guides and glossary into JSON:

```bash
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
  --short-description-bn "পাওলো কোএলহোর The Alchemist বইটি বোঝার জন্য সহজ বাংলায় সারাংশ, শব্দকোষ আর ভাবার প্রশ্ন — ১২+ পাঠকের জন্য।"
```

Validate all generated JSON (schema, counts, 12–18 word-helper items, 2 questions, foreign characters):

```bash
python3 tools/validate_library.py
```

## Copyright reminder

Raw copyrighted files are **not** part of the website and are never deployed. `*.pdf`, `*.epub`, `**/source/` and `**/source_chunks/` are listed in `.gitignore`, so they stay out of git and out of `public/`. Only derived study material (summaries, word helper, questions, glossary) is committed under `public/data/`.
