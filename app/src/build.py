"""Build the v0.5 offline explorer from two local annotated corpora."""
import argparse
import html
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

from resources import POS, categories, match, norm, resources

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples"
TOKEN = re.compile(r"[A-Za-z]+(?:['’\-][A-Za-z]+)*")


def corpus(documents):
    """Validate annotations against source spans and preserve character offsets."""
    docs, occurrences, keys = {}, [], []
    for record in documents:
        pid, year = record["id"], record["year"]
        if type(pid) != int or pid <= 0 or pid in docs or type(year) != int:
            raise ValueError("Use positive, unique integer IDs and integer years")
        if not record["sentences"] or not isinstance(record["title"], str) or not record["title"].strip():
            raise ValueError(f"Missing title or sentences in {pid}")
        lines = []
        base = 0
        for text, annotations in record["sentences"]:
            spans, tagged = list(TOKEN.finditer(text)), annotations.split()
            if not spans or len(spans) != len(tagged):
                raise ValueError(f"Token count mismatch in document {pid}, line {len(lines)+1}")
            for span, token in zip(spans, tagged):
                fields = token.split("/")
                if len(fields) not in (2, 3) or fields[0] != span[0] or fields[-1] not in POS:
                    raise ValueError(f"Annotation mismatch in {pid} at {span.start()+base}")
                lemma = norm(fields[-2])
                if not TOKEN.fullmatch(lemma):
                    raise ValueError(f"Invalid lemma in {pid}")
                keys.append((norm(span[0]), lemma, fields[-1]))
                occurrences.append([pid, base + span.start(), base + span.end(),
                                    base, base + len(text), span[0]])
            lines.append(text)
            base += len(text) + 1
        docs[pid] = [year, " · ", record["title"], "\n".join(lines)]
    if not docs:
        raise ValueError("Both corpora need at least one document")
    return docs, occurrences, keys


def signed_g(a, b, n, m):
    """Signed likelihood ratio statistic for a 2 by 2 table."""
    if a * m == b * n:
        return 0.0
    p = (a + b) / (n + m)
    def cell(x, expected):
        return x * math.log(x / expected) if x else 0.0
    total = sum(cell(x, size * p) + cell(size-x, size * (1-p))
                for x, size in [(a, n), (b, m)])
    return math.copysign(2 * total, a * m - b * n)


def keyness(f, d, g, h, totals):
    n, _, F, R, m = totals
    ll, td = signed_g(f, g, F, R), signed_g(d, h, n, m)
    hit = f >= 3 and d >= 5 and max(ll, td) >= 3.84
    return [f, d, g, h, ll, td, int(hit), f * 1e6 / F,
            g * 1e6 / R, math.log2(f * R / (F * (g or 0.5)))]


def external_rate(key, counts, sizes, rates):
    if key not in rates:
        return None
    rate = rates[key]
    total, freq = sum(sizes.values()), sum(counts.values())
    pm = freq * 1e6 / total
    leave_out = [(freq-counts[y]) * 1e6 / (total-size) / rate
                 for y, size in sizes.items() if rate and size < total]
    return [key[1], freq, pm, rate, pm / rate if rate else None, min(leave_out, default=None)]


def analyze(folder):
    data = json.loads((folder / "corpus.json").read_text("utf-8-sig"))
    docs, occ, tokens = corpus(data["target"])
    ref, other, reference = corpus(data["reference"])
    fam, ce, rates = resources(folder)
    years = Counter(docs[o[0]][0] for o in occ)
    totals = [len(docs), len(years), len(tokens), len(reference), len(ref)]

    # A mapping binds one actual spelling to a single lemma and POS.
    groups, topic_ids, links = defaultdict(list), {}, []
    joins = {"lemma": defaultdict(list), "form": defaultdict(list)}
    for i, t in enumerate(tokens):
        groups[t].append(i)
    for (form, lemma, pos), ids in groups.items():
        levels = match(ce, form, lemma, pos)
        topic_keys = dict.fromkeys(k for row in levels for k in categories(row))
        topics = [topic_ids.setdefault(k, len(topic_ids)) for k in topic_keys]
        joins["lemma"][lemma, pos].append(len(links))
        joins["form"][form, pos].append(len(links))
        links.append([form, lemma, sorted(fam.get(form, ())), levels, "", ids, topics])

    rows, facets = {}, {}
    for mode, units in joins.items():
        def unit(t):
            return t[0] if mode == "form" else t[1:]
        # Form-level comparison pools POS, while the displayed rows retain POS.
        left, right = defaultdict(Counter), defaultdict(Counter)
        for t, o in zip(tokens, occ):
            left[unit(t)][o[0]] += 1
        for t, o in zip(reference, other):
            right[unit(t)][o[0]] += 1
        rows[mode], facets[mode] = [], []
        for key, mapping in sorted(units.items()):
            ids = sorted(i for j in mapping for i in links[j][5])
            passages = Counter(occ[i][0] for i in ids)
            counts = Counter(docs[occ[i][0]][0] for i in ids)
            ext = external_rate(key, counts, years, rates) if mode == "lemma" else None
            rows[mode].append([*key, len(ids), len(passages), len(counts),
                               max(passages.values()) / len(ids), ids, ext])
            k = key if mode == "lemma" else key[0]
            a, b = left[k], right[k]
            facets[mode].append([mapping, keyness(sum(a.values()), len(a),
                                                  sum(b.values()), len(b), totals)])
    assert all(sum(x[2] for x in table) == len(occ) for table in rows.values())
    return dict(docs=docs, occ=occ, rows=rows, links=links, topics=list(topic_ids),
                facets=facets, totals=totals, name=str(data["name"]))


def render(data, demo=False):
    src = ROOT / "src"
    template = (src / "page.html").read_text("utf8")
    years = sorted({v[0] for v in data["docs"].values()})
    period = str(years[0]) if len(years) == 1 else f"{years[0]}–{years[-1]}"
    scope = f"{len(data['docs'])} 篇 · {period}"
    intro = ("原创演示 · 试选 2K、B1 和「校园水域」，点开 pond 看原句。等级与词频表为模拟值。"
             if demo else "组合词族等级、主题和频率条件，在原句里比较不同用法。")
    # Escape '<' even in raw-text JSON blocks to prevent closing the script tag.
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    fields = {"LICENSE": (ROOT.parent / "LICENSE").read_text("utf8").strip(),
              "DATA": payload.replace("<", r"\u003c"), "INTRO": intro, "SCOPE": scope,
              "FOOT": html.escape(data["name"]) + " · ",
              "APP": (src / "app.js").read_text("utf8")}
    return re.sub(r"@@([A-Z]+)@@", lambda m: fields[m[1]], template)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, help="Local dataset directory (omit for demo)")
    args = parser.parse_args()
    demo = args.input is None
    payload = analyze(DEMO if demo else args.input)
    path = ROOT / "build" / ("demo.html" if demo else "local.html")
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(render(payload, demo).encode("utf8"))
    print(f"{path.name}: {len(payload['docs'])} documents, {len(payload['rows']['lemma'])} entries")
