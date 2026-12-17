CREATE TABLE metadata(key TEXT PRIMARY KEY, value TEXT NOT NULL);

CREATE TABLE source_records(
 source_index INTEGER PRIMARY KEY, source_line INTEGER UNIQUE NOT NULL, raw_json TEXT NOT NULL,
 source_year INTEGER NOT NULL, source_category TEXT NOT NULL, raw_question TEXT NOT NULL,
 answers_json TEXT NOT NULL, raw_analysis TEXT NOT NULL, source_score REAL
);

CREATE TABLE papers(paper_id INTEGER PRIMARY KEY, year INTEGER NOT NULL, category_raw TEXT NOT NULL, UNIQUE(year,category_raw));

CREATE TABLE passages(
 passage_id INTEGER PRIMARY KEY, source_index INTEGER UNIQUE NOT NULL REFERENCES source_records,
 paper_id INTEGER NOT NULL REFERENCES papers, passage_label TEXT,
 raw_passage TEXT NOT NULL, normalized_passage TEXT NOT NULL, quality_status TEXT NOT NULL
 CHECK(quality_status IN ('unverified','quarantine')), token_count INTEGER NOT NULL
);

CREATE TABLE questions(
 question_id INTEGER PRIMARY KEY, passage_id INTEGER NOT NULL REFERENCES passages, question_number INTEGER NOT NULL,
 question_order INTEGER NOT NULL, raw_block TEXT NOT NULL, stem TEXT NOT NULL,
 option_a TEXT NOT NULL, option_b TEXT NOT NULL, option_c TEXT NOT NULL, option_d TEXT NOT NULL,
 source_answer TEXT NOT NULL CHECK(source_answer IN ('A','B','C','D')), UNIQUE(passage_id,question_order)
);

CREATE TABLE quality_flags(
 flag_id INTEGER PRIMARY KEY, passage_id INTEGER NOT NULL REFERENCES passages,
 issue_code TEXT NOT NULL, severity TEXT NOT NULL, detail TEXT NOT NULL
);

CREATE TABLE sentences(
 sentence_id INTEGER PRIMARY KEY, passage_id INTEGER NOT NULL REFERENCES passages,
 segment_order INTEGER NOT NULL, char_start INTEGER NOT NULL, char_end INTEGER NOT NULL, segment_text TEXT NOT NULL,
 UNIQUE(passage_id,segment_order)
);

CREATE TABLE word_forms(word_id INTEGER PRIMARY KEY, form_lower TEXT UNIQUE NOT NULL);

CREATE TABLE occurrences(
 occurrence_id INTEGER PRIMARY KEY, passage_id INTEGER NOT NULL REFERENCES passages,
 sentence_id INTEGER NOT NULL REFERENCES sentences, word_id INTEGER NOT NULL REFERENCES word_forms,
 token_order INTEGER NOT NULL, surface TEXT NOT NULL, char_start INTEGER NOT NULL,char_end INTEGER NOT NULL,
 UNIQUE(passage_id,token_order)
);

CREATE INDEX idx_occ_word ON occurrences(word_id,passage_id);

CREATE INDEX idx_q_passage ON questions(passage_id);

CREATE INDEX idx_pass_paper ON passages(paper_id);

CREATE VIEW candidate_passages AS SELECT * FROM passages WHERE quality_status='unverified';

CREATE VIEW word_contexts AS
SELECT w.form_lower,p.passage_id,p.paper_id,p.quality_status,o.surface,o.char_start,o.char_end,s.segment_text AS context
FROM occurrences o JOIN word_forms w USING(word_id) JOIN passages p USING(passage_id) JOIN sentences s USING(sentence_id);

CREATE VIEW word_stats AS SELECT w.word_id,w.form_lower,COUNT(*) token_frequency,COUNT(DISTINCT o.passage_id) document_frequency FROM occurrences o JOIN word_forms w USING(word_id) GROUP BY w.word_id,w.form_lower;

CREATE VIEW word_stats_unverified AS SELECT w.word_id,w.form_lower,COUNT(*) token_frequency,COUNT(DISTINCT o.passage_id) document_frequency FROM occurrences o JOIN word_forms w USING(word_id) JOIN candidate_passages p USING(passage_id) GROUP BY w.word_id,w.form_lower;

