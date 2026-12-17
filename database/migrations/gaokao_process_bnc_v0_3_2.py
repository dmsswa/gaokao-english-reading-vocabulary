#!/usr/bin/env python3
"""
Build GAOKAO Reading Corpus v0.3.2 by importing UCREL BNC WFWSE lists.

Inputs:
  - List 1.1 fullalpha: whole BNC (spoken + written), lemmatized
  - List 4.1: written imaginative vs informative, lemmatized

This script:
  1. parses the original tab-delimited UCREL files;
  2. writes normalized, auditable CSVs and variant/exception reports;
  3. copies v0.3.1 to a new output database (never overwrites the source);
  4. imports three BNC reference sets;
  5. stores range/dispersion/LL/source-row metadata in supplemental tables;
  6. verifies integrity and unchanged core GAOKAO data.

No raw frequency counts are reconstructed. UCREL frequencies are imported as
published per-million rates. For List 1.1, rates are rounded to integer values;
a published 0.0 is a rounded value, not proof of exact zero occurrence.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import html
import importlib.util
import json
import math
import re
import shutil
import sqlite3
import statistics
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

PARSER_VERSION = "gaokao_bnc_import_v0.3.2"
BNC_LICENSE = "CC BY-SA 2.0 UK: England & Wales"
LIST11_URL = "https://ucrel.lancs.ac.uk/bncfreq/lists/1_1_all_fullalpha.zip"
LIST41_URL = "https://ucrel.lancs.ac.uk/bncfreq/lists/4_1_imagvinform_alpha.txt"

CORPORA = {
    "BNC1994_WHOLE_CORPUS_LEMMA": {
        "tokens": 100_046_235,
        "version": "WFWSE 2001 List 1.1 fullalpha",
        "subcorpus": "whole corpus (spoken + written)",
        "url": LIST11_URL,
        "notes": (
            "Complete fullalpha lemmatized list for the whole BNC (spoken + written). "
            "Published frequencies are rounded integer per-million rates; 0.0 is a rounded "
            "value, not proof of exact zero. Range is sectors out of 100; dispersion is Juilland's D."
        ),
    },
    "BNC1994_WRITTEN_INFORMATIVE": {
        "tokens": 71_230_923,
        "version": "WFWSE 2001 List 4.1",
        "subcorpus": "written informative",
        "url": LIST41_URL,
        "notes": (
            "List 4.1 FrIn column. Published frequency per million; range is 0-71 sectors; "
            "dispersion is Juilland's D. This list contains only the headwords present in List 4.1; "
            "an absent term is not assigned frequency zero."
        ),
    },
    "BNC1994_WRITTEN_IMAGINATIVE": {
        "tokens": 18_439_114,
        "version": "WFWSE 2001 List 4.1",
        "subcorpus": "written imaginative",
        "url": LIST41_URL,
        "notes": (
            "List 4.1 FrIm column. Published frequency per million; range is 0-19 sectors; "
            "dispersion is Juilland's D. This list contains only the headwords present in List 4.1; "
            "an absent term is not assigned frequency zero."
        ),
    },
}

# Conservative mappings from UCREL C6 word classes to the project's coarse
# spaCy Universal POS comparison groups. Unknown tags are retained in audits.
POS_MAP = {
    "NoC": "NOUN",
    "NoP": "PROPN",
    "Verb": "VERB_AUX",
    "VMod": "VERB_AUX",
    "Adj": "ADJ",
    "Adv": "ADV",
    "Pron": "PRON",
    "Det": "DET",
    "DetP": "DET_PRON",
    "Prep": "ADP",
    "Conj": "CONJ",
    "Num": "NUM",
    "Ord": "NUM",
    "Int": "INTJ",
    "Inf": "PART",
    "Gen": "PART",
    "Neg": "PART",
    "Lett": "SYM",
}

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def csv_write(path: Path, rows, fieldnames):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

def clean_word(raw: str):
    text = html.unescape((raw or "").strip())
    star_note = text.endswith("*")
    if star_note:
        text = text[:-1].rstrip()
    text = text.replace("’", "'").replace("‘", "'")
    text = unicodedata.normalize("NFC", text)
    return text, star_note

def parse_number(value: str):
    """Parse numeric prefix. Accept known UCREL footnote suffixes, flag others."""
    value = (value or "").strip()
    if value in {"", "&&"}:
        return None, value
    m = re.match(r"^([+-]?\d+(?:\.\d+)?)(.*)$", value)
    if not m:
        return None, value
    number = float(m.group(1))
    suffix = m.group(2).strip()
    if suffix and suffix not in {"#", "&&"}:
        return None, suffix
    return number, suffix

def is_atomic_lexeme(term: str) -> bool:
    """Single lexical unit suitable for token-level lemma comparison."""
    if not term or any(ch.isspace() for ch in term):
        return False
    if any(ch in term for ch in ("/", "(", ")")):
        return False
    if term == "&":
        return True
    return bool(re.search(r"[A-Za-zÀ-ÖØ-öø-ÿ0-9]", term))

def comparison_pos_groups(source_pos: str):
    """A source tag may generate one direct group and, for Det/Pron, a union group."""
    coarse = POS_MAP.get(source_pos)
    if not coarse:
        return ()
    if source_pos in {"Det", "Pron"}:
        return (coarse, "DET_PRON")
    return (coarse,)

def parse_list11(path: Path):
    headwords, variants, invalid = [], [], []
    current = None
    with path.open("r", encoding="utf-8-sig", errors="replace") as f:
        for line_no, line in enumerate(f, start=1):
            if not line.strip():
                continue
            fields = line.rstrip("\r\n").split("\t")
            if fields and fields[0] == "":
                fields = fields[1:]
            if len(fields) != 6:
                invalid.append({"line_no": line_no, "reason": "field_count", "raw": line.rstrip("\r\n")})
                continue
            word, pos, marker_or_variant, freq_s, range_s, disp_s = fields
            if word == "@" and pos == "@":
                freq, fflag = parse_number(freq_s)
                range_v, rflag = parse_number(range_s)
                disp, dflag = parse_number(disp_s)
                variants.append({
                    "line_no": line_no,
                    "parent_word": current["source_word"] if current else "",
                    "parent_term": current["term"] if current else "",
                    "parent_pos": current["source_pos"] if current else "",
                    "variant_form": html.unescape(marker_or_variant),
                    "frequency_per_million": freq,
                    "range": int(range_v) if range_v is not None and range_v.is_integer() else None,
                    "dispersion_juilland_d": disp,
                    "annotations": ";".join(x for x in (fflag, rflag, dflag) if x),
                })
                continue

            term_display, star_note = clean_word(word)
            freq, fflag = parse_number(freq_s)
            range_v, rflag = parse_number(range_s)
            disp, dflag = parse_number(disp_s)
            rec = {
                "line_no": line_no,
                "source_word": word,
                "term": term_display.lower(),
                "source_pos": pos,
                "source_marker": marker_or_variant,
                "frequency_per_million": freq,
                "range": int(range_v) if range_v is not None and range_v.is_integer() else None,
                "range_max": 100,
                "dispersion_juilland_d": disp,
                "log_likelihood": None,
                "distinctiveness_sign": None,
                "star_note": int(star_note),
                "annotations": ";".join(x for x in (fflag, rflag, dflag) if x),
                "pos_coarse": POS_MAP.get(pos),
                "atomic": is_atomic_lexeme(term_display),
            }
            if marker_or_variant not in {"%", ":"}:
                invalid.append({"line_no": line_no, "reason": "unexpected_headword_marker", "raw": line.rstrip("\r\n")})
            if freq is None or range_v is None or disp is None:
                invalid.append({"line_no": line_no, "reason": "unparseable_numeric_field", "raw": line.rstrip("\r\n")})
            headwords.append(rec)
            current = rec
    return headwords, variants, invalid

def parse_list41(path: Path):
    headwords, variants, invalid = [], [], []
    current = None
    with path.open("r", encoding="utf-8-sig", errors="replace") as f:
        for line_no, line in enumerate(f, start=1):
            if not line.strip():
                continue
            fields = line.rstrip("\r\n").split("\t")
            if fields and fields[0] == "":
                fields = fields[1:]
            while fields and fields[-1] == "":
                fields.pop()
            if not fields or fields[0] == "Word":
                continue
            # A few variant rows contain an extra empty field before FrIm.
            if len(fields) == 12 and fields[0] == "@" and fields[1] == "@" and fields[3] == "":
                fields.pop(3)
            if len(fields) != 11:
                invalid.append({"line_no": line_no, "reason": "field_count", "raw": line.rstrip("\r\n")})
                continue

            word, pos, marker_or_variant, frim_s, raim_s, diim_s, sign, ll_s, frin_s, rain_s, diin_s = fields
            numeric = {}
            flags = []
            for key, value in (
                ("frim", frim_s), ("raim", raim_s), ("diim", diim_s),
                ("ll", ll_s), ("frin", frin_s), ("rain", rain_s), ("diin", diin_s)
            ):
                numeric[key], suffix = parse_number(value)
                if suffix:
                    flags.append(f"{key}:{suffix}")

            if word == "@" and pos == "@":
                variants.append({
                    "line_no": line_no,
                    "parent_word": current["source_word"] if current else "",
                    "parent_term": current["term"] if current else "",
                    "parent_pos": current["source_pos"] if current else "",
                    "variant_form": html.unescape(marker_or_variant),
                    "frequency_imaginative_per_million": numeric["frim"],
                    "range_imaginative": int(numeric["raim"]) if numeric["raim"] is not None and numeric["raim"].is_integer() else None,
                    "dispersion_imaginative": numeric["diim"],
                    "distinctiveness_sign": sign,
                    "log_likelihood": numeric["ll"],
                    "frequency_informative_per_million": numeric["frin"],
                    "range_informative": int(numeric["rain"]) if numeric["rain"] is not None and numeric["rain"].is_integer() else None,
                    "dispersion_informative": numeric["diin"],
                    "annotations": ";".join(flags),
                })
                continue

            term_display, star_note = clean_word(word)
            rec = {
                "line_no": line_no,
                "source_word": word,
                "term": term_display.lower(),
                "source_pos": pos,
                "source_marker": marker_or_variant,
                "frequency_imaginative_per_million": numeric["frim"],
                "range_imaginative": int(numeric["raim"]) if numeric["raim"] is not None and numeric["raim"].is_integer() else None,
                "dispersion_imaginative": numeric["diim"],
                "distinctiveness_sign": sign,
                "log_likelihood": numeric["ll"],
                "frequency_informative_per_million": numeric["frin"],
                "range_informative": int(numeric["rain"]) if numeric["rain"] is not None and numeric["rain"].is_integer() else None,
                "dispersion_informative": numeric["diin"],
                "star_note": int(star_note),
                "annotations": ";".join(flags),
                "pos_coarse": POS_MAP.get(pos),
                "atomic": is_atomic_lexeme(term_display),
            }
            if marker_or_variant not in {"%", ":"}:
                invalid.append({"line_no": line_no, "reason": "unexpected_headword_marker", "raw": line.rstrip("\r\n")})
            if any(numeric[k] is None for k in ("frim", "raim", "diim", "ll", "frin", "rain", "diin")):
                invalid.append({"line_no": line_no, "reason": "unparseable_headword_numeric_field", "raw": line.rstrip("\r\n")})
            headwords.append(rec)
            current = rec
    return headwords, variants, invalid

def expand_for_import(headwords, source_kind: str, corpus_kind: str):
    import_rows, stat_rows, non_imported = [], [], []
    for h in headwords:
        reason = None
        if not h["pos_coarse"]:
            reason = "unmapped_pos"
        elif not h["atomic"]:
            reason = "complex_or_non_atomic_term"
        if reason:
            non_imported.append({
                "line_no": h["line_no"],
                "source_word": h["source_word"],
                "normalized_term": h["term"],
                "source_pos": h["source_pos"],
                "pos_coarse": h["pos_coarse"] or "",
                "source_marker": h["source_marker"],
                "reason": reason,
                "frequency_per_million": h.get("frequency_per_million"),
                "frequency_imaginative_per_million": h.get("frequency_imaginative_per_million"),
                "frequency_informative_per_million": h.get("frequency_informative_per_million"),
                "annotations": h.get("annotations", ""),
            })
            continue

        if source_kind == "list11":
            frequency = h["frequency_per_million"]
            range_value = h["range"]
            range_max = 100
            dispersion = h["dispersion_juilland_d"]
            ll = None
            sign = None
        elif corpus_kind == "informative":
            frequency = h["frequency_informative_per_million"]
            range_value = h["range_informative"]
            range_max = 71
            dispersion = h["dispersion_informative"]
            ll = h["log_likelihood"]
            sign = h["distinctiveness_sign"]
        else:
            frequency = h["frequency_imaginative_per_million"]
            range_value = h["range_imaginative"]
            range_max = 19
            dispersion = h["dispersion_imaginative"]
            ll = h["log_likelihood"]
            sign = h["distinctiveness_sign"]

        for coarse in comparison_pos_groups(h["source_pos"]):
            row = {
                "term": h["term"],
                "pos_coarse": coarse,
                "raw_pos_tag": h["source_pos"],
                "frequency_per_million": frequency,
                "source_word": h["source_word"],
                "source_marker": h["source_marker"],
                "source_line": h["line_no"],
                "range": range_value,
                "range_max": range_max,
                "dispersion_juilland_d": dispersion,
                "log_likelihood": ll,
                "distinctiveness_sign": sign,
                "data_quality_flags": h.get("annotations", ""),
                "star_note": h.get("star_note", 0),
            }
            import_rows.append(row)
            stat_rows.append({
                "term": h["term"],
                "pos_coarse": coarse,
                "source_pos": h["source_pos"],
                "source_line": h["line_no"],
                "source_word": h["source_word"],
                "source_marker": h["source_marker"],
                "range_count": range_value,
                "range_max": range_max,
                "dispersion_juilland_d": dispersion,
                "log_likelihood": ll,
                "distinctiveness_sign": sign,
                "source_frequency_per_million": frequency,
                "data_quality_flags": h.get("annotations", ""),
            })
    return import_rows, stat_rows, non_imported

def load_upgrade_module(script_dir: Path):
    path = script_dir / "gaokao_upgrade_v0_3_1.py"
    if not path.exists():
        raise FileNotFoundError(f"Required dependency not found: {path}")
    spec = importlib.util.spec_from_file_location("gaokao_upgrade_v0_3_1", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module

def hash_table(conn, table: str) -> str:
    h = hashlib.sha256()
    cur = conn.execute(f'SELECT * FROM "{table}" ORDER BY rowid')
    for row in cur:
        h.update(json.dumps(tuple(row), ensure_ascii=False, default=str, separators=(",", ":")).encode("utf-8"))
        h.update(b"\n")
    return h.hexdigest()

def create_extra_tables(conn):
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS reference_lexeme_statistics (
        reference_id TEXT NOT NULL,
        term TEXT NOT NULL,
        term_unit TEXT NOT NULL CHECK(term_unit IN ('form','lemma')),
        pos_coarse TEXT NOT NULL,
        source_pos TEXT NOT NULL,
        source_line INTEGER NOT NULL,
        source_word TEXT NOT NULL,
        source_marker TEXT,
        range_count INTEGER,
        range_max INTEGER,
        dispersion_juilland_d REAL,
        log_likelihood REAL,
        distinctiveness_sign TEXT,
        source_frequency_per_million REAL,
        data_quality_flags TEXT,
        PRIMARY KEY(reference_id, term, term_unit, pos_coarse, source_pos, source_line),
        FOREIGN KEY(reference_id, term, term_unit, pos_coarse)
          REFERENCES reference_lexemes(reference_id, term, term_unit, pos_coarse)
          ON DELETE CASCADE
    );
    CREATE INDEX IF NOT EXISTS idx_reference_lexeme_statistics_term
      ON reference_lexeme_statistics(term, pos_coarse);
    CREATE TABLE IF NOT EXISTS reference_import_audit (
        reference_id TEXT PRIMARY KEY REFERENCES reference_corpora(reference_id) ON DELETE CASCADE,
        source_file_name TEXT NOT NULL,
        source_url TEXT NOT NULL,
        source_sha256 TEXT NOT NULL,
        normalized_csv_name TEXT NOT NULL,
        normalized_csv_sha256 TEXT NOT NULL,
        parser_version TEXT NOT NULL,
        source_headword_rows INTEGER NOT NULL,
        source_variant_rows INTEGER NOT NULL,
        imported_source_headword_rows INTEGER NOT NULL,
        imported_csv_rows INTEGER NOT NULL,
        imported_lexeme_keys INTEGER NOT NULL,
        comparison_rows_created INTEGER NOT NULL,
        non_imported_headword_rows INTEGER NOT NULL,
        zero_rounded_frequency_rows INTEGER NOT NULL,
        imported_at TEXT NOT NULL,
        notes TEXT
    );
    """)

