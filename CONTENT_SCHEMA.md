# Content Schema — Multi-Book Reading Website Data

This file describes the JSON data in `public/data/` and the exact steps to add a new book.

`public/data/` is the only data folder the website should read. It contains derived study material only (Bengali summaries, word helper, key idea, questions, glossary). Raw copyrighted files (PDF, EPUB, full source text, source chunks) stay outside `public/` and are ignored by git.

---

## 1. Folder layout

```
public/data/
├── catalog.json                          # list of all books
└── books/
    └── the-alchemist-bn/
        ├── meta.json                     # book metadata + ordered section list
        ├── glossary.json                 # recurring names / terms
        ├── dictionary.json               # optional English–Bengali learner's dictionary
        └── sections/
            ├── 01.json
            ├── 02.json
            ├── ...
            └── 26.json
```

Source markdown (not served by the website):

```
<book-id>/
├── study_guide/
│   ├── guide_01.md
│   ├── guide_02.md
│   └── ...
├── STYLE_AND_GLOSSARY.md                 # optional; glossary tables are extracted from it
├── source/                               # gitignored (raw English text)
└── source_chunks/                        # gitignored (raw chunks)
```

---

## 2. `public/data/catalog.json`

A JSON array. One object per book.

| Field | Type | Meaning |
|---|---|---|
| `id` | string | Unique book id. Also the folder name under `public/data/books/`. Use lowercase letters, digits and hyphens (e.g. `the-alchemist-bn`). |
| `titleBn` | string | Book title in Bengali. |
| `titleEn` | string | Book title in English. |
| `author` | string | Author name. |
| `type` | string | Content type, e.g. `study_companion`. |
| `language` | string | Language code, e.g. `bn`. |
| `ageGroup` | string | Target age, e.g. `12+`. |
| `totalSections` | integer | Number of sections. Must equal the length of `meta.json → sections` and the number of files in `sections/`. |
| `estimatedMinutesPerSection` | integer | Estimated reading time per section, in minutes. |
| `accentColor` | string | Hex color used by the UI, e.g. `#C9A227`. |
| `shortDescriptionBn` | string | One or two Bengali sentences for the book card. |

Example (current catalog):

```json
[
  {
    "id": "the-alchemist-bn",
    "titleBn": "অ্যালকেমিস্ট",
    "titleEn": "The Alchemist",
    "author": "Paulo Coelho",
    "type": "study_companion",
    "language": "bn",
    "ageGroup": "12+",
    "totalSections": 26,
    "estimatedMinutesPerSection": 8,
    "accentColor": "#C9A227",
    "shortDescriptionBn": "পাওলো কোএলহোর The Alchemist বইটি বোঝার জন্য সহজ বাংলায় সারাংশ, শব্দকোষ আর ভাবার প্রশ্ন — ১২+ পাঠকের জন্য।"
  }
]
```

---

## 3. `public/data/books/<id>/meta.json`

Book metadata (same fields as one catalog entry) plus the ordered section list.

| Field | Type | Meaning |
|---|---|---|
| `id`, `titleBn`, `titleEn`, `author`, `type`, `language`, `ageGroup`, `totalSections`, `estimatedMinutesPerSection`, `accentColor`, `shortDescriptionBn` | same as catalog | Must match the catalog entry. |
| `sections` | array of objects | Ordered list of sections. Sort by `order` (or keep array order). |
| `hasDictionary` | boolean | Optional. `true` when `dictionary.json` exists in the book folder. |
| `dictionaryCount` | integer | Optional. Must equal the number of entries in `dictionary.json`. |

Each item of `sections`:

| Field | Type | Meaning |
|---|---|---|
| `id` | string | Section id, zero-padded number (`"01"`, `"02"`, ..., `"26"`). Matches the file name `sections/<id>.json`. |
| `order` | integer | 1-based position (`1`, `2`, ...). |
| `labelBn` | string | Short label shown in the UI, e.g. `"গাইড ০১"`. |
| `titleBn` | string | Section title in Bengali. |

---

## 4. `public/data/books/<id>/sections/<id>.json`

One file per section. Each markdown guide becomes three content parts.

| Field | Type | Rules |
|---|---|---|
| `id` | string | Same as `meta.json` section id. |
| `order` | integer | Same as `meta.json` section order. |
| `labelBn` | string | Same as `meta.json`. |
| `titleBn` | string | Same as `meta.json`. |
| `storyParagraphs` | array of strings | Non-empty list. Each item is one Bengali paragraph (part 1: what happens in this part). |
| `wordHelper` | array of objects | Exactly 12–18 items. Each item: `{ "en": English word/phrase, "bn": easy Bengali meaning, "hintBn": where it appears in the story }`. |
| `keyIdeaBn` | string | Non-empty Bengali text (part 3: the big idea). |
| `questionsBn` | array of strings | Exactly 2 questions in Bengali. |

