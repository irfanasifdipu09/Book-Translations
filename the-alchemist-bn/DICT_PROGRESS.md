# DICT_PROGRESS — English–Bengali Learner's Dictionary

Book: `the-alchemist-bn`
Source: `tools/extract_vocab.py` → `the-alchemist-bn/vocab_candidates.json` (gitignored)

## Totals

| Item | Count |
|---|---|
| Single-word candidates | 2,212 |
| Idiom / phrasal-verb candidates | 87 |
| **Total candidates** | **2,299** |
| Batch size | 100 entries |
| **Planned batches** | **23** (last batch has 99 entries) |
| Batches done | 23 / 23 |

## Batches

| Batch | Candidate range | Entries | Status |
|---|---|---|---|
| batch_01 | 1–100 | 100 | DONE — approved by user |
| batch_02 | 101–200 | 100 | DONE |
| batch_03 | 201–300 | 100 | DONE |
| batch_04 | 301–400 | 100 | DONE |
| batch_05 | 401–500 | 100 | DONE |
| batch_06 | 501–600 | 100 | DONE |
| batch_07 | 601–700 | 100 | DONE |
| batch_08 | 701–800 | 100 | DONE |
| batch_09 | 801–900 | 100 | DONE |
| batch_10 | 901–1000 | 100 | DONE |
| batch_11 | 1001–1100 | 100 | DONE |
| batch_12 | 1101–1200 | 100 | DONE |
| batch_13 | 1201–1300 | 100 | DONE |
| batch_14 | 1301–1400 | 100 | DONE |
| batch_15 | 1401–1500 | 100 | DONE |
| batch_16 | 1501–1600 | 100 | DONE |
| batch_17 | 1601–1700 | 100 | DONE |
| batch_18 | 1701–1800 | 100 | DONE |
| batch_19 | 1801–1900 | 100 | DONE |
| batch_20 | 1901–2000 | 100 | DONE |
| batch_21 | 2001–2100 | 100 | DONE |
| batch_22 | 2101–2200 | 100 | DONE |
| batch_23 | 2201–2299 | 99 | DONE |

## Rules for every batch

- `sections` and `freq` come from `vocab_candidates.json` through Python merge — never typed by hand.
- `bn`, `explainBn`, `exampleBn`: simple, warm চলিত বাংলা for a 12-year-old.
- `bn`: short everyday Bengali word — avoid long bookish compounds.
- `exampleEn` / `exampleBn`: 100% original everyday sentences — never from The Alchemist.
- `pronBn`: natural Bengali pronunciation, no IPA.
- `level`: `core` (everyday useful) or `hard` (rarer / literary / advanced).
- Build each batch with `python3 tools/build_batch.py <batch_no>` from `dict_batches/batch_NN.src.txt`.
- Every batch must pass the strict Bengali-field scan (no Greek/Cyrillic/etc.).

## Next step

After batch_24: merge all batches into `public/data/books/the-alchemist-bn/dictionary.json`,
update `meta.json` and `CONTENT_SCHEMA.md`, then run `python3 tools/validate_library.py`.