def write_import_csv(path: Path, rows):
    fields = [
        "term", "pos_coarse", "raw_pos_tag", "frequency_per_million",
        "source_word", "source_marker", "source_line", "range", "range_max",
        "dispersion_juilland_d", "log_likelihood", "distinctiveness_sign",
        "data_quality_flags", "star_note"
    ]
    csv_write(path, rows, fields)

def write_nonimported_csv(path: Path, rows):
    fields = [
        "line_no", "source_word", "normalized_term", "source_pos", "pos_coarse",
        "source_marker", "reason", "frequency_per_million",
        "frequency_imaginative_per_million", "frequency_informative_per_million",
        "annotations"
    ]
    csv_write(path, rows, fields)

def write_list11_variant_csv(path: Path, rows):
    fields = [
        "line_no", "parent_word", "parent_term", "parent_pos", "variant_form",
        "frequency_per_million", "range", "dispersion_juilland_d", "annotations"
    ]
    csv_write(path, rows, fields)

def write_list41_variant_csv(path: Path, rows):
    fields = [
        "line_no", "parent_word", "parent_term", "parent_pos", "variant_form",
        "frequency_imaginative_per_million", "range_imaginative", "dispersion_imaginative",
        "distinctiveness_sign", "log_likelihood", "frequency_informative_per_million",
        "range_informative", "dispersion_informative", "annotations"
    ]
    csv_write(path, rows, fields)