Compact sample of `sections/01.json` (story paragraphs shortened with `…` here; the real file has all 9 paragraphs and all 18 word-helper items):

```json
{
  "id": "01",
  "order": 1,
  "labelBn": "গাইড ০১",
  "titleBn": "গল্পের শুরু: স্বপ্ন, ভেড়া আর এক পুরনো গির্জা",
  "storyParagraphs": [
    "বইটা শুরু হয় এক ছোট্ট গল্প দিয়ে। এক অ্যালকেমিস্ট কাফেলার কারও আনা একটা বই পড়ছিলেন। …",
    "তারপর শুরু হয় আসল গল্প। ছেলেটার নাম সান্তিয়াগো। সে এক রাখাল। …"
  ],
  "wordHelper": [
    { "en": "dusk", "bn": "সন্ধ্যা নামার সময়", "hintBn": "গল্পের প্রথম লাইনে, সান্তিয়াগো গির্জায় ঢোকে" },
    { "en": "herd", "bn": "পশুর পাল", "hintBn": "সান্তিয়াগোর ভেড়ার দল" },
    { "en": "zenith", "bn": "আকাশের একেবারে ওপরের বিন্দু", "hintBn": "দুপুরের প্রখর রোদ" }
  ],
  "keyIdeaBn": "এই অংশের বড় কথা হলো — প্রতিটি মানুষের ভেতরে একটা স্বপ্ন থাকে, আর আমরা প্রায়ই নিজেদের না জেনে সেই স্বপ্নের পথে হাঁটতে শুরু করি। …",
  "questionsBn": [
    "সান্তিয়াগোর বাবা চেয়েছিলেন ছেলে পুরোহিত হোক। সান্তিয়াগো চেয়েছিল ঘুরতে। তুমি হলে কী করতে? …",
    "নার্সিসাসের গল্পটা অ্যালকেমিস্টের কাছে ভালো লাগল কেন? হ্রদটা আসলে কী দেখছিল?"
  ]
}
```

---

## 5. `public/data/books/<id>/glossary.json`

A JSON array of recurring names and terms, extracted from the English/Bengali tables in `STYLE_AND_GLOSSARY.md`.

| Field | Type | Meaning |
|---|---|---|
| `en` | string | English name / term. |
| `bn` | string | Fixed Bengali spelling used across the whole book. |
| `noteBn` | string | Short Bengali note (e.g. `চরিত্র ও জায়গার নামের বানান`). |

```json
[
  { "en": "Santiago", "bn": "সান্তিয়াগো", "noteBn": "চরিত্র ও জায়গার নামের বানান" },
  { "en": "Personal Legend", "bn": "জীবনের আসল স্বপ্ন", "noteBn": "বইজুড়ে একই বাংলা প্রতিশব্দ" }
]
```

---

## 5.1 `public/data/books/<id>/dictionary.json`

Optional English–Bengali learner's dictionary for one book. A JSON array, sorted by `freq` descending (ties by `en` A–Z), with no duplicate `en` values.

| Field | Type | Meaning |
|---|---|---|
| `en` | string | English word or idiom (unique in the array). |
| `pos` | string | Part of speech, e.g. `noun`, `verb`, `adjective`, `idiom`. |
| `pronBn` | string | Bengali pronunciation in Bengali letters (no IPA). |
| `bn` | string | Short everyday Bengali meaning. |
| `explainBn` | string | One simple Bengali sentence that explains the meaning. |
| `exampleEn` | string | Original everyday English example sentence (never copied from the book). |
| `exampleBn` | string | Bengali translation of the example sentence. |
| `level` | string | `core` (everyday useful) or `hard` (rarer / literary / advanced). |
| `sections` | array of strings | Section ids where the word appears, e.g. `["01", "05"]`. |
| `freq` | integer | Times the word appears in the book (positive integer). |

```json
[
  {
    "en": "boy",
    "pos": "noun",
    "pronBn": "বয়",
    "bn": "ছেলে",
    "explainBn": "ছোট বয়সের ছেলে শিশু।",
    "exampleEn": "The boy is playing football in the field.",
    "exampleBn": "ছেলেটি মাঠে ফুটবল খেলছে।",
    "level": "core",
    "sections": ["01", "02"],
    "freq": 529
  }
]
```

