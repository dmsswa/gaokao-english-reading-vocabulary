CREATE TABLE metadata("key" TEXT,value TEXT);

CREATE TABLE papers(paper_id INTEGER PRIMARY KEY, year INTEGER NOT NULL, category_raw TEXT NOT NULL, UNIQUE(year,category_raw));

CREATE TABLE passages(
  passage_id INT,
  paper_id INT,
  passage_label TEXT,
  quality_status TEXT,
  token_count INT
);

CREATE TABLE quality_flags(
  passage_id INT,
  issue_code TEXT,
  severity TEXT
);

CREATE TABLE word_stats(
  form_lower TEXT,
  token_frequency,
  document_frequency
);

CREATE TABLE word_stats_unverified(
  form_lower TEXT,
  token_frequency,
  document_frequency
);

CREATE TABLE vocabulary_metrics(
  scope TEXT,
  unit TEXT,
  term TEXT,
  frequency INT,
  document_frequency INT,
  year_frequency INT,
  tokens_per_million REAL,
  idf REAL,
  dispersion_dp REAL,
  max_document_share REAL
);

CREATE TABLE sentence_features(
  token_count INT,
  verb_tag_count INT,
  noun_phrase_start_count INT,
  verb_phrase_start_count INT,
  subordinating_or_preposition_tag_count INT,
  records
);

CREATE TABLE metadata_v0_2("key" TEXT,value TEXT);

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

CREATE TABLE segment_analyses(
  run_id INT,
  parser_token_count INT,
  parser_sentence_count INT,
  ends_with_terminal_punctuation INT,
  segment_type TEXT,
  records
);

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

CREATE INDEX idx_reference_lexeme_statistics_term
      ON reference_lexeme_statistics(term, pos_coarse);

CREATE INDEX idx_reference_comparison_yearly_term
      ON reference_comparison_yearly(reference_id, term, pos_coarse, year);

CREATE INDEX idx_reference_comparison_stability_term
      ON reference_comparison_stability(reference_id, term, pos_coarse);

CREATE TABLE form_stems(form_lower TEXT,stem TEXT);

CREATE TABLE spacy_mapping(
  form_lower TEXT,
  lemma TEXT,
  pos_coarse TEXT,
  pos_fine TEXT,
  morph TEXT,
  dep_label TEXT,
  alignment_status TEXT,
  frequency,
  docs
);

CREATE TABLE v05_article_counts ("mapping_id" TEXT,"article_id" TEXT,"surface" TEXT,"freq" INTEGER);

CREATE TABLE v05_article_topics ("article_id" TEXT,"year" INTEGER,"category" TEXT,"slot" TEXT,"topic_id" TEXT,"field" TEXT,"label" TEXT,"parent" TEXT,"entries" INTEGER,"occurrences" INTEGER,"terms" TEXT);

CREATE TABLE v05_candidates ("unit" TEXT,"word" TEXT,"pos" TEXT,"lemma" TEXT,"original_forms" TEXT,"freq" INTEGER,"docs" INTEGER,"years" INTEGER,"year_list" TEXT,"article_ids" TEXT,"mappings" TEXT,"CEFR" TEXT,"Coreinventory1" TEXT,"Coreinventory2" TEXT,"Threshold" TEXT,"note" TEXT,"sample_freq" INTEGER,"sample_docs" INTEGER,"masc_freq" INTEGER,"masc_docs" INTEGER,"LL" REAL,"TD" REAL,"prior_signal" INTEGER,"target_pm" REAL,"masc_pm" REAL,"log_ratio" REAL);

CREATE TABLE v05_cefrj_match ("mapping_id" TEXT,"form" TEXT,"lemma" TEXT,"pos" TEXT,"source" TEXT,"CEFR" TEXT,"Coreinventory1" TEXT,"Coreinventory2" TEXT,"Threshold" TEXT,"headword" TEXT,"cefr_pos" TEXT,"sheet_row" TEXT,"matches" INTEGER,"note" TEXT,"freq" INTEGER,"docs" INTEGER,"years" INTEGER,"year_list" TEXT,"article_ids" TEXT);

CREATE TABLE v05_coverage_comparison ("word" TEXT,"freq" INTEGER,"ref_freq" TEXT,"target_pm" REAL,"ref_pm" TEXT,"diff_pm" TEXT,"LL" REAL,"log_ratio" REAL,"docs" INTEGER,"ref_docs" TEXT,"target_docs_total" TEXT,"ref_docs_total" TEXT,"target_rate" TEXT,"ref_rate" TEXT,"diff_pp" TEXT,"coverage_ratio" TEXT,"TD" REAL,"p_fisher" TEXT,"q_fisher" TEXT,"q_LL" TEXT,"q_TD" TEXT,"official" TEXT);

CREATE TABLE v05_form_lemma_map ("mapping_id" TEXT,"form" TEXT,"lemma" TEXT,"pos" TEXT,"original_forms" TEXT,"alternate_lemma" TEXT,"cefr_source" TEXT,"note" TEXT,"freq" INTEGER,"docs" INTEGER,"years" INTEGER,"year_list" TEXT,"article_ids" TEXT);

CREATE TABLE v05_form_signals ("word" TEXT,"selected" TEXT);