CREATE TABLE form_stems(word_id INTEGER PRIMARY KEY REFERENCES word_forms, stem TEXT NOT NULL);

CREATE TABLE token_annotations(occurrence_id INTEGER PRIMARY KEY REFERENCES occurrences, pos_tag TEXT NOT NULL, chunk_tag TEXT NOT NULL, pnp_tag TEXT NOT NULL);

CREATE TABLE reference_counts(form_lower TEXT PRIMARY KEY, ref_count INTEGER NOT NULL);

CREATE TABLE vocabulary_metrics(scope TEXT NOT NULL, unit TEXT NOT NULL, term TEXT NOT NULL, frequency INTEGER NOT NULL, document_frequency INTEGER NOT NULL, year_frequency INTEGER NOT NULL, tokens_per_million REAL NOT NULL, idf REAL NOT NULL, dispersion_dp REAL NOT NULL, max_document_share REAL NOT NULL, ref_count INTEGER, ref_per_million REAL, log2_rate_ratio REAL, PRIMARY KEY(scope,unit,term));

CREATE TABLE sentence_features(sentence_id INTEGER PRIMARY KEY REFERENCES sentences, token_count INTEGER NOT NULL, verb_tag_count INTEGER NOT NULL, noun_phrase_start_count INTEGER NOT NULL, verb_phrase_start_count INTEGER NOT NULL, subordinating_or_preposition_tag_count INTEGER NOT NULL);

CREATE VIEW annotated_contexts AS SELECT o.occurrence_id,w.form_lower,f.stem,t.pos_tag,t.chunk_tag,p.passage_id,p.quality_status,s.segment_text AS context,o.surface,o.char_start,o.char_end FROM occurrences o JOIN word_forms w USING(word_id) JOIN form_stems f USING(word_id) JOIN token_annotations t USING(occurrence_id) JOIN passages p USING(passage_id) JOIN sentences s USING(sentence_id);

CREATE TABLE metadata_v0_2 (key TEXT PRIMARY KEY, value TEXT NOT NULL);

CREATE TABLE analysis_runs (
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

CREATE TABLE segment_analyses (
    run_id INTEGER NOT NULL REFERENCES analysis_runs(run_id),
    sentence_id INTEGER NOT NULL REFERENCES sentences(sentence_id),
    parser_token_count INTEGER NOT NULL,
    parser_sentence_count INTEGER NOT NULL,
    ends_with_terminal_punctuation INTEGER NOT NULL CHECK(ends_with_terminal_punctuation IN (0,1)),
    segment_type TEXT NOT NULL DEFAULT 'unclassified',
    PRIMARY KEY(run_id, sentence_id)
);

CREATE TABLE occurrence_analyses (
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

CREATE INDEX idx_occurrence_analyses_lemma ON occurrence_analyses(run_id, lemma, pos_coarse);

CREATE INDEX idx_occurrence_analyses_alignment ON occurrence_analyses(run_id, alignment_status);

CREATE TABLE lexical_metrics (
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

CREATE TABLE reference_corpora (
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

CREATE TABLE reference_lexemes (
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

CREATE TABLE reference_comparisons (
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
    log2_rate_ratio REAL, exam_denominator_tokens INTEGER,
    PRIMARY KEY(run_id, scope, reference_id, unit, term, pos_coarse)
);

CREATE TABLE question_annotations (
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

CREATE INDEX idx_question_annotations_question ON question_annotations(question_id);

CREATE VIEW occurrence_analyses_latest AS
SELECT oa.* FROM occurrence_analyses oa
JOIN (SELECT MAX(run_id) AS run_id FROM analysis_runs WHERE status='completed') r
USING(run_id);

CREATE TABLE reference_lexeme_statistics (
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

CREATE INDEX idx_reference_lexeme_statistics_term
      ON reference_lexeme_statistics(term, pos_coarse);

CREATE TABLE reference_import_audit (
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

CREATE TABLE reference_comparison_yearly (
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

CREATE INDEX idx_reference_comparison_yearly_term
      ON reference_comparison_yearly(reference_id, term, pos_coarse, year);

CREATE TABLE reference_comparison_stability (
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

CREATE INDEX idx_reference_comparison_stability_term
      ON reference_comparison_stability(reference_id, term, pos_coarse);