def main():
    ap = argparse.ArgumentParser(description="Import UCREL BNC List 1.1 and List 4.1 into a new GAOKAO v0.3.2 database.")
    ap.add_argument("--database", required=True, help="Source gaokao_reading_v0_3_1.sqlite; never modified.")
    ap.add_argument("--output", required=True, help="New gaokao_reading_v0_3_2.sqlite.")
    ap.add_argument("--list11", required=True, help="Extracted 1_1_all_fullalpha.txt.")
    ap.add_argument("--list41", required=True, help="4_1_imagvinform_alpha.txt.")
    ap.add_argument("--output-dir", default="bnc_v0_3_2_outputs", help="Directory for normalized CSVs and audit files.")
    ap.add_argument("--overwrite", action="store_true", help="Replace only the output DB if it already exists.")
    args = ap.parse_args()

    source_db = Path(args.database).resolve()
    output_db = Path(args.output).resolve()
    list11_path = Path(args.list11).resolve()
    list41_path = Path(args.list41).resolve()
    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    for p in (source_db, list11_path, list41_path):
        if not p.exists():
            raise FileNotFoundError(p)
    if output_db.exists():
        if not args.overwrite:
            raise FileExistsError(f"{output_db} exists. Use --overwrite to recreate this output from the source DB.")
        output_db.unlink()

    # Parse source files.
    h11, v11, invalid11 = parse_list11(list11_path)
    h41, v41, invalid41 = parse_list41(list41_path)

    # Expand to importable single-token lemma rows, with synthetic DET_PRON
    # rows so the database's exam-side DET+PRON aggregation is compared to the
    # full BNC Det+Pron+DetP total rather than DetP alone.
    csv11_rows, stats11_rows, non11 = expand_for_import(h11, "list11", "all")
    csv41i_rows, stats41i_rows, non41i = expand_for_import(h41, "list41", "informative")
    csv41m_rows, stats41m_rows, non41m = expand_for_import(h41, "list41", "imaginative")

    csv11 = output_dir / "bnc_whole_corpus_lemma.csv"
    csv41i = output_dir / "bnc_written_informative_lemma.csv"
    csv41m = output_dir / "bnc_written_imaginative_lemma.csv"
    write_import_csv(csv11, csv11_rows)
    write_import_csv(csv41i, csv41i_rows)
    write_import_csv(csv41m, csv41m_rows)

    # Audits: variants, complex/unmapped headwords, parser exceptions.
    write_list11_variant_csv(output_dir / "bnc_list_1_1_variant_forms.csv", v11)
    write_list41_variant_csv(output_dir / "bnc_list_4_1_variant_forms.csv", v41)
    write_nonimported_csv(output_dir / "bnc_list_1_1_nonimported_headwords.csv", non11)
    write_nonimported_csv(output_dir / "bnc_list_4_1_nonimported_headwords.csv", non41i)
    csv_write(output_dir / "bnc_list_1_1_parser_exceptions.csv", invalid11, ["line_no","reason","raw"])
    csv_write(output_dir / "bnc_list_4_1_parser_exceptions.csv", invalid41, ["line_no","reason","raw"])

    # Build a new DB from v0.3.1, leaving the source untouched.
    shutil.copy2(source_db, output_db)
    source_conn = sqlite3.connect(source_db)
    source_conn.row_factory = sqlite3.Row
    output_conn = sqlite3.connect(output_db)
    output_conn.row_factory = sqlite3.Row
    output_conn.execute("PRAGMA foreign_keys=ON")

    core_tables = [
        "source_records", "papers", "passages", "quality_flags", "sentences",
        "occurrences", "questions", "word_forms", "token_annotations", "form_stems",
        "analysis_runs", "occurrence_analyses", "segment_analyses", "sentence_features",
        "question_annotations", "lexical_metrics", "metadata_v0_2"
    ]
    core_hash_before = {t: hash_table(source_conn, t) for t in core_tables}
    module = load_upgrade_module(Path(__file__).resolve().parent)

    try:
        schema_version = output_conn.execute("SELECT value FROM metadata WHERE key='schema_version'").fetchone()
        if not schema_version or schema_version[0] != "0.3.1":
            raise RuntimeError(f"Expected source DB schema 0.3.1, found {schema_version[0] if schema_version else None}")
        run = output_conn.execute(
            "SELECT run_id FROM analysis_runs WHERE status='completed' ORDER BY run_id DESC LIMIT 1"
        ).fetchone()
        if not run:
            raise RuntimeError("No completed spaCy analysis run in source database.")

        create_extra_tables(output_conn)

        specs = [
            ("BNC1994_WHOLE_CORPUS_LEMMA", csv11, stats11_rows, h11, v11, non11,
             list11_path, LIST11_URL, "all", 100),
            ("BNC1994_WRITTEN_INFORMATIVE", csv41i, stats41i_rows, h41, v41, non41i,
             list41_path, LIST41_URL, "informative", 71),
            ("BNC1994_WRITTEN_IMAGINATIVE", csv41m, stats41m_rows, h41, v41, non41m,
             list41_path, LIST41_URL, "imaginative", 19),
        ]

        import_summaries = []
        for reference_id, csv_path, stats_rows, headwords, variants, non_imported, source_path, source_url, corpus_kind, range_max in specs:
            corpus = CORPORA[reference_id]
            imported_keys, comparisons = module.import_reference_csv(
                output_conn, run["run_id"], csv_path, reference_id, "lemma",
                corpus["tokens"], "British National Corpus 1994",
                corpus["version"], corpus["subcorpus"], BNC_LICENSE, source_url,
                "per_million"
            )

            # Preserve source file hash rather than only the normalized CSV hash.
            source_hash = sha256_file(source_path)
            normalized_hash = sha256_file(csv_path)
            output_conn.execute(
                "UPDATE reference_corpora SET file_sha256=?, notes=? WHERE reference_id=?",
                (source_hash, corpus["notes"] + f" Normalized CSV SHA-256: {normalized_hash}.", reference_id)
            )

            stat_values = []
            for s in stats_rows:
                stat_values.append((
                    reference_id, s["term"], "lemma", s["pos_coarse"], s["source_pos"],
                    s["source_line"], s["source_word"], s["source_marker"],
                    s["range_count"], s["range_max"], s["dispersion_juilland_d"],
                    s["log_likelihood"], s["distinctiveness_sign"],
                    s["source_frequency_per_million"], s["data_quality_flags"] or None
                ))
            output_conn.executemany(
                """INSERT OR REPLACE INTO reference_lexeme_statistics
                (reference_id,term,term_unit,pos_coarse,source_pos,source_line,source_word,
                 source_marker,range_count,range_max,dispersion_juilland_d,log_likelihood,
                 distinctiveness_sign,source_frequency_per_million,data_quality_flags)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                stat_values
            )

            zero_rows = sum(
                1 for h in headwords
                if h["atomic"] and h["pos_coarse"] and
                ((h.get("frequency_per_million") if corpus_kind=="all" else
                  h.get("frequency_informative_per_million") if corpus_kind=="informative" else
                  h.get("frequency_imaginative_per_million")) == 0)
            )
            source_headwords = len(headwords)
            source_variants = len(variants)
            imported_source_headwords = sum(1 for h in headwords if h["atomic"] and h["pos_coarse"])
            non_imported_count = len(non_imported)
            output_conn.execute(
                """INSERT OR REPLACE INTO reference_import_audit
                (reference_id,source_file_name,source_url,source_sha256,
                 normalized_csv_name,normalized_csv_sha256,parser_version,
                 source_headword_rows,source_variant_rows,imported_source_headword_rows,
                 imported_csv_rows,imported_lexeme_keys,comparison_rows_created,
                 non_imported_headword_rows,zero_rounded_frequency_rows,imported_at,notes)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    reference_id, source_path.name, source_url, source_hash,
                    csv_path.name, normalized_hash, PARSER_VERSION,
                    source_headwords, source_variants, imported_source_headwords,
                    sum(1 for _ in csv_path.open("r", encoding="utf-8-sig")) - 1,
                    imported_keys, comparisons, non_imported_count, zero_rows,
                    datetime.now(timezone.utc).isoformat(),
                    f"range_max={range_max}; import CSV rows include synthetic DET_PRON union rows where applicable."
                )
            )

            import_summaries.append({
                "reference_id": reference_id,
                "source_file": source_path.name,
                "source_sha256": source_hash,
                "normalized_csv": csv_path.name,
                "normalized_csv_sha256": normalized_hash,
                "source_headword_rows": source_headwords,
                "source_variant_rows": source_variants,
                "atomic_mapped_headwords": imported_source_headwords,
                "non_imported_headwords": non_imported_count,
                "normalized_csv_rows": sum(1 for _ in csv_path.open("r", encoding="utf-8-sig")) - 1,
                "reference_lexeme_keys_imported": imported_keys,
                "reference_comparison_rows_created": comparisons,
                "zero_rounded_frequency_headwords": zero_rows,
                "reference_lexemes_in_db": output_conn.execute(
                    "SELECT COUNT(*) FROM reference_lexemes WHERE reference_id=?", (reference_id,)
                ).fetchone()[0],
                "reference_statistics_rows_in_db": output_conn.execute(
                    "SELECT COUNT(*) FROM reference_lexeme_statistics WHERE reference_id=?", (reference_id,)
                ).fetchone()[0],
            })

        # Recompute exam rates using ALL source word occurrences as the denominator.
        # The v0.3.1 importer used the lemma-aligned subset denominator, which is
        # smaller than the BNC word-token denominator and would inflate exam rates.
        comparison_columns = {
            row[1] for row in output_conn.execute("PRAGMA table_info(reference_comparisons)")
        }
        if "exam_denominator_tokens" not in comparison_columns:
            output_conn.execute(
                "ALTER TABLE reference_comparisons ADD COLUMN exam_denominator_tokens INTEGER"
            )
        exam_denominators = {
            "all": output_conn.execute("SELECT COUNT(*) FROM occurrences").fetchone()[0],
            "unverified": output_conn.execute(
                """SELECT COUNT(*) FROM occurrences o
                   JOIN passages p USING(passage_id)
                   WHERE p.quality_status='unverified'"""
            ).fetchone()[0],
        }
        comparison_rows = output_conn.execute(
            """SELECT run_id,scope,reference_id,unit,term,pos_coarse,
                      exam_frequency,reference_per_million
               FROM reference_comparisons WHERE run_id=?""",
            (run["run_id"],)
        ).fetchall()
        for cr in comparison_rows:
            denominator = exam_denominators[cr["scope"]]
            exam_rate = cr["exam_frequency"] / denominator * 1e6
            ref_rate = cr["reference_per_million"]
            ratio = math.log2(exam_rate / ref_rate) if exam_rate > 0 and ref_rate > 0 else None
            output_conn.execute(
                """UPDATE reference_comparisons
                   SET exam_denominator_tokens=?, exam_per_million=?, log2_rate_ratio=?
                   WHERE run_id=? AND scope=? AND reference_id=? AND unit=? AND term=? AND pos_coarse=?""",
                (denominator, exam_rate, ratio, cr["run_id"], cr["scope"], cr["reference_id"],
                 cr["unit"], cr["term"], cr["pos_coarse"])
            )

        # Version and provenance metadata.
        module.metadata_set(output_conn, "source_schema_version", "0.3.1")
        module.metadata_set(output_conn, "schema_version", "0.3.2")
        module.metadata_set(output_conn, "v0_3_2_bnc_import", "Imported UCREL WFWSE List 1.1 fullalpha and List 4.1 informative/imaginative lemma frequencies.")
        module.metadata_set(output_conn, "v0_3_2_pos_mapping", json.dumps(POS_MAP, ensure_ascii=False, sort_keys=True))
        module.metadata_set(output_conn, "v0_3_2_det_pron_policy", "DET_PRON reference rows aggregate UCREL Det + Pron + DetP; exam side aggregates spaCy DET + PRON. Direct DET and PRON comparisons are also retained.")
        module.metadata_set(output_conn, "v0_3_2_frequency_policy", "All UCREL rates imported as published per-million values. No raw counts reconstructed. List 1.1 whole-corpus rates are rounded integers; 0.0 is below display resolution, not necessarily exact zero.")
        module.metadata_set(output_conn, "v0_3_2_comparison_denominator", "Exam per-million rates use all source word occurrences in each scope (all=33,495; unverified=32,618), not only exact spaCy-aligned lemma tokens. The denominator is stored in reference_comparisons.exam_denominator_tokens.")
        module.metadata_set(output_conn, "v0_3_2_source_sha256_list11", sha256_file(list11_path))
        module.metadata_set(output_conn, "v0_3_2_source_sha256_list41", sha256_file(list41_path))

        output_conn.commit()

        # Integrity and preservation checks.
        integrity = output_conn.execute("PRAGMA integrity_check").fetchone()[0]
        fk_issues = output_conn.execute("PRAGMA foreign_key_check").fetchall()
        core_hash_after = {t: hash_table(output_conn, t) for t in core_tables}
        core_preserved = {t: core_hash_before[t] == core_hash_after[t] for t in core_tables}

        comparisons_summary = []
        for ref_id in CORPORA:
            for scope in ("all", "unverified"):
                rows = output_conn.execute(
                    """SELECT term,pos_coarse,reference_per_million,log2_rate_ratio,exam_denominator_tokens
                       FROM reference_comparisons
                       WHERE reference_id=? AND run_id=? AND scope=? AND unit='lemma'""",
                    (ref_id, run["run_id"], scope)
                ).fetchall()
                ratios = [r["log2_rate_ratio"] for r in rows if r["log2_rate_ratio"] is not None]
                refs = [r["reference_per_million"] for r in rows]
                comparisons_summary.append({
                    "reference_id": ref_id,
                    "scope": scope,
                    "matched_term_pos_keys": len(rows),
                    "matched_unique_terms": len({r["term"] for r in rows}),
                    "exam_denominator_tokens": rows[0]["exam_denominator_tokens"] if rows else None,
                    "positive_reference_rate_keys": sum(v > 0 for v in refs),
                    "zero_rounded_reference_rate_keys": sum(v == 0 for v in refs),
                    "non_null_log2_ratio_keys": len(ratios),
                    "median_log2_rate_ratio": statistics.median(ratios) if ratios else None,
                    "mean_log2_rate_ratio": sum(ratios)/len(ratios) if ratios else None,
                })

        result = {
            "release": "GAOKAO Reading Corpus v0.3.2",
            "parser_version": PARSER_VERSION,
            "source_database": str(source_db),
            "output_database": str(output_db),
            "source_database_sha256": sha256_file(source_db),
            "output_database_sha256": sha256_file(output_db),
            "source_files": {
                "list11": {"name": list11_path.name, "bytes": list11_path.stat().st_size, "sha256": sha256_file(list11_path)},
                "list41": {"name": list41_path.name, "bytes": list41_path.stat().st_size, "sha256": sha256_file(list41_path)},
            },
            "source_parse": {
                "list11": {
                    "headword_rows": len(h11), "variant_rows": len(v11),
                    "invalid_rows": len(invalid11),
                    "atomic_mapped_headwords": sum(1 for h in h11 if h["atomic"] and h["pos_coarse"]),
                    "complex_or_unmapped_headwords": len(non11),
                    "zero_rounded_frequency_headwords": sum(1 for h in h11 if h["atomic"] and h["pos_coarse"] and h["frequency_per_million"] == 0),
                    "source_pos_counts": dict(Counter(h["source_pos"] for h in h11)),
                },
                "list41": {
                    "headword_rows": len(h41), "variant_rows": len(v41),
                    "invalid_rows": len(invalid41),
                    "atomic_mapped_headwords": sum(1 for h in h41 if h["atomic"] and h["pos_coarse"]),
                    "complex_or_unmapped_headwords": len(non41i),
                    "headword_rows_with_source_annotations": sum(1 for h in h41 if h["annotations"]),
                    "variant_rows_with_source_annotations": sum(1 for v in v41 if v["annotations"]),
                    "variant_rows_with_missing_numeric_fields": sum(1 for v in v41 if any(v[k] is None for k in (
                        "frequency_imaginative_per_million","range_imaginative","dispersion_imaginative",
                        "log_likelihood","frequency_informative_per_million","range_informative","dispersion_informative"))),
                    "source_pos_counts": dict(Counter(h["source_pos"] for h in h41)),
                },
            },
            "imports": import_summaries,
            "comparison_summary": comparisons_summary,
            "database_checks": {
                "integrity_check": integrity,
                "foreign_key_issues": len(fk_issues),
                "core_tables_preserved": core_preserved,
                "all_core_tables_preserved": all(core_preserved.values()),
            },
            "limitations": [
                "List 1.1 represents the whole BNC (spoken + written), not written English alone.",
                "List 1.1 frequencies are rounded to integer per-million values; 0.0 is not an exact raw count.",
                "List 4.1 contains a limited headword set; absent words are not assigned zero.",
                "UCREL C6 POS and spaCy Universal POS are not identical; only explicit coarse mappings are compared.",
                "DET_PRON union comparisons aggregate UCREL Det + Pron + DetP against spaCy DET + PRON.",
                "Frequency ratios are descriptive corpus contrasts, not direct measures of vocabulary learning value.",
            ],
        }

        report_path = output_dir / "gaokao_v0_3_2_BNC_import_report.json"
        report_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

        if integrity != "ok" or fk_issues or not all(core_preserved.values()):
            raise RuntimeError(
                f"Validation failed: integrity={integrity}, fk_issues={len(fk_issues)}, "
                f"core_preserved={all(core_preserved.values())}"
            )

        print(json.dumps(result, ensure_ascii=False, indent=2))
    finally:
        source_conn.close()
        output_conn.close()
        # SQLite may finalize journal state on close; record the final on-disk hash.
        final_report_path = output_dir / "gaokao_v0_3_2_BNC_import_report.json"
        if final_report_path.exists() and output_db.exists():
            final_report = json.loads(final_report_path.read_text(encoding="utf-8"))
            final_report["output_database_sha256"] = sha256_file(output_db)
            final_report_path.write_text(
                json.dumps(final_report, ensure_ascii=False, indent=2), encoding="utf-8"
            )

if __name__ == "__main__":
    main()