CREATE TABLE v05_genre_summary ("genre" TEXT,"files" TEXT,"excluded_sources" TEXT,"raw_words" TEXT,"exact" TEXT,"multi" TEXT,"partial" TEXT,"slash" TEXT,"segments" TEXT,"tokens" TEXT);

CREATE TABLE v05_keywords_log_likelihood ("N" TEXT,"WORD" TEXT,"FREQUENCY" TEXT,"KEYNESS" REAL,"REF_FREQUENCY" TEXT,"RANGE" TEXT,"REF_RANGE" TEXT,"LOG-RATIO" REAL);

CREATE TABLE v05_keywords_text_dispersion ("N" TEXT,"WORD" TEXT,"FREQUENCY" TEXT,"KEYNESS" REAL,"REF_FREQUENCY" TEXT,"RANGE" TEXT,"REF_RANGE" TEXT,"LOG-RATIO" REAL);

CREATE TABLE v05_lemma_keywords_log_likelihood ("N" TEXT,"WORD" TEXT,"FREQUENCY" TEXT,"KEYNESS" REAL,"REF_FREQUENCY" TEXT,"RANGE" TEXT,"REF_RANGE" TEXT,"LOG-RATIO" REAL);

CREATE TABLE v05_lemma_keywords_text_dispersion ("N" TEXT,"WORD" TEXT,"FREQUENCY" TEXT,"KEYNESS" REAL,"REF_FREQUENCY" TEXT,"RANGE" TEXT,"REF_RANGE" TEXT,"LOG-RATIO" REAL);

CREATE TABLE v05_level_summary ("resource" TEXT,"level" TEXT,"unit" TEXT,"entries" INTEGER,"freq" INTEGER,"docs" INTEGER,"years" INTEGER,"year_list" TEXT,"article_ids" TEXT);

CREATE TABLE v05_masc_reference_manifest ("file" TEXT,"genre" TEXT,"source" TEXT,"seq" TEXT,"start" TEXT,"end" TEXT,"length" TEXT,"mid_sentence_end" TEXT,"included" TEXT);

CREATE TABLE v05_target_manifest ("filename" TEXT,"passage_id" TEXT,"paper_id" TEXT,"year" INTEGER,"category" TEXT,"passage_label" TEXT,"db_token_count" TEXT,"all_occurrence_records" TEXT,"pretagged_exact_tokens" TEXT,"excluded_nonexact_records" TEXT,"pretagged_sentence_lines" TEXT);

CREATE TABLE v05_topic_summary ("topic_id" TEXT,"field" TEXT,"label" TEXT,"parent" TEXT,"entries" INTEGER,"freq" INTEGER,"docs" INTEGER,"years" INTEGER,"year_list" TEXT,"article_ids" TEXT);

CREATE TABLE v05_topic_words ("topic_id" TEXT,"field" TEXT,"label" TEXT,"parent" TEXT,"lemma" TEXT,"pos" TEXT,"form_list" TEXT,"CEFR" TEXT,"prior_signal" INTEGER,"freq" INTEGER,"docs" INTEGER,"years" INTEGER,"year_list" TEXT,"article_ids" TEXT);

CREATE TABLE v05_version_impact ("key" TEXT,"old_freq" TEXT,"old_docs" TEXT,"new_freq" TEXT,"new_docs" TEXT,"ref_freq" TEXT,"ref_docs" TEXT,"old_LL" TEXT,"old_TD" TEXT,"old_hit" TEXT,"new_LL" TEXT,"new_TD" TEXT,"new_hit" TEXT,"v04" TEXT,"delta" TEXT,"selection_change" TEXT);

CREATE TABLE v05_vocabulary_form ("unit" TEXT,"word" TEXT,"pos" TEXT,"lemma" TEXT,"original_forms" TEXT,"freq" INTEGER,"docs" INTEGER,"years" INTEGER,"year_list" TEXT,"article_ids" TEXT,"mappings" TEXT,"CEFR" TEXT,"Coreinventory1" TEXT,"Coreinventory2" TEXT,"Threshold" TEXT,"note" TEXT,"sample_freq" INTEGER,"sample_docs" INTEGER,"masc_freq" INTEGER,"masc_docs" INTEGER,"LL" REAL,"TD" REAL,"prior_signal" INTEGER,"target_pm" REAL,"masc_pm" REAL,"log_ratio" REAL);

CREATE TABLE v05_vocabulary_lemma ("unit" TEXT,"word" TEXT,"pos" TEXT,"lemma" TEXT,"original_forms" TEXT,"freq" INTEGER,"docs" INTEGER,"years" INTEGER,"year_list" TEXT,"article_ids" TEXT,"mappings" TEXT,"CEFR" TEXT,"Coreinventory1" TEXT,"Coreinventory2" TEXT,"Threshold" TEXT,"note" TEXT,"sample_freq" INTEGER,"sample_docs" INTEGER,"masc_freq" INTEGER,"masc_docs" INTEGER,"LL" REAL,"TD" REAL,"prior_signal" INTEGER,"target_pm" REAL,"masc_pm" REAL,"log_ratio" REAL);

CREATE TABLE v05_family_match ("mapping_id" TEXT,"form" TEXT,"lemma" TEXT,"pos" TEXT,"head" TEXT,"band_K" INTEGER,"relation" TEXT,"matches" INTEGER,"freq" INTEGER,"docs" INTEGER,"years" INTEGER,"year_list" TEXT,"article_ids" TEXT);
