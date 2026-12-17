#!/usr/bin/env python3
"""
GAOKAO Reading Corpus v0.3.3
Year-level stability analysis for the existing BNC whole-corpus lemma comparison.

This script:
1. Reads the existing v0.3.2 database without modifying it.
2. Reconstructs exam lemma/POS counts by year and passage from exact spaCy alignments.
3. Reuses the v0.3.2 POS comparison groups and all-occurrence denominators.
4. Performs leave-one-year-out sensitivity analysis against the existing BNC whole-corpus rates.
5. Copies the source database to a new output database and adds two analysis tables.
6. Exports reproducible CSV/JSON/Markdown reports.

No frequency is inferred for BNC entries published as 0.0. Those comparisons remain
unevaluable. This is a descriptive sensitivity analysis, not a significance test
or a vocabulary-learning-value score.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import shutil
import sqlite3
import statistics
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_VERSION = "gaokao_reference_stability_v0.3.3"
SOURCE_SCHEMA_VERSION = "0.3.2"
TARGET_SCHEMA_VERSION = "0.3.3"
REFERENCE_ID = "BNC1994_WHOLE_CORPUS_LEMMA"
SCOPE = "unverified"
UNIT = "lemma"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def hash_table(conn: sqlite3.Connection, table: str) -> str:
    h = hashlib.sha256()
    cur = conn.execute(f'SELECT * FROM "{table}" ORDER BY rowid')
    for row in cur:
        h.update(json.dumps(tuple(row), ensure_ascii=False, default=str,
                            separators=(",", ":")).encode("utf-8"))
        h.update(b"\n")
    return h.hexdigest()


def comparison_groups(pos: str) -> tuple[str, ...]:
    """Exactly reproduce the v0.3.2 exam-side POS comparison policy."""
    if pos in ("VERB", "AUX"):
        return ("VERB_AUX",)
    if pos in ("CCONJ", "SCONJ"):
        return ("CONJ",)
    if pos in ("DET", "PRON"):
        return (pos, "DET_PRON")
    return (pos,)


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def write_chinese_csv(path: Path, rows: list[dict], fields: list[str],
                     labels: dict[str, str]) -> None:
    """Export a reader-friendly CSV with Chinese column and POS labels."""
    pos_labels = {
        "ADJ": "形容词（ADJ）", "ADP": "介词（ADP）", "ADV": "副词（ADV）",
        "AUX": "助动词（AUX）", "CCONJ": "并列连词（CCONJ）",
        "CONJ": "连词合并组（CONJ）", "DET": "限定词（DET）",
        "DET_PRON": "限定词与代词合并组（DET_PRON）",
        "INTJ": "感叹词（INTJ）", "NOUN": "普通名词（NOUN）",
        "NUM": "数词（NUM）", "PART": "小品词（PART）",
        "PRON": "代词（PRON）", "PROPN": "专有名词（PROPN）",
        "PUNCT": "标点符号（PUNCT）", "SCONJ": "从属连词（SCONJ）",
        "SYM": "符号（SYM）", "VERB": "动词（VERB）",
        "VERB_AUX": "动词与助动词合并组（VERB_AUX）",
        "X": "其他或未知类别（X）", "SPACE": "空格（SPACE）",
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([labels.get(field, field) for field in fields])
        for row in rows:
            values = []
            for field in fields:
                value = row.get(field, "")
                if field == "pos_coarse":
                    value = pos_labels.get(value, value)
                values.append(value)
            writer.writerow(values)


def create_tables(conn: sqlite3.Connection) -> None:
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS reference_comparison_yearly (
        run_id INTEGER NOT NULL REFERENCES analysis_runs(run_id),
        scope TEXT NOT NULL,
        reference_id TEXT NOT NULL REFERENCES reference_corpora(reference_id),
        unit TEXT NOT NULL,
        term TEXT NOT NULL,
        pos_coarse TEXT NOT NULL,
        year INTEGER NOT NULL,
        exam_frequency INTEGER NOT NULL CHECK(exam_frequency >= 0),
        exam_denominator_tokens INTEGER NOT NULL CHECK(exam_denominator_tokens > 0),
        exam_per_million REAL NOT NULL,
        reference_per_million REAL NOT NULL,
        rate_ratio REAL,
        log2_rate_ratio REAL,
        PRIMARY KEY(run_id, scope, reference_id, unit, term, pos_coarse, year)
    );

    CREATE INDEX IF NOT EXISTS idx_reference_comparison_yearly_term
      ON reference_comparison_yearly(reference_id, term, pos_coarse, year);

    CREATE TABLE IF NOT EXISTS reference_comparison_stability (
        run_id INTEGER NOT NULL REFERENCES analysis_runs(run_id),
        scope TEXT NOT NULL,
        reference_id TEXT NOT NULL REFERENCES reference_corpora(reference_id),
        unit TEXT NOT NULL,
        term TEXT NOT NULL,
        pos_coarse TEXT NOT NULL,
        exam_frequency INTEGER NOT NULL CHECK(exam_frequency > 0),
        exam_denominator_tokens INTEGER NOT NULL CHECK(exam_denominator_tokens > 0),
        exam_per_million REAL NOT NULL,
        reference_per_million REAL NOT NULL,
        full_log2_rate_ratio REAL,
        document_frequency INTEGER NOT NULL,
        year_frequency INTEGER NOT NULL,
        max_document_share REAL NOT NULL,
        dispersion_dp REAL NOT NULL,
        max_year_share REAL NOT NULL,
        loo_min_rate_ratio REAL,
        loo_max_rate_ratio REAL,
        loo_min_log2_rate_ratio REAL,
        loo_max_log2_rate_ratio REAL,
        loo_max_abs_log2_shift REAL,
        loo_zero_exclusions INTEGER NOT NULL,
        loo_direction_stable INTEGER CHECK(loo_direction_stable IN (0,1)),
        PRIMARY KEY(run_id, scope, reference_id, unit, term, pos_coarse)
    );

    CREATE INDEX IF NOT EXISTS idx_reference_comparison_stability_term
      ON reference_comparison_stability(reference_id, term, pos_coarse);
    """)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build v0.3.3 year-level stability analysis from a v0.3.2 database."
    )
    parser.add_argument("--database", required=True, type=Path,
                        help="Source v0.3.2 SQLite database (never modified).")
    parser.add_argument("--output", required=True, type=Path,
                        help="New v0.3.3 SQLite database.")
    parser.add_argument("--output-dir", type=Path,
                        default=Path("reference_stability_v0_3_3_outputs"))
    parser.add_argument("--overwrite", action="store_true",
                        help="Replace the output database and generated reports if they exist.")
    args = parser.parse_args()

    source = args.database.resolve()
    output = args.output.resolve()
    output_dir = args.output_dir.resolve()

    if not source.exists():
        raise FileNotFoundError(f"Source database not found: {source}")
    if source == output:
        raise ValueError("Output database must differ from the source database.")
    if output.exists() and not args.overwrite:
        raise FileExistsError(f"Output database already exists: {output}. Use --overwrite.")
    if output.exists():
        output.unlink()

    output.parent.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, output)

    conn = sqlite3.connect(output)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")

    try:
        meta = dict(conn.execute("SELECT key,value FROM metadata"))
        if meta.get("schema_version") != SOURCE_SCHEMA_VERSION:
            raise RuntimeError(
                f"Expected schema_version {SOURCE_SCHEMA_VERSION}; found {meta.get('schema_version')!r}."
            )

        source_run = conn.execute("""
            SELECT run_id FROM analysis_runs
            WHERE status='completed' ORDER BY run_id DESC LIMIT 1
        """).fetchone()
        if source_run is None:
            raise RuntimeError("No completed analysis run found.")
        source_run_id = int(source_run["run_id"])

        # Hash every pre-existing table except run/metadata bookkeeping.
        excluded_hash_tables = {"analysis_runs", "metadata", "metadata_v0_2", "sqlite_sequence"}
        original_tables = [
            r["name"] for r in conn.execute("""
                SELECT name FROM sqlite_master WHERE type='table'
                ORDER BY name
            """)
            if r["name"] not in excluded_hash_tables
        ]
        hashes_before = {t: hash_table(conn, t) for t in original_tables}

        comparisons = conn.execute("""
            SELECT term, pos_coarse, exam_frequency, exam_per_million,
                   reference_per_million, log2_rate_ratio, exam_denominator_tokens
            FROM reference_comparisons
            WHERE scope=? AND reference_id=? AND unit=?
            ORDER BY term, pos_coarse
        """, (SCOPE, REFERENCE_ID, UNIT)).fetchall()
        if not comparisons:
            raise RuntimeError("No existing unverified BNC whole-corpus lemma comparisons found.")

        # Denominator: all source word occurrences, matching v0.3.2.
        year_den_rows = conn.execute("""
            SELECT pa.year, COUNT(o.occurrence_id) AS denominator_tokens,
                   COUNT(DISTINCT p.passage_id) AS passages
            FROM passages p
            JOIN papers pa USING(paper_id)
            JOIN occurrences o USING(passage_id)
            WHERE p.quality_status='unverified'
            GROUP BY pa.year ORDER BY pa.year
        """).fetchall()
        years = [int(r["year"]) for r in year_den_rows]
        year_den = {int(r["year"]): int(r["denominator_tokens"]) for r in year_den_rows}
        total_den = sum(year_den.values())
        passage_count = sum(int(r["passages"]) for r in year_den_rows)

        stored_denominators = {int(r["exam_denominator_tokens"]) for r in comparisons}
        if stored_denominators != {total_den}:
            raise RuntimeError(
                f"Year denominator sum ({total_den}) does not match stored comparison denominator(s) "
                f"({sorted(stored_denominators)})."
            )

        # Exact-aligned lemma counts by year and passage, before applying comparison groups.
        exact_rows = conn.execute("""
            SELECT p.passage_id, pa.year, oa.lemma, oa.pos_coarse
            FROM passages p
            JOIN papers pa USING(paper_id)
            JOIN occurrences o USING(passage_id)
            JOIN occurrence_analyses oa
              ON oa.occurrence_id=o.occurrence_id AND oa.run_id=?
            WHERE p.quality_status='unverified'
              AND oa.alignment_status='exact_single_token'
              AND oa.lemma IS NOT NULL AND oa.pos_coarse IS NOT NULL
            ORDER BY pa.year, p.passage_id, oa.lemma, oa.pos_coarse
        """, (source_run_id,)).fetchall()

        # Exact-lemma denominator for DP, and source-token denominator for comparisons.
        doc_exact_den = defaultdict(int)
        year_counts = defaultdict(int)
        doc_counts = defaultdict(int)
        for r in exact_rows:
            pid = int(r["passage_id"])
            year = int(r["year"])
            doc_exact_den[pid] += 1
            for group in comparison_groups(r["pos_coarse"]):
                key = (r["lemma"], group)
                year_counts[(key, year)] += 1
                doc_counts[(key, pid)] += 1

        exact_lemma_total = sum(doc_exact_den.values())
        if exact_lemma_total == 0:
            raise RuntimeError("No exact-aligned lemma occurrences found in the selected scope.")

        doc_source_den_rows = conn.execute("""
            SELECT p.passage_id, COUNT(o.occurrence_id) AS denominator_tokens
            FROM passages p
            JOIN occurrences o USING(passage_id)
            WHERE p.quality_status='unverified'
            GROUP BY p.passage_id
        """).fetchall()
        doc_source_den = {
            int(r["passage_id"]): int(r["denominator_tokens"])
            for r in doc_source_den_rows
        }
        if len(doc_source_den) != passage_count:
            raise RuntimeError("Passage denominator count does not match selected passage count.")

        # Map existing comparison rows and confirm reconstructed frequencies exactly match.
        comparison_map = {}
        for r in comparisons:
            key = (r["term"], r["pos_coarse"])
            comparison_map[key] = {
                "exam_frequency": int(r["exam_frequency"]),
                "exam_per_million": float(r["exam_per_million"]),
                "reference_per_million": float(r["reference_per_million"]),
                "full_log2_rate_ratio": (
                    float(r["log2_rate_ratio"]) if r["log2_rate_ratio"] is not None else None
                ),
            }

        yearly_rows = []
        stability_rows = []
        mismatches = []

        for key, cmp in comparison_map.items():
            term, pos = key
            year_freqs = {y: int(year_counts.get((key, y), 0)) for y in years}
            total_freq = sum(year_freqs.values())
            if total_freq != cmp["exam_frequency"]:
                mismatches.append({
                    "term": term, "pos_coarse": pos,
                    "stored_frequency": cmp["exam_frequency"],
                    "reconstructed_frequency": total_freq
                })
                continue

            # Article-level concentration and DP (same lemma-token denominator as v0.3.2).
            per_doc = {
                pid: int(count) for (k, pid), count in doc_counts.items()
                if k == key
            }
            document_frequency = len(per_doc)
            max_document_share = max(per_doc.values()) / total_freq
            dispersion_dp = 0.5 * sum(
                abs(
                    per_doc.get(pid, 0) / total_freq
                    - doc_exact_den[pid] / exact_lemma_total
                )
                for pid in doc_exact_den
            )

            year_frequency = sum(1 for n in year_freqs.values() if n > 0)
            max_year_share = max(year_freqs.values()) / total_freq
            exam_rate = total_freq / total_den * 1_000_000
            ref_rate = cmp["reference_per_million"]

            # Check the full-corpus rate against v0.3.2 before proceeding.
            if not math.isclose(exam_rate, cmp["exam_per_million"], rel_tol=1e-12, abs_tol=1e-12):
                raise RuntimeError(
                    f"Full-corpus rate mismatch for {term}/{pos}: "
                    f"{exam_rate} != {cmp['exam_per_million']}"
                )

            loo_ratios = []
            loo_logs = []
            loo_zero_exclusions = 0

            for year in years:
                count_y = year_freqs[year]
                denominator_y = year_den[year]
                yearly_rate = count_y / denominator_y * 1_000_000
                if ref_rate > 0:
                    rate_ratio = yearly_rate / ref_rate
                    log_ratio = math.log2(rate_ratio) if rate_ratio > 0 else None
                else:
                    rate_ratio = None
                    log_ratio = None

                yearly_rows.append({
                    "term": term,
                    "pos_coarse": pos,
                    "year": year,
                    "exam_frequency": count_y,
                    "exam_denominator_tokens": denominator_y,
                    "exam_per_million": yearly_rate,
                    "reference_per_million": ref_rate,
                    "rate_ratio": rate_ratio,
                    "log2_rate_ratio": log_ratio,
                })

                if ref_rate > 0:
                    remaining_count = total_freq - count_y
                    remaining_den = total_den - denominator_y
                    if remaining_count == 0:
                        ratio = 0.0
                        loo_zero_exclusions += 1
                    else:
                        remaining_rate = remaining_count / remaining_den * 1_000_000
                        ratio = remaining_rate / ref_rate
                        loo_logs.append(math.log2(ratio))
                    loo_ratios.append(ratio)

            if ref_rate > 0:
                loo_min_ratio = min(loo_ratios)
                loo_max_ratio = max(loo_ratios)
                loo_min_log = min(loo_logs) if loo_logs else None
                loo_max_log = max(loo_logs) if loo_logs else None
                full_log = cmp["full_log2_rate_ratio"]
                max_abs_shift = (
                    max(abs(x - full_log) for x in loo_logs)
                    if full_log is not None and loo_logs else None
                )
                if loo_zero_exclusions == 0:
                    if full_log is not None and full_log >= 0:
                        direction_stable = int(all(x >= 1 for x in loo_ratios))
                    elif full_log is not None:
                        direction_stable = int(all(x <= 1 for x in loo_ratios))
                    else:
                        direction_stable = None
                else:
                    direction_stable = 0
            else:
                loo_min_ratio = loo_max_ratio = None
                loo_min_log = loo_max_log = max_abs_shift = None
                direction_stable = None

            stability_rows.append({
                "term": term,
                "pos_coarse": pos,
                "exam_frequency": total_freq,
                "exam_denominator_tokens": total_den,
                "exam_per_million": exam_rate,
                "reference_per_million": ref_rate,
                "full_log2_rate_ratio": cmp["full_log2_rate_ratio"],
                "document_frequency": document_frequency,
                "year_frequency": year_frequency,
                "max_document_share": max_document_share,
                "dispersion_dp": dispersion_dp,
                "max_year_share": max_year_share,
                "loo_min_rate_ratio": loo_min_ratio,
                "loo_max_rate_ratio": loo_max_ratio,
                "loo_min_log2_rate_ratio": loo_min_log,
                "loo_max_log2_rate_ratio": loo_max_log,
                "loo_max_abs_log2_shift": max_abs_shift,
                "loo_zero_exclusions": loo_zero_exclusions,
                "loo_direction_stable": direction_stable,
            })

        if mismatches:
            raise RuntimeError(
                "Reconstructed exam frequencies do not match v0.3.2 for "
                f"{len(mismatches)} comparison keys. First mismatch: {mismatches[0]}"
            )

        if len(yearly_rows) != len(comparisons) * len(years):
            raise RuntimeError("Unexpected number of year-level comparison rows.")

        # Summaries used in the report.
        positive = [r for r in stability_rows if r["reference_per_million"] > 0]
        zero_reference = [r for r in stability_rows if r["reference_per_million"] == 0]
        over_2x = [r for r in positive if r["full_log2_rate_ratio"] is not None
                   and r["full_log2_rate_ratio"] >= 1]
        robust_2x = [r for r in over_2x if r["loo_min_rate_ratio"] is not None
                     and r["loo_min_rate_ratio"] >= 2]
        one_year = sum(1 for r in positive if r["year_frequency"] == 1)
        two_or_fewer_years = sum(1 for r in positive if r["year_frequency"] <= 2)
        one_document = sum(1 for r in positive if r["document_frequency"] == 1)

        frequency_thresholds = {}
        for threshold in (3, 5, 10, 20, 50):
            subset = [r for r in positive if r["exam_frequency"] >= threshold]
            subset_over = [r for r in subset if r["full_log2_rate_ratio"] is not None
                           and r["full_log2_rate_ratio"] >= 1]
            subset_robust = [r for r in subset_over if r["loo_min_rate_ratio"] is not None
                             and r["loo_min_rate_ratio"] >= 2]
            frequency_thresholds[str(threshold)] = {
                "matched_keys": len(subset),
                "overrepresented_at_least_2x": len(subset_over),
                "still_at_least_2x_after_any_year_removed": len(subset_robust),
                "robust_share_of_overrepresented": (
                    len(subset_robust) / len(subset_over) if subset_over else None
                ),
            }

        # Verify all original tables are unchanged before committing new analysis objects.
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        notes = {
            "script_version": SCRIPT_VERSION,
            "source_schema_version": SOURCE_SCHEMA_VERSION,
            "scope": SCOPE,
            "reference_id": REFERENCE_ID,
            "source_analysis_run_id": source_run_id,
            "years": years,
            "passages": passage_count,
            "source_occurrence_denominator": total_den,
            "exact_aligned_lemma_occurrences": exact_lemma_total,
            "comparison_keys": len(comparisons),
            "positive_reference_keys": len(positive),
            "rounded_zero_reference_keys": len(zero_reference),
            "leave_one_year_out_definition": (
                "Recalculate exam per-million rate after removing each single year, "
                "using the remaining all-occurrence denominator; compare with the same BNC rate."
            ),
            "dp_definition": (
                "0.5 * sum over passages of abs(term share in passage - exact-lemma-token "
                "share of passage); same denominator convention as v0.3.2 lexical_metrics."
            ),
            "frequency_threshold_sensitivity": frequency_thresholds,
            "limitations": [
                "BNC reference is whole corpus (spoken + written), not reading-only.",
                "UCREL List 1.1 rates are rounded; published 0.0 entries are not evaluated.",
                "Leave-one-year-out is a descriptive sensitivity check, not a significance test.",
                "The unverified scope means no known high-severity defect was recorded; it is not official-paper verification."
            ],
        }

        cur = conn.execute("""
            INSERT INTO analysis_runs
              (analysis_name, source_schema_version, spacy_version, model_name, model_version,
               created_at, completed_at, status, scope_definition, notes)
            VALUES (?, ?, NULL, NULL, NULL, ?, ?, 'completed', ?, ?)
        """, (
            "BNC comparison year-level stability analysis",
            SOURCE_SCHEMA_VERSION,
            now, now,
            "unverified 118 passages; exact-aligned lemma/POS numerators; all source occurrences "
            "as per-million denominators; 13 exam years; leave-one-year-out sensitivity.",
            json.dumps(notes, ensure_ascii=False, separators=(",", ":"))
        ))
        run_id = int(cur.lastrowid)

        create_tables(conn)

        yearly_db_rows = [
            (run_id, SCOPE, REFERENCE_ID, UNIT, r["term"], r["pos_coarse"], r["year"],
             r["exam_frequency"], r["exam_denominator_tokens"], r["exam_per_million"],
             r["reference_per_million"], r["rate_ratio"], r["log2_rate_ratio"])
            for r in yearly_rows
        ]
        stability_db_rows = [
            (run_id, SCOPE, REFERENCE_ID, UNIT, r["term"], r["pos_coarse"],
             r["exam_frequency"], r["exam_denominator_tokens"], r["exam_per_million"],
             r["reference_per_million"], r["full_log2_rate_ratio"],
             r["document_frequency"], r["year_frequency"], r["max_document_share"],
             r["dispersion_dp"], r["max_year_share"], r["loo_min_rate_ratio"],
             r["loo_max_rate_ratio"], r["loo_min_log2_rate_ratio"],
             r["loo_max_log2_rate_ratio"], r["loo_max_abs_log2_shift"],
             r["loo_zero_exclusions"], r["loo_direction_stable"])
            for r in stability_rows
        ]

        conn.executemany("""
            INSERT INTO reference_comparison_yearly
              (run_id,scope,reference_id,unit,term,pos_coarse,year,exam_frequency,
               exam_denominator_tokens,exam_per_million,reference_per_million,
               rate_ratio,log2_rate_ratio)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, yearly_db_rows)

        conn.executemany("""
            INSERT INTO reference_comparison_stability
              (run_id,scope,reference_id,unit,term,pos_coarse,exam_frequency,
               exam_denominator_tokens,exam_per_million,reference_per_million,
               full_log2_rate_ratio,document_frequency,year_frequency,
               max_document_share,dispersion_dp,max_year_share,
               loo_min_rate_ratio,loo_max_rate_ratio,loo_min_log2_rate_ratio,
               loo_max_log2_rate_ratio,loo_max_abs_log2_shift,
               loo_zero_exclusions,loo_direction_stable)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, stability_db_rows)

        conn.execute("INSERT OR REPLACE INTO metadata(key,value) VALUES('schema_version',?)",
                     (TARGET_SCHEMA_VERSION,))
        conn.execute("INSERT OR REPLACE INTO metadata(key,value) VALUES(?,?)", (
            "v0_3_3_stability_analysis",
            "Leave-one-year-out sensitivity for BNC whole-corpus lemma comparisons; see "
            "reference_comparison_yearly and reference_comparison_stability."
        ))
        conn.execute("INSERT OR REPLACE INTO metadata(key,value) VALUES(?,?)", (
            "v0_3_3_stability_run_id", str(run_id)
        ))
        conn.commit()

        hashes_after = {t: hash_table(conn, t) for t in original_tables}
        unchanged = all(hashes_before[t] == hashes_after[t] for t in original_tables)
        if not unchanged:
            changed = [t for t in original_tables if hashes_before[t] != hashes_after[t]]
            raise RuntimeError(f"Existing source tables changed unexpectedly: {changed}")

        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        fk_errors = conn.execute("PRAGMA foreign_key_check").fetchall()
        if integrity != "ok" or fk_errors:
            raise RuntimeError(f"Database validation failed: integrity={integrity}, FK errors={len(fk_errors)}")

        inserted_yearly = conn.execute(
            "SELECT COUNT(*) FROM reference_comparison_yearly WHERE run_id=?", (run_id,)
        ).fetchone()[0]
        inserted_stability = conn.execute(
            "SELECT COUNT(*) FROM reference_comparison_stability WHERE run_id=?", (run_id,)
        ).fetchone()[0]
        conn.close()

        # Export CSVs after successful database commit.
        yearly_fields = [
            "term", "pos_coarse", "year", "exam_frequency", "exam_denominator_tokens",
            "exam_per_million", "reference_per_million", "rate_ratio", "log2_rate_ratio"
        ]
        stability_fields = [
            "term", "pos_coarse", "exam_frequency", "exam_denominator_tokens",
            "exam_per_million", "reference_per_million", "full_log2_rate_ratio",
            "document_frequency", "year_frequency", "max_document_share", "dispersion_dp",
            "max_year_share", "loo_min_rate_ratio", "loo_max_rate_ratio",
            "loo_min_log2_rate_ratio", "loo_max_log2_rate_ratio",
            "loo_max_abs_log2_shift", "loo_zero_exclusions", "loo_direction_stable"
        ]
        write_csv(output_dir / "reference_comparison_yearly.csv", yearly_rows, yearly_fields)
        write_csv(output_dir / "reference_comparison_stability.csv", stability_rows, stability_fields)

        yearly_labels = {
            "term": "单词基本形式", "pos_coarse": "词性类别", "year": "年份",
            "exam_frequency": "高考文章中的出现次数",
            "exam_denominator_tokens": "高考文章总词数",
            "exam_per_million": "高考语料每百万词出现次数",
            "reference_per_million": "BNC语料每百万词出现次数",
            "rate_ratio": "高考与BNC的频率比",
            "log2_rate_ratio": "频率比的对数值（以2为底）",
        }
        stability_labels = {
            "term": "单词基本形式", "pos_coarse": "词性类别",
            "exam_frequency": "高考文章中的出现次数",
            "exam_denominator_tokens": "高考文章总词数",
            "exam_per_million": "高考语料每百万词出现次数",
            "reference_per_million": "BNC语料每百万词出现次数",
            "full_log2_rate_ratio": "全部年份合并后的对数频率比",
            "document_frequency": "出现该词的文章数",
            "year_frequency": "出现该词的年份数",
            "max_document_share": "单篇文章占该词总出现次数的最大比例",
            "dispersion_dp": "文章间分布差异（DP）",
            "max_year_share": "单一年份占该词总出现次数的最大比例",
            "loo_min_rate_ratio": "每次删去一个年份后的最低频率比",
            "loo_max_rate_ratio": "每次删去一个年份后的最高频率比",
            "loo_min_log2_rate_ratio": "每次删去一个年份后的最低对数频率比",
            "loo_max_log2_rate_ratio": "每次删去一个年份后的最高对数频率比",
            "loo_max_abs_log2_shift": "删去一个年份后对数频率比的最大变化幅度",
            "loo_zero_exclusions": "删去某一年后剩余语料中该词变为零次的情况数",
            "loo_direction_stable": "删去任意一年后频率高低方向是否保持一致",
        }
        write_chinese_csv(
            output_dir / "reference_comparison_yearly_中文.csv",
            yearly_rows, yearly_fields, yearly_labels
        )
        write_chinese_csv(
            output_dir / "reference_comparison_stability_中文.csv",
            stability_rows, stability_fields, stability_labels
        )

        source_hash = sha256_file(source)
        output_hash = sha256_file(output)
        summary = {
            "script_version": SCRIPT_VERSION,
            "source_database": source.name,
            "source_database_sha256": source_hash,
            "output_database": output.name,
            "output_database_sha256": output_hash,
            "schema_version": TARGET_SCHEMA_VERSION,
            "analysis_run_id": run_id,
            "reference_id": REFERENCE_ID,
            "scope": SCOPE,
            "years": years,
            "passages": passage_count,
            "source_occurrence_denominator": total_den,
            "exact_aligned_lemma_occurrences": exact_lemma_total,
            "comparison_keys": len(comparisons),
            "yearly_rows": inserted_yearly,
            "stability_rows": inserted_stability,
            "positive_reference_keys": len(positive),
            "rounded_zero_reference_keys": len(zero_reference),
            "keys_present_in_one_year": one_year,
            "keys_present_in_two_or_fewer_years": two_or_fewer_years,
            "keys_present_in_one_passage": one_document,
            "full_ratio_at_least_2x": len(over_2x),
            "still_at_least_2x_after_any_year_removed": len(robust_2x),
            "robust_share_of_full_2x_keys": len(robust_2x) / len(over_2x) if over_2x else None,
            "frequency_threshold_sensitivity": frequency_thresholds,
            "original_tables_unchanged": unchanged,
            "integrity_check": integrity,
            "foreign_key_errors": len(fk_errors),
            "output_files": [
                "reference_comparison_yearly.csv",
                "reference_comparison_stability.csv",
                "reference_comparison_yearly_中文.csv",
                "reference_comparison_stability_中文.csv",
                "reference_stability_report.json",
                "reference_stability_quality_report.md"
            ]
        }
        (output_dir / "reference_stability_report.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
        )

        pct = lambda n, d: f"{n / d * 100:.1f}%" if d else "n/a"
        direction_stable_count = sum(
            1 for r in positive if r["loo_direction_stable"] == 1
        )
        qmd = f"""# v0.3.3 数据质量与验证记录

## 本阶段检查什么
检查某些词在高考文章中的高频现象，是否主要由个别考试年份造成。
每次排除一个年份，重新计算剩余文章中的词频，并与同一份BNC参考数据比较。共检查{len(years)}次。

## 数据范围
- 数据库：`{output.name}`
- 文章：{passage_count}篇，覆盖{years[0]}—{years[-1]}年。
- 文章总词数：{total_den:,}。
- 用于词元统计的严格对齐记录：{exact_lemma_total:,}条。
- 比较对象：{len(comparisons):,}组“单词基本形式＋词性类别”。
- BNC参考频率显示为`0.0`的词汇组：{len(zero_reference):,}组，不计算频率比。
- 可以计算频率比的词汇组：{len(positive):,}组。

## 主要结果
- {one_year:,} / {len(positive):,}（{pct(one_year,len(positive))}）组只在一个年份的文章中出现。
- {two_or_fewer_years:,} / {len(positive):,}（{pct(two_or_fewer_years,len(positive))}）组只在不超过两个年份的文章中出现。
- {one_document:,} / {len(positive):,}（{pct(one_document,len(positive))}）组只在一篇文章中出现。
- 全部年份合并后，{len(over_2x):,}组的出现频率达到BNC的2倍或以上；其中{len(robust_2x):,}组（{pct(len(robust_2x),len(over_2x))}）在拿掉任意一个年份后仍达到2倍。
- {direction_stable_count:,} / {len(positive):,}（{pct(direction_stable_count,len(positive))}）组在拿掉任意一年后，仍保持原来的高于或低于BNC的方向，且没有变为零次。

### 按高考文章中的出现次数分组
| 至少出现次数 | 可比较的词汇组数 | 全部年份合并后达到2倍 | 拿掉任意一年后仍达到2倍 |
|---:|---:|---:|---:|
"""
        for threshold in (3, 5, 10, 20, 50):
            v = frequency_thresholds[str(threshold)]
            qmd += (
                f"| {threshold} | {v['matched_keys']:,} | "
                f"{v['overrepresented_at_least_2x']:,} | "
                f"{v['still_at_least_2x_after_any_year_removed']:,} |\n"
            )
        qmd += f"""
## 验证结果
- 重新汇总的词汇出现次数与v0.3.2原有比较表逐项一致。
- 各年份文章总词数合计为{total_den:,}，与v0.3.2保存的数字一致。
- 原有数据表逐表SHA-256比较：{'全部未改变' if unchanged else '存在变化'}。
- SQLite完整性检查：`{integrity}`。
- 外键异常：{len(fk_errors)}条。
- 数据库SHA-256：`{output_hash}`。

## 如何理解结果
很多词看起来在高考文章中比BNC常见，但删去某一年后，这种差异就会减弱。对于只集中在一两篇文章里的词，不能仅凭总频率就认为它是稳定的高考重点。

本分析只检查当前语料中的结果是否受年份影响，不判断单词是否值得背诵。BNC参考数据同时包含口语和书面语，因此仍需要寻找更合适的书面语比较数据。
"""
        (output_dir / "reference_stability_quality_report.md").write_text(qmd, encoding="utf-8")

        print(json.dumps(summary, ensure_ascii=False, indent=2))
        print(f"\nCreated database: {output}")
        print(f"Created outputs: {output_dir}")
        return 0

    except Exception:
        if conn:
            try:
                conn.rollback()
                conn.close()
            except Exception:
                pass
        raise


if __name__ == "__main__":
    raise SystemExit(main())