Rules for Bengali fields (`pronBn`, `bn`, `explainBn`, `exampleBn`): only Bengali script, spaces, digits, and basic punctuation (`.,!?;:'"()-/+%`), danda, ZWNJ/ZWJ, dashes, curly quotes, ellipsis and middle dot. Any other script character (Greek, Arabic, Cyrillic, Devanagari, CJK, Hangul, Thai, Hebrew, Tamil, etc.) is an error.

---

## 6. Tools

Convert markdown to JSON:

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

Options:

- `--book-dir` (required): source folder with `study_guide/guide_*.md`.
- `--out-dir`: output folder (default `public/data`).
- `--meta-json`: optional JSON file with the catalog fields, instead of many flags.
- `--id`: book id (default: the book folder name).
- If the book id already exists in `catalog.json`, missing metadata fields are reused from the old entry. Re-running the script only refreshes sections, glossary and counts.

Validate everything:

```bash
python3 tools/validate_library.py
```

The validator:
- parses every JSON file under `public/data/`;
- checks `catalog.json`, `meta.json`, `glossary.json` and every `sections/<id>.json` against this schema;
- checks `dictionary.json` (when present): exact entry keys, unique `en`, non-empty text fields, `level` is `core`/`hard`, positive `freq`, valid section ids, and `meta.json` `hasDictionary`/`dictionaryCount` match;
- checks that section counts match between `catalog.json`, `meta.json` and the `sections/` folder;
- checks every section has non-empty `storyParagraphs`, 12–18 `wordHelper` items, non-empty `keyIdeaBn`, and exactly 2 `questionsBn`;
- scans every JSON file for stray non-Bengali foreign characters (Chinese, Arabic, Cyrillic, Devanagari letters, Telugu, Hangul, etc.) and must report 0;
- runs a strict allowlist scan on dictionary Bengali fields (`pronBn`, `bn`, `explainBn`, `exampleBn`) and must report 0 disallowed characters.

---

## 7. Add a new book — exact workflow

1. Create a book folder named with the book id, e.g. `my-book-bn/`.
2. Add `my-book-bn/STYLE_AND_GLOSSARY.md` with:
   - a names table: `| English | বাংলা |` under a heading that contains `নাম`;
   - a glossary table: `| English | বাংলা |` under a heading titled `লকড শব্দকোষ (Glossary)` (or any heading containing `শব্দকোষ` / `Glossary`).
3. Add `my-book-bn/study_guide/guide_01.md`, `guide_02.md`, ... (one file per section, numbered in reading order). Each guide must use the same 3 sections:
   - `## ১. এই অংশে কী ঘটছে` — Bengali retelling in easy 12+ language, one paragraph per blank-line block. No copied copyrighted prose.
   - `## ২. কঠিন ইংরেজি শব্দের অর্থ` — a 3-column markdown table: `| ইংরেজি শব্দ বা বাক্যাংশ | সহজ বাংলা অর্থ | গল্পে কোথায় |`, with 12–18 data rows.
   - `## ৩. ভাবনার খোরাক` — the big idea, then `**ভাবো তো:**` and exactly 2 numbered questions.
4. Put any raw copyrighted files only inside `my-book-bn/source/` or `my-book-bn/source_chunks/` (or as a `.pdf` / `.epub`). These paths are in `.gitignore`, so they never reach GitHub or Vercel. Never put raw text under `public/`.
5. Run the converter:

   ```bash
   python3 tools/md_to_book_json.py \
     --book-dir my-book-bn \
     --id my-book-bn \
     --title-bn "বাংলা নাম" \
     --title-en "English Title" \
     --author "Author Name" \
     --type study_companion \
     --language bn \
     --age-group "12+" \
     --minutes-per-section 8 \
     --accent-color "#3366CC" \
     --short-description-bn "এক-দুই বাক্যে বইয়ের পরিচয়।"
   ```

6. Run the validator and fix every reported error:

   ```bash
   python3 tools/validate_library.py
   ```

7. Check what git will include:

   ```bash
   git status --short
   ```

   Only markdown guides, `tools/`, docs and `public/data/` should appear. PDF, EPUB, `source/` and `source_chunks/` must not appear.

8. Commit and push the branch, then deploy on Vercel. The website reads `public/data/catalog.json` first, then `public/data/books/<id>/meta.json`, `glossary.json` and `sections/<id>.json`.

---

## 8. Notes

- Section file names come from the number in `guide_NN*.md` (`guide_26_epilogue.md` → `26.json`).
- Keep text inside Bengali (Unicode block U+0980–U+09FF), ASCII and normal punctuation (dash, quotes, ellipsis, `।`). Any other script fails validation.
- `the-alchemist-bn` currently has 26 sections: `01`–`25` from the story chunks and `26` for the Epilogue. The Prologue is already covered at the start of `01` (`guide_01.md`), so there is no `guide_00`.
