"""Local-only adapters for user-supplied word lists. Never download data."""
import csv
import math
import re
from collections import defaultdict

POS = set("NOUN VERB PROPN ADJ ADV PRON ADP DET AUX CCONJ SCONJ NUM PART INTJ X".split())
TAGS = {
    "noun": ["NOUN"], "verb": ["VERB"], "adjective": ["ADJ"],
    "adverb": ["ADV"], "number": ["NUM"], "conjunction": ["CCONJ", "SCONJ"],
    "pronoun": ["PRON"], "preposition": ["ADP"], "determiner": ["DET"],
    "interjection": ["INTJ"], "modal auxiliary": ["AUX"],
    "infinitive-to": ["PART"], "be-verb": ["AUX", "VERB"],
    "do-verb": ["VERB", "AUX"], "have-verb": ["VERB", "AUX"],
}


def norm(text):
    return str(text).strip().lower().replace("’", "'")


def table(folder, name, columns):
    path = folder / (name + ".csv")
    if path.exists():
        with path.open(encoding="utf-8-sig", newline="") as handle:
            records = csv.reader(handle)
            if next(records, []) != columns.split():
                raise ValueError(f"{path.name}: expected {columns}")
            for row in records:
                if len(row) != len(columns.split()):
                    raise ValueError(f"{path.name}: wrong column count at {records.line_num}")
                yield [cell.strip() for cell in row]


def excel(path, sheet=None):
    from openpyxl import load_workbook
    book = load_workbook(path, read_only=True, data_only=True)
    try:
        rows = (book[sheet] if sheet else book.active).values
        next(rows)
        yield from rows
    finally:
        book.close()


def families(folder):
    path = folder / "families.xlsx"
    if path.exists():
        if path.with_suffix(".csv").exists():
            raise ValueError("Choose one family list")
        for band, head, forms, _ in excel(path):
            # BNC/COCA v2 Excel stores members as spelling (count).
            if head is None:
                raise ValueError("Missing family head")
            # Excel can store the English headwords true and false as booleans.
            for form in [head] + re.findall(r"([^,()]+?)\s*\(\d+\)", forms or ""):
                yield str(form), str(head), norm(band).removesuffix("k")
    else:
        yield from table(folder, "families", "form head band")


def levels(folder):
    path = folder / "levels.xlsx"
    if path.exists():
        if path.with_suffix(".csv").exists():
            raise ValueError("Choose one level list")
        for row in excel(path, "ALL_sep"):
            yield [str(cell if cell is not None else "").strip() for cell in row]
    else:
        yield from table(folder, "levels", "headword pos level core1 core2 threshold")


def resources(folder):
    fam, ce, rates = defaultdict(set), defaultdict(list), {}
    for form, head, band in families(folder):
        if not norm(form) or not norm(head) or not 1 <= int(band) <= 25:
            raise ValueError("Invalid family entry")
        fam[norm(form)].add((int(band), norm(head)))
    for i, (word, tag, level, large, small, concept) in enumerate(levels(folder), 2):
        if not word or level not in {"A1", "A2", "B1", "B2"} or (small and not large):
            raise ValueError(f"Invalid level or topic at row {i}")
        for pos in TAGS.get(tag, [tag]):
            if pos not in POS:
                raise ValueError(f"Unknown POS at row {i}")
            ce[norm(word), pos].append([level, large, small, concept, word, tag, i])
    for lemma, pos, value in table(folder, "rates", "lemma pos per_million"):
        rate = float(value)
        key = norm(lemma), pos
        if not math.isfinite(rate) or not 0 <= rate <= 1e6 or pos not in POS or key in rates:
            raise ValueError("Invalid or duplicate external frequency")
        rates[key] = rate
    return fam, ce, rates


def match(ce, form, lemma, pos):
    direct = ce.get((form, pos), [])
    base = ce.get((lemma, pos), [])
    special = {"be-verb", "do-verb", "have-verb", "modal auxiliary"}
    return direct if not base or any(r[5] in special for r in direct) else base


def categories(row):
    _, parent, child, concept, *_ = row
    if parent:
        yield "Coreinventory1", parent, ""
    if child:
        yield "Coreinventory2", child, parent
    if concept:
        yield "Threshold", concept, ""
