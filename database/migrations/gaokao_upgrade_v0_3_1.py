#!/usr/bin/env python3
"""Upgrade GAOKAO reading corpus SQLite v0.2 -> v0.3.

Default behavior creates a non-destructive v0.3 database with analysis schemas.
Use --run-analysis after installing the compatible spaCy English model.
Original v0.2 tables and records are copied unchanged.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import math
import re
import shutil
import sqlite3
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

EXPECTED_SOURCE_VERSION = "0.2"
TARGET_SCHEMA_VERSION = "0.3.1"
MODEL_NAME = "en_core_web_sm"

SCHEMA_SQL = r"""
CREATE TABLE IF NOT EXISTS metadata_v0_2 (key TEXT PRIMARY KEY, value TEXT NOT NULL);

CREATE TABLE IF NOT EXISTS analysis_runs (
    run_id INTEGER PRIMARY KEY AUTOINCREMENT,
    analysis_name TEXT NOT NULL,
    source_schema_version TEXT NOT NULL,
    spacy_version TEXT,
    model_name TEXT,
    model_version TEXT,
    created_at TEXT NOT NULL,
    completed_at TEXT,
    status TEXT NOT NULL,
    scope_definition TEXT NOT NULL,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS segment_analyses (
    run_id INTEGER NOT NULL REFERENCES analysis_runs(run_id),
    sentence_id INTEGER NOT NULL REFERENCES sentences(sentence_id),
    parser_token_count INTEGER NOT NULL,
    parser_sentence_count INTEGER NOT NULL,
    ends_with_terminal_punctuation INTEGER NOT NULL CHECK(ends_with_terminal_punctuation IN (0,1)),
    segment_type TEXT NOT NULL DEFAULT 'unclassified',
    PRIMARY KEY(run_id, sentence_id)
);

CREATE TABLE IF NOT EXISTS occurrence_analyses (
    run_id INTEGER NOT NULL REFERENCES analysis_runs(run_id),
    occurrence_id INTEGER NOT NULL REFERENCES occurrences(occurrence_id),
    lemma TEXT,
    pos_coarse TEXT,
    pos_fine TEXT,
    dep_label TEXT,
    head_surface TEXT,
    head_char_start INTEGER,
    head_occurrence_id INTEGER REFERENCES occurrences(occurrence_id),
    token_text TEXT,
    morph TEXT,
    alignment_status TEXT NOT NULL CHECK(alignment_status IN ('exact_single_token','partial_token','multi_token_span','unaligned','offset_mismatch')),
    PRIMARY KEY(run_id, occurrence_id)
);
CREATE INDEX IF NOT EXISTS idx_occurrence_analyses_lemma ON occurrence_analyses(run_id, lemma, pos_coarse);
CREATE INDEX IF NOT EXISTS idx_occurrence_analyses_alignment ON occurrence_analyses(run_id, alignment_status);

CREATE TABLE IF NOT EXISTS lexical_metrics (
    run_id INTEGER NOT NULL REFERENCES analysis_runs(run_id),
    scope TEXT NOT NULL CHECK(scope IN ('all','unverified')),
    unit TEXT NOT NULL CHECK(unit IN ('form','lemma')),
    term TEXT NOT NULL,
    pos_coarse TEXT NOT NULL,
    frequency INTEGER NOT NULL,
    document_frequency INTEGER NOT NULL,
    year_frequency INTEGER NOT NULL,
    tokens_per_million REAL NOT NULL,
    idf REAL NOT NULL,
    dispersion_dp REAL NOT NULL,
    max_document_share REAL NOT NULL,
    denominator_tokens INTEGER NOT NULL,
    PRIMARY KEY(run_id, scope, unit, term, pos_coarse)
);

CREATE TABLE IF NOT EXISTS reference_corpora (
    reference_id TEXT PRIMARY KEY,
    corpus_name TEXT NOT NULL,
    corpus_version TEXT,
    subcorpus TEXT,
    corpus_tokens INTEGER,
    term_unit TEXT,
    frequency_basis TEXT CHECK(frequency_basis IN ('raw_count','per_million') OR frequency_basis IS NULL),
    license TEXT,
    source_url TEXT,
    source_status TEXT NOT NULL,
    file_sha256 TEXT,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS reference_lexemes (
    reference_id TEXT NOT NULL REFERENCES reference_corpora(reference_id),
    term TEXT NOT NULL,
    term_unit TEXT NOT NULL CHECK(term_unit IN ('form','lemma')),
    pos_coarse TEXT NOT NULL,
    raw_pos_tag TEXT,
    raw_frequency INTEGER,
    frequency_per_million REAL NOT NULL,
    frequency_basis TEXT NOT NULL CHECK(frequency_basis IN ('raw_count','per_million')),
    rank INTEGER,
    PRIMARY KEY(reference_id, term, term_unit, pos_coarse)
);

CREATE TABLE IF NOT EXISTS reference_comparisons (
    run_id INTEGER NOT NULL REFERENCES analysis_runs(run_id),
    scope TEXT NOT NULL,
    reference_id TEXT NOT NULL REFERENCES reference_corpora(reference_id),
    unit TEXT NOT NULL,
    term TEXT NOT NULL,
    pos_coarse TEXT NOT NULL,
    exam_frequency INTEGER NOT NULL,
    exam_per_million REAL NOT NULL,
    reference_frequency INTEGER,
    reference_per_million REAL NOT NULL,
    log2_rate_ratio REAL,
    PRIMARY KEY(run_id, scope, reference_id, unit, term, pos_coarse)
);

CREATE TABLE IF NOT EXISTS question_annotations (
    annotation_id INTEGER PRIMARY KEY AUTOINCREMENT,
    question_id INTEGER NOT NULL REFERENCES questions(question_id),
    label_type TEXT NOT NULL,
    label TEXT,
    evidence_char_start INTEGER,
    evidence_char_end INTEGER,
    evidence_text TEXT,
    annotator TEXT,
    annotation_status TEXT NOT NULL DEFAULT 'unreviewed',
    confidence REAL,
    notes TEXT,
    CHECK(evidence_char_start IS NULL OR evidence_char_start >= 0),
    CHECK(evidence_char_end IS NULL OR evidence_char_end >= evidence_char_start)
);
CREATE INDEX IF NOT EXISTS idx_question_annotations_question ON question_annotations(question_id);

CREATE VIEW IF NOT EXISTS occurrence_analyses_latest AS
SELECT oa.* FROM occurrence_analyses oa
JOIN (SELECT MAX(run_id) AS run_id FROM analysis_runs WHERE status='completed') r
USING(run_id);
"""


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def metadata_get(conn, key, default=None):
    row = conn.execute('SELECT value FROM metadata WHERE key=?', (key,)).fetchone()
    return row[0] if row else default


def metadata_set(conn, key, value):
    conn.execute('INSERT OR REPLACE INTO metadata(key,value) VALUES(?,?)', (key, str(value)))


def create_reference_candidates(conn):
    # UCREL WFWSE List 4.1 is lemmatized and reports frequencies per million words.
    rows = [
        ('BNC1994_WRITTEN_ALL', 'British National Corpus 1994',
         'WFWSE 2001 List 2.3 (written frequency; not lemmatized)',
         'written all', 89670037, 'form', 'per_million',
         'CC BY-SA 2.0 UK: England & Wales',
         'https://ucrel.lancs.ac.uk/bncfreq/lists/2_3_writtenspoken.txt',
         'metadata_only_not_imported',
         'Written subcorpus size reported by UCREL: 89,670,037 words. This list is form-based, not compatible with lemma metrics without a separate form comparison.'),
        ('BNC1994_WRITTEN_INFORMATIVE', 'British National Corpus 1994',
         'WFWSE 2001 List 4.1',
         'written informative', 71230923, 'lemma', 'per_million',
         'CC BY-SA 2.0 UK: England & Wales',
         'https://ucrel.lancs.ac.uk/bncfreq/lists/4_1_imagvinform_alpha.txt',
         'metadata_only_not_imported',
         'Primary candidate: FrIn column in List 4.1; lemmatized headwords with POS; published frequency per million words; corpus size 71,230,923 words.'),
        ('BNC1994_WRITTEN_IMAGINATIVE', 'British National Corpus 1994',
         'WFWSE 2001 List 4.1',
         'written imaginative', 18439114, 'lemma', 'per_million',
         'CC BY-SA 2.0 UK: England & Wales',
         'https://ucrel.lancs.ac.uk/bncfreq/lists/4_1_imagvinform_alpha.txt',
         'metadata_only_not_imported',
         'Genre sensitivity comparison: FrIm column in List 4.1; lemmatized headwords with POS; published frequency per million words; corpus size 18,439,114 words.'),
    ]
    conn.executemany('''INSERT OR IGNORE INTO reference_corpora
        (reference_id,corpus_name,corpus_version,subcorpus,corpus_tokens,term_unit,frequency_basis,license,source_url,source_status,notes)
        VALUES(?,?,?,?,?,?,?,?,?,?,?)''', rows)


def create_schema_only_run(conn, spacy_version=None, note='spaCy trained model not available; schema created only.'):
    now = utc_now()
    cur = conn.execute('''INSERT INTO analysis_runs
        (analysis_name,source_schema_version,spacy_version,model_name,model_version,created_at,status,scope_definition,notes)
        VALUES(?,?,?,?,?,?,?,?,?)''',
        ('spaCy lemma/POS/dependency analysis', EXPECTED_SOURCE_VERSION, spacy_version,
         MODEL_NAME, None, now, 'awaiting_model',
         'all = all 124 passages; unverified = 118 passages with no known high-severity defect', note))
    return cur.lastrowid


def coarse_pos(pos: str) -> str:
    mapping = {
        'ADJ':'ADJ','ADP':'ADP','ADV':'ADV','AUX':'AUX','CCONJ':'CCONJ','DET':'DET',
        'INTJ':'INTJ','NOUN':'NOUN','NUM':'NUM','PART':'PART','PRON':'PRON','PROPN':'PROPN',
        'PUNCT':'PUNCT','SCONJ':'SCONJ','SYM':'SYM','VERB':'VERB','X':'X','SPACE':'SPACE'
    }
    return mapping.get(pos, 'X')


CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")
PAREN_RE = re.compile(r"[\(（][^)\）]*[)）]", re.DOTALL)
FULLWIDTH_TRANSLATION = str.maketrans({
    "，": ",", "。": ".", "；": ";", "：": ":", "？": "?", "！": "!",
    "（": "(", "）": ")", "、": ",", "“": '"', "”": '"',
    "‘": "'", "’": "'"
})
DECORATIVE_MARKS = set("◆⊙◇●○■▲▼★☆※")


def prepare_spacy_text(text: str) -> str:
    """Normalize analysis-only text without changing character offsets or source text."""
    chars = list(text)
    # Mask Chinese glosses in parentheses, preserving every character position.
    for match in PAREN_RE.finditer(text):
        if CJK_RE.search(match.group()):
            for i in range(match.start(), match.end()):
                if chars[i] not in "\r\n":
                    chars[i] = " "
    prepared = "".join(chars).translate(FULLWIDTH_TRANSLATION)
    chars = list(prepared)
    for i, ch in enumerate(chars):
        if ch in DECORATIVE_MARKS:
            chars[i] = " "
    prepared = "".join(chars)
    # A space before a hyphen followed immediately by letters is often an OCR/layout artefact.
    prepared = re.sub(r"(?<=\s)-(?=[A-Za-z])", " ", prepared)
    if len(prepared) != len(text):
        raise ValueError("Analysis-text normalization changed character offsets.")
    return prepared


def analyze_with_spacy(conn, run_id: int):
    try:
        import spacy
        nlp = spacy.load(MODEL_NAME)
    except Exception as e:
        raise RuntimeError(
            f"Cannot load {MODEL_NAME}. Install it with: python -m spacy download {MODEL_NAME}. Original v0.2 remains unchanged. Details: {e}"
        )

    meta = nlp.meta or {}
    model_version = meta.get('version', 'unknown')
    spacy_version = spacy.__version__
    conn.execute('UPDATE analysis_runs SET spacy_version=?,model_version=?,status=? WHERE run_id=?',
                 (spacy_version, model_version, 'running', run_id))

    seg_rows = conn.execute('SELECT sentence_id,passage_id,char_start,char_end,segment_text FROM sentences ORDER BY passage_id,segment_order').fetchall()
    occ_rows = conn.execute('''SELECT occurrence_id,passage_id,sentence_id,word_id,surface,char_start,char_end
                               FROM occurrences ORDER BY passage_id,token_order''').fetchall()
    by_segment = defaultdict(list)
    for r in occ_rows:
        by_segment[r['sentence_id']].append(r)

    segment_inserts = []
    occurrence_inserts = []
    exact_token_counts = Counter()
    alignment_counts = Counter()

    for seg in seg_rows:
        sid, pid, base, end, source_text = seg
        analysis_text = prepare_spacy_text(source_text)
        doc = nlp(analysis_text)
        token_count = len([t for t in doc if not t.is_space])
        sent_count = len(list(doc.sents)) if doc.has_annotation('SENT_START') else 0
        stripped = source_text.rstrip()
        terminal = int(bool(stripped) and stripped[-1] in '.!?')
        segment_inserts.append((run_id, sid, token_count, sent_count, terminal, 'unclassified'))

        exact_token_to_occ = {}
        pending = []
        for o in by_segment.get(sid, []):
            local_start = o['char_start'] - base
            local_end = o['char_end'] - base
            if local_start < 0 or local_end > len(source_text) or source_text[local_start:local_end] != o['surface']:
                pending.append((o, None, 'offset_mismatch'))
                continue
            span = doc.char_span(local_start, local_end, alignment_mode='strict')
            if span is None:
                expanded = doc.char_span(local_start, local_end, alignment_mode='expand')
                if expanded is None:
                    status = 'unaligned'
                elif len(expanded) == 1:
                    status = 'partial_token'
                else:
                    status = 'multi_token_span'
                pending.append((o, expanded, status))
            elif len(span) != 1:
                pending.append((o, span, 'multi_token_span'))
            else:
                tok = span[0]
                exact_token_to_occ[tok.i] = o['occurrence_id']
                pending.append((o, tok, 'exact_single_token'))

        for o, obj, status in pending:
            alignment_counts[status] += 1
            if status == 'exact_single_token':
                tok = obj
                lemma = (tok.lemma_ or tok.text).lower()
                pos = coarse_pos(tok.pos_)
                fine = tok.tag_ or None
                dep = tok.dep_ or None
                head = tok.head
                head_surface = head.text if head is not None else None
                head_char_start = (base + head.idx) if head is not None else None
                head_occurrence_id = exact_token_to_occ.get(head.i) if head is not None else None
                token_text = tok.text
                morph = str(tok.morph) if tok.morph else None
                exact_token_counts[pos] += 1
            else:
                lemma = pos = fine = dep = head_surface = head_char_start = head_occurrence_id = morph = None
                token_text = obj.text if obj is not None else None
            occurrence_inserts.append((run_id, o['occurrence_id'], lemma, pos, fine, dep,
                                       head_surface, head_char_start, head_occurrence_id, token_text, morph, status))

    conn.executemany('''INSERT INTO segment_analyses
        (run_id,sentence_id,parser_token_count,parser_sentence_count,ends_with_terminal_punctuation,segment_type)
        VALUES(?,?,?,?,?,?)''', segment_inserts)
    conn.executemany('''INSERT INTO occurrence_analyses
        (run_id,occurrence_id,lemma,pos_coarse,pos_fine,dep_label,head_surface,head_char_start,head_occurrence_id,token_text,morph,alignment_status)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?)''', occurrence_inserts)

    build_lexical_metrics(conn, run_id)
    summary = {
        'alignment_counts': dict(alignment_counts),
        'exact_pos_counts': dict(exact_token_counts),
        'occurrence_total': len(occurrence_inserts),
        'model_name': MODEL_NAME,
        'model_version': model_version,
        'spacy_version': spacy_version,
        'analysis_text_policy': 'Offset-preserving masking of CJK parenthetical glosses, conversion of full-width punctuation, and removal of decorative marks.',
    }
    conn.execute('''UPDATE analysis_runs SET completed_at=?,status=?,notes=? WHERE run_id=?''',
                 (utc_now(), 'completed', json.dumps(summary, ensure_ascii=False), run_id))
    return summary


def build_lexical_metrics(conn, run_id: int):
    # Form metrics retain all source occurrences; unaligned POS is explicitly separated.
    # Lemma metrics use only exact single-token alignments with non-empty lemmas.
    passage_info = {
        r['passage_id']: (r['year'], r['quality_status'])
        for r in conn.execute('''SELECT p.passage_id,pa.year,p.quality_status FROM passages p
                                 JOIN papers pa USING(paper_id)''')
    }
    rows = conn.execute('''SELECT o.occurrence_id,o.passage_id,w.form_lower,oa.lemma,oa.pos_coarse,oa.alignment_status
                           FROM occurrences o JOIN word_forms w USING(word_id)
                           JOIN occurrence_analyses oa ON oa.occurrence_id=o.occurrence_id AND oa.run_id=?''',
                        (run_id,)).fetchall()
    for scope in ('all','unverified'):
        chosen = [r for r in rows if scope == 'all' or passage_info[r['passage_id']][1] == 'unverified']
        for unit in ('form','lemma'):
            if unit == 'form':
                items = [(r['passage_id'], r['form_lower'], r['pos_coarse'] or 'UNALIGNED') for r in chosen]
            else:
                items = [(r['passage_id'], r['lemma'], r['pos_coarse']) for r in chosen
                         if r['alignment_status'] == 'exact_single_token' and r['lemma'] and r['pos_coarse']]
            if not items:
                continue
            by_term_doc = defaultdict(Counter)
            lengths = Counter()
            for pid, term, pos in items:
                by_term_doc[(term, pos)][pid] += 1
                lengths[pid] += 1
            total = sum(lengths.values())
            n_docs = sum(1 for pid, (_, status) in passage_info.items()
                         if scope == 'all' or status == 'unverified')
            for (term, pos), dc in by_term_doc.items():
                freq = sum(dc.values())
                df = len(dc)
                yf = len({passage_info[pid][0] for pid in dc})
                dp = 0.5 * sum(abs(dc.get(pid, 0) / freq - lengths.get(pid, 0) / total)
                               for pid, (_, status) in passage_info.items()
                               if scope == 'all' or status == 'unverified')
                idf = 1.0 + math.log((n_docs + 1) / (df + 1))
                max_share = max(dc.values()) / freq
                conn.execute('''INSERT INTO lexical_metrics
                    (run_id,scope,unit,term,pos_coarse,frequency,document_frequency,year_frequency,
                     tokens_per_million,idf,dispersion_dp,max_document_share,denominator_tokens)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                    (run_id, scope, unit, term, pos, freq, df, yf, freq / total * 1e6,
                     idf, dp, max_share, total))


def exam_pos_groups(pos: str):
    """Return comparable UCREL-style POS groups for spaCy Universal POS labels."""
    if pos in ('VERB', 'AUX'):
        return ('VERB_AUX',)
    if pos in ('CCONJ', 'SCONJ'):
        return ('CONJ',)
    if pos in ('DET', 'PRON'):
        return (pos, 'DET_PRON')
    return (pos,)


def import_reference_csv(conn, run_id, csv_path: Path, reference_id: str, term_unit: str,
                         corpus_tokens: int, corpus_name: str, corpus_version: str,
                         subcorpus: str, license_name: str, source_url: str,
                         frequency_basis: str = 'raw_count'):
    if term_unit not in ('form','lemma'):
        raise ValueError('--reference-unit must be form or lemma')
    if frequency_basis not in ('raw_count', 'per_million'):
        raise ValueError('--reference-frequency-basis must be raw_count or per_million')
    if corpus_tokens <= 0:
        raise ValueError('--reference-tokens must be positive')
    run = conn.execute("SELECT status FROM analysis_runs WHERE run_id=?", (run_id,)).fetchone()
    if not run or run['status'] != 'completed':
        raise RuntimeError('Reference import requires a completed spaCy analysis run.')
    digest = sha256_file(csv_path)
    conn.execute('''INSERT OR REPLACE INTO reference_corpora
        (reference_id,corpus_name,corpus_version,subcorpus,corpus_tokens,term_unit,frequency_basis,license,source_url,source_status,file_sha256,notes)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?)''',
        (reference_id,corpus_name,corpus_version,subcorpus,corpus_tokens,term_unit,frequency_basis,
         license_name,source_url,'imported',digest,
         'Frequency basis explicitly recorded; per-million source values are imported directly without reconstructing raw counts.'))
    conn.execute('DELETE FROM reference_lexemes WHERE reference_id=?', (reference_id,))

    aggregated = {}
    with csv_path.open('r', encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        required = {'term','pos_coarse'}
        required.add('raw_frequency' if frequency_basis == 'raw_count' else 'frequency_per_million')
        if not required.issubset(set(reader.fieldnames or [])):
            raise ValueError(f'Reference CSV must contain columns: {sorted(required)}')
        for row in reader:
            term = (row.get('term') or '').strip().lower()
            pos = (row.get('pos_coarse') or 'X').strip().upper()
            if not term:
                continue
            if frequency_basis == 'raw_count':
                raw = int(row['raw_frequency'])
                if raw < 0:
                    continue
                rate = raw / corpus_tokens * 1e6
            else:
                raw = None
                rate = float(row['frequency_per_million'])
                if rate < 0:
                    continue
            key = (term, pos)
            item = aggregated.setdefault(key, {'raw': 0 if frequency_basis == 'raw_count' else None,
                                                'rate': 0.0, 'raw_tags': set(), 'rank': None})
            if frequency_basis == 'raw_count':
                item['raw'] += raw
            item['rate'] += rate
            if row.get('raw_pos_tag'):
                item['raw_tags'].add(row['raw_pos_tag'].strip())
            if row.get('rank'):
                rank = int(row['rank'])
                item['rank'] = rank if item['rank'] is None else min(item['rank'], rank)

    for (term, pos), item in aggregated.items():
        conn.execute('''INSERT OR REPLACE INTO reference_lexemes
            (reference_id,term,term_unit,pos_coarse,raw_pos_tag,raw_frequency,frequency_per_million,frequency_basis,rank)
            VALUES(?,?,?,?,?,?,?,?,?)''',
            (reference_id,term,term_unit,pos,';'.join(sorted(item['raw_tags'])) or None,
             item['raw'],item['rate'],frequency_basis,item['rank']))

    # Harmonize spaCy Universal POS with the coarser UCREL classes before joining.
    exam_groups = defaultdict(lambda: {'frequency': 0, 'denominator': None})
    lm_rows = conn.execute('''SELECT scope,unit,term,pos_coarse,frequency,denominator_tokens
                              FROM lexical_metrics WHERE run_id=? AND unit=?''',
                           (run_id,term_unit)).fetchall()
    for r in lm_rows:
        for group in exam_pos_groups(r['pos_coarse']):
            item = exam_groups[(r['scope'],r['unit'],r['term'],group)]
            item['frequency'] += r['frequency']
            item['denominator'] = r['denominator_tokens']

    conn.execute('DELETE FROM reference_comparisons WHERE reference_id=? AND run_id=?', (reference_id,run_id))
    inserted = 0
    for ref in conn.execute('''SELECT term,term_unit,pos_coarse,raw_frequency,frequency_per_million
                               FROM reference_lexemes WHERE reference_id=?''', (reference_id,)).fetchall():
        for scope in ('all','unverified'):
            exam = exam_groups.get((scope,ref['term_unit'],ref['term'],ref['pos_coarse']))
            if not exam or not exam['denominator']:
                continue
            exam_freq = exam['frequency']
            exam_rate = exam_freq / exam['denominator'] * 1e6
            ref_rate = ref['frequency_per_million']
            ratio = math.log2(exam_rate/ref_rate) if exam_rate > 0 and ref_rate > 0 else None
            conn.execute('''INSERT INTO reference_comparisons
                (run_id,scope,reference_id,unit,term,pos_coarse,exam_frequency,exam_per_million,
                 reference_frequency,reference_per_million,log2_rate_ratio)
                VALUES(?,?,?,?,?,?,?,?,?,?,?)''',
                (run_id,scope,reference_id,ref['term_unit'],ref['term'],ref['pos_coarse'],
                 exam_freq,exam_rate,ref['raw_frequency'],ref_rate,ratio))
            inserted += 1
    return len(aggregated), inserted


def main():
    ap = argparse.ArgumentParser(description='Non-destructive v0.2 to v0.3.1 migration, spaCy analysis and reference-frequency import.')
    ap.add_argument('--source', default='gaokao_reading_v0_2.sqlite')
    ap.add_argument('--output', default='gaokao_reading_v0_3.sqlite')
    ap.add_argument('--run-analysis', action='store_true', help='Run en_core_web_sm annotation; requires installed model.')
    ap.add_argument('--overwrite', action='store_true', help='Replace the output file if it already exists.')
    ap.add_argument('--reference-csv', help='Optional normalized reference CSV; columns depend on --reference-frequency-basis.')
    ap.add_argument('--reference-frequency-basis', choices=['raw_count','per_million'], default='raw_count', help='Whether the CSV contains raw counts or published frequencies per million.')
    ap.add_argument('--reference-id', help='Reference corpus ID, e.g. BNC1994_WRITTEN_INFORMATIVE.')
    ap.add_argument('--reference-unit', choices=['form','lemma'], help='Whether reference terms are word forms or lemmas.')
    ap.add_argument('--reference-tokens', type=int, help='Exact token denominator for the imported reference subcorpus.')
    ap.add_argument('--reference-name', default='British National Corpus 1994')
    ap.add_argument('--reference-version', default='WFWSE 2001 List 4.1; UCREL frequency-list release')
    ap.add_argument('--reference-subcorpus', default='written informative')
    ap.add_argument('--reference-license', default='CC BY-SA 2.0 UK: England & Wales')
    ap.add_argument('--reference-url', default='https://ucrel.lancs.ac.uk/bncfreq/lists/4_1_imagvinform_alpha.txt')
    args = ap.parse_args()
    src, dst = Path(args.source).resolve(), Path(args.output).resolve()
    if not src.exists():
        raise SystemExit(f'Source database not found: {src}')
    if dst.exists():
        if not args.overwrite:
            raise SystemExit(f'Output already exists: {dst}. Use --overwrite to recreate it from the source.')
        dst.unlink()
    shutil.copy2(src, dst)
    source_hash = sha256_file(src)
    conn = sqlite3.connect(dst)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys=ON')
    try:
        version = metadata_get(conn, 'schema_version')
        if version != EXPECTED_SOURCE_VERSION:
            raise RuntimeError(f'Expected source schema {EXPECTED_SOURCE_VERSION}, found {version!r}')
        conn.executescript(SCHEMA_SQL)
        # Preserve the complete v0.2 metadata snapshot before updating the active schema version.
        if conn.execute('SELECT COUNT(*) FROM metadata_v0_2').fetchone()[0] == 0:
            conn.execute('INSERT INTO metadata_v0_2(key,value) SELECT key,value FROM metadata')
        create_reference_candidates(conn)
        metadata_set(conn, 'source_schema_version', version)
        metadata_set(conn, 'schema_version', TARGET_SCHEMA_VERSION)
        metadata_set(conn, 'v0_3_source_sha256', source_hash)
        metadata_set(conn, 'v0_3_migration', 'Non-destructive schema extension; v0.2 source tables preserved, with metadata version keys extended in the active metadata table.')
        metadata_set(conn, 'v0_3_lemma_policy', 'Lemma and POS are populated only from exact one-token spaCy character alignment. Partial-token, multi-token and unaligned cases remain NULL and are reported; no guessed lemma.')
        metadata_set(conn, 'v0_3_1_analysis_text_policy', 'Offset-preserving masking of CJK parenthetical glosses; full-width punctuation converted; decorative marks removed; original source text and offsets retained.')
        metadata_set(conn, 'v0_3_1_alignment_policy', 'partial_token distinguishes a source occurrence that is only a substring of one parser token from a true multi_token_span.')
        metadata_set(conn, 'v0_3_reference_policy', 'BNC WFWSE List 4.1 provides lemma-level frequencies per million words for informative and imaginative writing; importer stores published rates directly and harmonizes POS classes. No BNC data imported unless supplied as normalized CSV.')
        metadata_set(conn, 'v0_3_segment_policy', 'Existing sentences table contains rule-based text segments, including headings/tables/fragments; parser outputs are exploratory until segment type is reviewed.')
        run_id = create_schema_only_run(conn)
        conn.commit()
        if args.run_analysis:
            try:
                import spacy
                # Run model analysis in the newly created database.
                summary = analyze_with_spacy(conn, run_id)
                conn.commit()
                print('analysis_summary', json.dumps(summary, ensure_ascii=False))
            except Exception:
                conn.rollback()
                # The schema and source copy are still retained. Mark the run as failed/pending.
                conn.execute("UPDATE analysis_runs SET status='model_unavailable_or_failed',notes=? WHERE run_id=?",
                             ('Analysis did not complete; install the compatible model and rerun from v0.2.', run_id))
                conn.commit()
                raise
        else:
            print('Created schema-only v0.3. No lemma/POS/dependency analysis has been run.')
        if args.reference_csv:
            required = [args.reference_id, args.reference_unit, args.reference_tokens]
            if any(x is None for x in required):
                raise SystemExit('--reference-csv requires --reference-id, --reference-unit and --reference-tokens.')
            imported, comparisons = import_reference_csv(conn, run_id, Path(args.reference_csv).resolve(),
                args.reference_id, args.reference_unit, args.reference_tokens, args.reference_name,
                args.reference_version, args.reference_subcorpus, args.reference_license, args.reference_url,
                args.reference_frequency_basis)
            conn.commit()
            print('reference_rows_imported', imported)
            print('reference_comparisons_created', comparisons)
        print('output', dst)
        print('source_sha256', source_hash)
        print('schema_version', metadata_get(conn, 'schema_version'))
        print('integrity_check', conn.execute('PRAGMA integrity_check').fetchone()[0])
        print('foreign_key_issues', len(conn.execute('PRAGMA foreign_key_check').fetchall()))
        print('tables', conn.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'").fetchone()[0])
        print('views', conn.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='view'").fetchone()[0])
        print('analysis_runs', [tuple(r) for r in conn.execute('SELECT run_id,status,model_name,model_version FROM analysis_runs')])
    finally:
        conn.close()

if __name__ == '__main__':
    main()
