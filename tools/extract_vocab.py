#!/usr/bin/env python3
"""Extract and rank useful English words and idioms from The Alchemist chunks.

Reads the gitignored `the-alchemist-bn/source_chunks/chunk_01.md` ...
`chunk_25.md` plus the Epilogue in `the-alchemist-bn/source/The_Alchemist_source.md`
(mapped to section "26"), and writes `the-alchemist-bn/vocab_candidates.json`.

Output item: {"en", "freq", "sections", "type"} sorted by freq desc, then en.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOOK_DIR = ROOT / "the-alchemist-bn"
SOURCE_MD = BOOK_DIR / "source" / "The_Alchemist_source.md"
CHUNKS_DIR = BOOK_DIR / "source_chunks"
OUT_PATH = BOOK_DIR / "vocab_candidates.json"
GLOSSARY_PATH = ROOT / "public" / "data" / "books" / "the-alchemist-bn" / "glossary.json"

# Ultra-basic A1 function / sight words. Everything else is kept, even if rare.
STOP_WORDS = {
    # articles / determiners
    "the", "a", "an", "this", "that", "these", "those", "each", "every", "either",
    # be / auxiliaries
    "is", "are", "was", "were", "am", "be", "been", "being", "do", "does", "did",
    "done", "have", "has", "had", "will", "would", "can", "could", "shall", "should",
    "may", "might", "must", "let", "get",  # "get" kept? No — see PHRASES; remove only from single words
    # pronouns
    "i", "me", "my", "mine", "myself", "you", "your", "yours", "yourself", "yourselves",
    "he", "him", "his", "himself", "she", "her", "hers", "herself", "it", "its", "itself",
    "we", "us", "our", "ours", "ourselves", "they", "them", "their", "theirs", "themselves",
    "who", "whom", "whose", "which", "what", "that",
    # prepositions / conjunctions
    "in", "on", "at", "to", "of", "for", "and", "or", "but", "not", "no", "yes", "so",
    "as", "if", "then", "than", "because", "with", "from", "by", "about", "into", "onto",
    "over", "under", "after", "before", "between", "through", "during", "without", "within",
    "up", "down", "out", "off", "away", "back", "again", "here", "there", "where", "when",
    "why", "how", "all", "any", "some", "many", "much", "more", "most", "very", "too",
    "also", "just", "only", "now", "still", "even", "ever", "never", "always", "almost",
    "one", "two", "three", "first", "second", "last", "next", "other", "another", "such",
    "own", "same", "both", "few", "little", "well", "really", "thing", "time",
}

PHRASES = [
    # memory / mind
    "make sense", "pay attention", "come to mind", "make up one's mind", "change one's mind",
    "keep in mind", "lose one's mind", "speak one's mind", "in one's heart", "by heart",
    # discovery / plan
    "find out", "figure out", "point out", "set out", "start out", "turn out", "work out",
    "check out", "carry out", "run out of", "come across", "come up with",
    "care for", "hope for", "wish for", "long for",
    "pay for", "look after", "take care of", "get rid of", "take advantage of",
    "make use of", "take part in", "take place", "take away", "take back", "give back",
    "give up", "give in", "give away", "hold on", "hold back", "hang on", "go on",
    "go back", "go away", "go through", "go after", "go by", "come back", "come in",
    "come out", "come true", "come along", "come over", "get up", "get back", "get out",
    "get in", "get on", "get to", "get off", "put on", "put off", "put out", "put down",
    "pick up", "pick out", "look up", "look down", "look around", "look back",
    "look into", "look like", "look out", "turn around", "turn back", "turn into",
    "turn to", "turn away", "run after", "run away", "run into", "break down",
    "break out", "break up", "break into", "bring back", "bring up", "call out",
    "call off", "call for", "care about", "deal with", "depend on", "drop by", "end up",
    "fall asleep", "fall in love", "fall down", "fall apart", "fill in", "fill up",
    "find a way", "focus on", "get along", "get ready", "get used to", "hand over",
    "head for", "hear from", "hear about", "let go of", "let down", "live on", "live through",
    "move on", "move away", "pass by", "pass away", "pass through", "pull out",
    "put away", "put up", "right now", "sail away", "set off", "settle down", "show up",
    "shut up", "sit down", "stand up", "stay up", "step back", "stop by", "take off",
    "take over", "think about", "think of", "think over", "throw away", "try on",
    "try out", "wake up", "walk away", "watch out", "work on", "write down",
    "at once", "at least", "at last", "at first", "at all", "in fact", "in front of",
    "in the end", "on purpose", "by chance", "by the way", "for example", "of course",
    "as soon as", "as if", "as well", "no longer", "once again", "over and over",
    "little by little", "so far", "far away", "all over", "instead of", "because of",
    "such as", "up to", "along with", "apart from", "as long as", "even though",
    "in order to", "in spite of", "on the other hand", "side by side", "step by step",
    "day by day", "more and more", "sooner or later", "each other", "one another",
]

# Irregular inflections -> base form.
IRREGULAR = {
    "was": "be", "were": "be", "am": "be", "is": "be", "are": "be", "been": "be",
    "had": "have", "has": "have", "did": "do", "does": "do", "done": "do",
    "said": "say", "found": "find", "thought": "think", "told": "tell", "felt": "feel",
    "knew": "know", "known": "know", "began": "begin", "begun": "begin", "came": "come",
    "went": "go", "gone": "go", "made": "make", "took": "take", "taken": "take",
    "gave": "give", "given": "give", "saw": "see", "seen": "see", "got": "get",
    "gotten": "get", "left": "leave", "kept": "keep", "held": "hold", "brought": "bring",
    "bought": "buy", "caught": "catch", "taught": "teach", "stood": "stand",
    "understood": "understand", "spoke": "speak", "spoken": "speak", "woke": "wake",
    "woken": "wake", "wore": "wear", "worn": "wear", "rose": "rise", "risen": "rise",
    "met": "meet", "ran": "run", "sat": "sit", "won": "win", "lost": "lose",
    "paid": "pay", "laid": "lay", "lay": "lie", "led": "lead", "heard": "hear",
    "sent": "send", "spent": "spend", "built": "build", "meant": "mean", "slept": "sleep",
    "dreamt": "dream", "written": "write", "wrote": "write", "grown": "grow", "grew": "grow",
    "shown": "show", "drank": "drink", "drunk": "drink", "sang": "sing", "sung": "sing",
    "rang": "ring", "rung": "ring", "fell": "fall", "fallen": "fall", "broke": "break",
    "broken": "break", "chose": "choose", "chosen": "choose", "forgot": "forget",
    "forgotten": "forget", "hid": "hide", "hidden": "hide", "drove": "drive",
    "driven": "drive", "ate": "eat", "eaten": "eat", "beat": "beat", "beaten": "beat",
    "bit": "bite", "bitten": "bite", "tore": "tear", "torn": "tear", "stole": "steal",
    "stolen": "steal", "froze": "freeze", "frozen": "freeze", "flew": "fly", "flown": "fly",
    "grew": "grow", "threw": "throw", "thrown": "throw", "blew": "blow", "blown": "blow",
    "shook": "shake", "shaken": "shake", "drew": "draw", "drawn": "draw", "burnt": "burn",
    "children": "child", "men": "man", "women": "woman", "feet": "foot", "teeth": "tooth",
    "mice": "mouse", "lives": "life", "leaves": "leaf", "knives": "knife", "wives": "wife",
    "wolves": "wolf", "thieves": "thief", "shelves": "shelf", "halves": "half",
    "better": "good", "best": "good", "worse": "bad", "worst": "bad",
}

# Proper names / glossary terms to skip (lowercase tokens).
PROPER_NOUNS = set()
EXTRA_PROPER = {
    "santiago", "fatima", "melchizedek", "andalusia", "tarifa", "tangier", "fayoum",
    "salem", "narcissus", "dorado", "urim", "thummim", "maktub", "egypt", "egyptian",
    "ceuta", "spain", "spanish", "moorish", "arab", "arabic", "arabia", "moroccan",
    "morocco", "mecca", "muslim", "islamic", "christian", "catholic", "jerusalem",
    "gibraltar", "tunis", "cairo", "sahara", "libya", "algeria", "andorran",
    "englishman", "englishwoman",
}
PROPER_NOUNS |= EXTRA_PROPER

VOWELS = "aeiou"


def normalize_token(raw: str) -> str:
    text = raw.lower().replace("\u2019", "'").replace("\u2018", "'")
    text = text.strip("'")
    return text


try:  # optional: lemminflect gives a clean lemma when a suffix rule is unsure
    from lemminflect import getLemma as _get_lemma
except Exception:  # pragma: no cover - optional dependency
    _get_lemma = None

try:  # optional: English word list to reject broken lemma guesses
    from english_words import get_english_words_set as _get_words

    _ENGLISH = _get_words(["web2"], lower=True)
except Exception:  # pragma: no cover - optional dependency
    _ENGLISH = set()

NON_INFLECTED_ED = {
    "hundred", "hundreds", "sacred", "red", "bed", "shed", "need", "seed", "feed",
    "speed", "breed", "greed", "indeed", "naked", "wicked", "hatred", "winged",
    "kindred", "aged",
}


def lemmatize(word: str, vocab: set[str] | None = None) -> str:
    """Reduce an inflected word to a base form, preferring forms seen in the book."""
    vocab = vocab or set()
    original = word

    def pick(*candidates: str) -> str:
        for cand in candidates:
            if cand and cand in vocab and cand != original:
                return cand
        lemmas: list[str] = []
        if _get_lemma is not None:
            for upos in ("VERB", "NOUN", "ADJ", "ADV"):
                for lem in _get_lemma(original, upos=upos) or ():
                    if not lem.isalpha() or lem == original or lem in lemmas:
                        continue
                    if _ENGLISH and lem not in _ENGLISH:
                        continue
                    lemmas.append(lem)
        for lem in lemmas:
            if lem in vocab:
                return lem
        if lemmas:
            return lemmas[0]
        for cand in candidates:
            if cand and cand != original and cand in _ENGLISH:
                return cand
        return original

    if word in IRREGULAR:
        return IRREGULAR[word]
    if len(word) <= 2:
        return word
    if word.endswith("'s"):
        word = word[:-2]
    if word in NON_INFLECTED_ED:
        return word
    if word.endswith("ies") and len(word) > 4:
        return pick(word[:-3] + "y", word[:-1])
    if word.endswith("ves") and len(word) > 4:
        return pick(word[:-3] + "f", word[:-3] + "fe", word[:-1])
    if word.endswith(("ches", "shes", "sses", "xes", "zes")) and len(word) > 4:
        return pick(word[:-2], word[:-1])
    if word.endswith("ings") and len(word) > 5:
        return pick(word[:-1], word)
    if word.endswith("s") and not word.endswith(("ss", "us", "is", "ous")):
        return pick(word[:-1], word)
    if word.endswith("ied") and len(word) > 4:
        return pick(word[:-3] + "y", word[:-1])
    if word.endswith("ed") and len(word) > 3:
        base = word[:-2]
        cands = [base]
        if word.endswith("eed"):
            return word
        if len(base) >= 2 and base[-1] == base[-2] and base[-1] not in VOWELS and base[-1] not in "lsfz":
            cands.append(base[:-1])
        else:
            cands.insert(0, base + "e")  # decide -> decide, use -> use
        if base.endswith("i"):
            cands.append(base[:-1] + "y")
        return pick(*cands)
    if word.endswith("ing") and len(word) > 4:
        base = word[:-3]
        cands = [base, base + "e"]
        if len(base) >= 2 and base[-1] == base[-2] and base[-1] not in VOWELS:
            cands.append(base[:-1])
        if base.endswith("y"):
            cands.append(base[:-1] + "ie")
        return pick(*cands)
    return word


def load_sections() -> dict[str, str]:
    sections: dict[str, str] = {}
    for path in sorted(CHUNKS_DIR.glob("chunk_*.md")):
        sid = path.stem.split("_")[1]
        sections[sid] = path.read_text(encoding="utf-8")
    if SOURCE_MD.exists():
        source = SOURCE_MD.read_text(encoding="utf-8")
        match = re.search(r"<!-- page 144 -->.*?EPILOGUE(.*?)<!-- page 146 -->", source, re.S)
        if match:
            sections["26"] = match.group(1)
    return sections


def load_proper_nouns() -> set[str]:
    names = set(PROPER_NOUNS)
    if GLOSSARY_PATH.exists():
        glossary = json.loads(GLOSSARY_PATH.read_text(encoding="utf-8-sig"))
        for item in glossary:
            en = item.get("en", "")
            # Only single-token proper/glossary names are removed as single words.
            tokens = re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?", en)
            if len(tokens) == 1:
                names.add(tokens[0].lower())
            if en.strip().lower().startswith("the "):
                # "the alchemist", "the Englishman", etc.: the common noun stays useful,
                # except person/place names already listed above.
                pass
    return names


def word_tokens(text: str) -> list[str]:
    text = text.replace("\u2019", "'").replace("\u2018", "'")
    return re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?", text.lower())


def lemma_text(text: str) -> list[str]:
    out = []
    for tok in word_tokens(text):
        tok = normalize_token(tok)
        if not tok:
            continue
        out.append(lemmatize(tok))
    return out


def phrase_pattern(phrase: str) -> re.Pattern:
    words = phrase.lower().split()
    pieces = []
    for word in words:
        if word == "one's":
            pieces.append(r"(?:one's|his|her|my|your|their|our)")
        elif word.endswith("s") and word[:-1] in IRREGULAR.values():
            pieces.append(re.escape(word))
        else:
            forms = {word, word + "s", word + "es", word + "ed", word + "ing"}
            base = word
            if base.endswith("e"):
                forms.discard(word + "ed")
                forms.add(word + "d")
                forms.discard(word + "ing")
                forms.add(word[:-1] + "ing")
            if len(base) >= 2 and base[-1] not in VOWELS and base[-2] in VOWELS:
                forms.add(base + base[-1] + "ed")
                forms.add(base + base[-1] + "ing")
            pieces.append("(?:" + "|".join(sorted(forms, key=len, reverse=True)) + ")")
    return re.compile(r"\b" + r"\s+".join(pieces) + r"\b", re.IGNORECASE)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(OUT_PATH))
    args = parser.parse_args()

    sections = load_sections()
    if len(sections) < 26:
        print(f"WARNING: found {len(sections)} sections (expected 26)")
    proper = load_proper_nouns()

    # Raw uninflected vocabulary, used to pick the best base form.
    raw_vocab: set[str] = set()
    for text in sections.values():
        for raw in re.findall(r"[A-Za-z]+", text.lower()):
            raw_vocab.add(raw)

    counts: Counter[str] = Counter()
    where: defaultdict[str, set[str]] = defaultdict(set)
    word_type: dict[str, str] = {}

    for sid in sorted(sections):
        text = sections[sid]
        # Single words.
        raw_words = re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?", text.replace("\u2019", "'"))
        for raw in raw_words:
            low = normalize_token(raw)
            if not low or any(ch.isdigit() for ch in low):
                continue
            if "'" in low:
                if low.endswith("'s"):
                    low = low[:-2]  # possessive -> base word
                else:
                    continue  # skip contractions (don't, i'm, you'll...)
            lemma = lemmatize(low, raw_vocab)
            if lemma in STOP_WORDS or low in STOP_WORDS:
                continue
            if lemma in proper or low in proper:
                continue
            if len(lemma) < 3 or lemma in {"everyth", "someth", "anyth", "noth"}:
                continue
            if lemma in STOP_WORDS:
                continue
            counts[lemma] += 1
            where[lemma].add(sid)
            word_type[lemma] = "word"
        # Idioms / phrasal verbs.
        lowered = text.replace("\u2019", "'")
        for phrase in PHRASES:
            pat = phrase_pattern(phrase)
            found = pat.findall(lowered)
            if not found:
                continue
            key = phrase.lower()
            counts[key] += len(found)
            where[key].add(sid)
            word_type[key] = "idiom"

    items = [
        {
            "en": key,
            "freq": counts[key],
            "sections": sorted(where[key]),
            "type": word_type[key],
        }
        for key in counts
    ]
    items.sort(key=lambda item: (-item["freq"], item["en"]))

    out_path = Path(args.out)
    out_path.write_text(json.dumps(items, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    words = [i for i in items if i["type"] == "word"]
    idioms = [i for i in items if i["type"] == "idiom"]
    print(f"Sections read: {len(sections)}")
    print(f"Words: {len(words)}; idioms/phrases: {len(idioms)}; total candidates: {len(items)}")
    print(f"Freq>=2: {sum(1 for i in items if i['freq'] >= 2)}; freq>=3: {sum(1 for i in items if i['freq'] >= 3)}")
    print(f"Wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
