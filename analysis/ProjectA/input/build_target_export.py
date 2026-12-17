#!/usr/bin/env python
"""Rebuild the v0.1.1 Kitconc pilot target export from an existing SQLite database.

Read-only with respect to SQLite. Does not run spaCy.
Usage: python build_target_export.py PATH_TO_SQLITE OUTPUT_FOLDER [--run-id 1]
"""
from pathlib import Path
from collections import Counter, defaultdict
import argparse
import csv
import hashlib
import re
import sqlite3

TOKEN_RE = re.compile(r"[A-Za-z]+(?:['’\-][A-Za-z]+)*")
PAREN_RE = re.compile(r"[\(（][^\)\）]*[)\）]", re.DOTALL)
CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def mask_cjk_parentheticals(text: str) -> str:
    """Mask CJK glosses in parentheses without changing character offsets."""
    chars = list(text)
    for match in PAREN_RE.finditer(text):
        if CJK_RE.search(match.group()):
            for i in range(match.start(), match.end()):
                if chars[i] not in "\r\n":
                    chars[i] = " "
    return "".join(chars)


def write_csv(path: Path, rows, fields=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = list(rows[0].keys()) if rows else []
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("database", type=Path)
    parser.add_argument("output_folder", type=Path)
    parser.add_argument("--run-id", type=int, default=1)
    args = parser.parse_args()

    db = args.database.resolve()
    out = args.output_folder.resolve()
    run_id = args.run_id

    con = sqlite3.connect(str(db))
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA query_only=ON")
    run = con.execute("SELECT status FROM analysis_runs WHERE run_id=?", (run_id,)).fetchone()
    if run is None or run["status"] != "completed":
        raise SystemExit(f"analysis run {run_id} is missing or not completed")

    passages = con.execute("""SELECT p.passage_id,p.paper_id,p.passage_label,p.raw_passage,
        p.normalized_passage,p.quality_status,p.token_count,pa.year,pa.category_raw
        FROM passages p JOIN papers pa USING(paper_id)
        WHERE p.quality_status='unverified'
        ORDER BY pa.year,p.paper_id,p.source_index,p.passage_id""").fetchall()

    for folder in ("target_raw", "target_normalized", "target_pretagged"):
        (out / folder).mkdir(parents=True, exist_ok=True)

    # Optional audit file is bundled with v0.1.1. It flags known lemma-version differences.
    lemma_audit_path = Path(__file__).resolve().parent / "lemma_audit_22.csv"
    audit_by_id = {}
    if lemma_audit_path.exists():
        with lemma_audit_path.open("r", encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                try:
                    audit_by_id[int(row["occurrence_id"])] = row
                except (KeyError, TypeError, ValueError):
                    pass

    manifest = []
    by_passage = []
    overall = Counter()
    excluded = []
    tokenization_check = []
    map_agg = {}

    for p in passages:
        pid = int(p["passage_id"])
        category = re.sub(r"[^A-Za-z0-9_-]+", "_", str(p["category_raw"] or "unknown")).strip("_")
        filename = f"gaokao_{int(p['year'])}_paper{int(p['paper_id'])}_p{pid}_{category}.txt"

        raw_text = p["raw_passage"] or ""
        normalized_text = p["normalized_passage"] or ""
        (out / "target_raw" / filename).write_text(raw_text, encoding="utf-8")
        (out / "target_normalized" / filename).write_text(normalized_text, encoding="utf-8")

        occ = con.execute("""SELECT o.occurrence_id,o.sentence_id,o.token_order,o.surface,o.char_start,o.char_end,
            a.lemma,a.pos_fine,a.pos_coarse,a.alignment_status
            FROM occurrences o
            JOIN occurrence_analyses a ON a.occurrence_id=o.occurrence_id AND a.run_id=?
            WHERE o.passage_id=? ORDER BY o.token_order""", (run_id, pid)).fetchall()

        # Verify that the reconstructed source-token regex exactly matches DB occurrence spans.
        masked = mask_cjk_parentheticals(normalized_text)
        regex_spans = {(m.start(), m.end()) for m in TOKEN_RE.finditer(masked)}
        db_spans = {(int(r["char_start"]), int(r["char_end"])) for r in occ}
        tokenization_check.append({
            "passage_id": pid,
            "year": p["year"],
            "db_occurrence_spans": len(db_spans),
            "regex_spans_after_cjk_mask": len(regex_spans),
            "matched_spans": len(regex_spans & db_spans),
            "regex_extra_spans": len(regex_spans - db_spans),
            "db_missing_spans": len(db_spans - regex_spans),
        })
        if regex_spans != db_spans:
            raise RuntimeError(f"Source tokenization rule does not reproduce passage {pid}; inspect tokenization_rule_check.csv")

        counts = Counter(r["alignment_status"] for r in occ)
        exact = [r for r in occ if r["alignment_status"] == "exact_single_token"
                 and r["pos_fine"] is not None and r["lemma"] is not None and r["sentence_id"] is not None]
        sentence_groups = defaultdict(list)
        for r in exact:
            sentence_groups[int(r["sentence_id"])].append(r)
        sentence_ids = sorted(sentence_groups, key=lambda sid: min(x["token_order"] for x in sentence_groups[sid]))
        lines = []
        for sid in sentence_ids:
            tokens = []
            for r in sorted(sentence_groups[sid], key=lambda x: x["token_order"]):
                if "/" not in str(r["surface"]):
                    tokens.append(f"{r['surface']}/{r['pos_fine']}")
            if tokens:
                lines.append(" ".join(tokens))

        pretagged_tokens = sum(len(line.split()) for line in lines)
        if pretagged_tokens != len(exact):
            raise RuntimeError(f"Pre-tagged token count mismatch in {filename}: {pretagged_tokens} != {len(exact)}")
        (out / "target_pretagged" / filename).write_text("\n".join(lines), encoding="utf-8")

        total = len(occ)
        excluded_count = total - len(exact)
        manifest.append({
            "filename": filename, "passage_id": pid, "paper_id": p["paper_id"], "year": p["year"],
            "category": p["category_raw"], "passage_label": p["passage_label"],
            "db_token_count": p["token_count"], "all_occurrence_records": total,
            "pretagged_exact_tokens": pretagged_tokens, "excluded_nonexact_records": excluded_count,
            "pretagged_sentence_lines": len(lines),
        })
        by_passage.append({
            "passage_id": pid, "year": p["year"], "total_occurrences": total,
            "exact_single_token": counts["exact_single_token"],
            "multi_token_span": counts["multi_token_span"], "partial_token": counts["partial_token"],
            "other": sum(v for k, v in counts.items() if k not in {"exact_single_token", "multi_token_span", "partial_token"}),
            "pretagged_exact_tokens": pretagged_tokens, "pretagged_sentence_lines": len(lines),
        })

        for r in occ:
            overall[r["alignment_status"]] += 1
            if r["alignment_status"] == "exact_single_token" and r["pos_fine"] is not None and r["lemma"] is not None:
                key = (str(r["surface"]).lower(), str(r["lemma"]).lower(), str(r["pos_fine"]), str(r["pos_coarse"] or ""))
                d = map_agg.setdefault(key, {
                    "count": 0, "passages": set(), "years": set(), "variants": set(),
                    "audit_ids": set(), "audit_notes": set(), "audit_old_new": set(),
                })
                d["count"] += 1
                d["passages"].add(pid)
                d["years"].add(int(p["year"]))
                d["variants"].add(str(r["surface"]))
                audit = audit_by_id.get(int(r["occurrence_id"]))
                if audit:
                    d["audit_ids"].add(int(r["occurrence_id"]))
                    old = audit.get("old_lemma_3_8_11", "")
                    new = audit.get("new_lemma_3_8_21_rule_patch", "")
                    d["audit_old_new"].add(f"{old}→{new}")
                    note = (audit.get("context_review", "") or "").strip()
                    if note:
                        d["audit_notes"].add(note)
            elif r["alignment_status"] != "exact_single_token":
                text = normalized_text
                start, end = int(r["char_start"]), int(r["char_end"])
                excluded.append({
                    "occurrence_id": r["occurrence_id"], "passage_id": pid, "year": p["year"],
                    "category": p["category_raw"], "surface": r["surface"],
                    "alignment_status": r["alignment_status"], "sentence_id": r["sentence_id"],
                    "token_order": r["token_order"], "char_start": start, "char_end": end,
                    "context_normalized": text[max(0, start - 70):min(len(text), end + 70)],
                })

    write_csv(out / "target_manifest.csv", manifest)
    write_csv(out / "alignment_summary_by_passage.csv", by_passage)
    all_occurrences = sum(overall.values())
    write_csv(out / "alignment_summary_overall.csv", [
        {"alignment_status": status, "occurrence_records": count,
         "share_of_records": round(count / all_occurrences, 6) if all_occurrences else 0}
        for status, count in sorted(overall.items())
    ])
    write_csv(out / "alignment_excluded_audit.csv", excluded)
    write_csv(out / "tokenization_rule_check.csv", tokenization_check)

    map_rows = []
    for (surface, lemma, pos_fine, pos_coarse), d in sorted(map_agg.items()):
        map_rows.append({
            "surface_lower": surface, "lemma": lemma, "pos_fine": pos_fine, "pos_coarse": pos_coarse,
            "occurrence_count": d["count"], "passage_coverage": len(d["passages"]),
            "year_coverage": len(d["years"]), "years": ";".join(map(str, sorted(d["years"]))),
            "surface_variants": ";".join(sorted(d["variants"])),
            "lemma_audit_occurrence_count": len(d["audit_ids"]),
            "lemma_audit_occurrence_ids": ";".join(map(str, sorted(d["audit_ids"]))),
            "lemma_audit_old_to_new": ";".join(sorted(d["audit_old_new"])),
            "lemma_audit_notes": ";".join(sorted(d["audit_notes"])),
        })
    lemma_counts = Counter()
    pos_counts = Counter()
    lemma_pos_counts = Counter()
    for row in map_rows:
        lemma_counts[row["surface_lower"]] += 1  # refined below using unique lemma/POS sets
    surface_lemmas = defaultdict(set)
    surface_pos = defaultdict(set)
    surface_lemma_pos = defaultdict(set)
    for row in map_rows:
        surface = row["surface_lower"]
        surface_lemmas[surface].add(row["lemma"])
        surface_pos[surface].add(row["pos_coarse"])
        surface_lemma_pos[surface].add((row["lemma"], row["pos_coarse"]))
    for row in map_rows:
        surface = row["surface_lower"]
        row["lemma_mapping_count"] = len(surface_lemmas[surface])
        row["pos_mapping_count"] = len(surface_pos[surface])
        row["lemma_pos_mapping_count"] = len(surface_lemma_pos[surface])
        row["lemma_mapping_status"] = "unique_lemma" if len(surface_lemmas[surface]) == 1 else "ambiguous_lemma"
        row["pos_mapping_status"] = "unique_pos" if len(surface_pos[surface]) == 1 else "ambiguous_pos"
    write_csv(out / "surface_lemma_pos_map.csv", map_rows)

    (out / "source_database_sha256.txt").write_text(f"{sha256(db)}  {db.name}\n", encoding="utf-8")
    con.close()
    print(f"Exported {len(manifest)} passages; {sum(r['pretagged_exact_tokens'] for r in manifest)} exact tokens; {len(excluded)} excluded records.")


if __name__ == "__main__":
    main()
