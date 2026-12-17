# Gaokao English Reading Vocabulary · v0.5

[中文](README.md) · [Download release](https://github.com/dmsswa/gaokao-english-reading-vocabulary/releases/tag/v0.5.0) · [Licenses](DATA_LICENSES.md)

Explore how English words are distributed across 118 reading passages from Chinese university entrance examinations (2010–2022). The Chinese-language interface combines spelling, lemma, part of speech, document coverage, frequency, word families, CEFR-J labels and topics. It compares the reading sample with 1,000 written MASC segments.

Unzip the release and open **[site/index.html](site/index.html)** offline. Search for `researcher` with the 2K family band, B1 and 名词 (noun) selected. Open a row to inspect years and document counts. The CSV button exports all matching entries. The public site contains actual statistics, with no exam passage text or sentence positions.

[The lemma table](data/core/v05/vocabulary_lemma.csv) contains 4,774 entries. The [form table](data/core/v05/vocabulary_form.csv) contains 6,470. In a separate lemma analysis, 55 content entries were absent from the earlier screening and 13 satisfied the study's stability checks. These are sample-specific comparisons. They do not measure learner knowledge or predict future exams.

## Reproduce locally

Use Python 3.12. Run `python scripts/build_site.py` in the repository root to rebuild the public page from the included aggregate files. No external downloads are required. Unzip [public.sqlite.zip](database/sqlite/public.sqlite.zip) into a separate directory for SQL queries. See the [schema](database/schema/public_columns.csv) and [data inventory](data/inventory.csv).

Run `python tests/check_data.py` to check both builds and the database. For browser tests install `python -m pip install -r requirements.txt` and `python -m playwright install chromium`, then run `python tests/public_view.py`. See [reproduction notes](docs/REPRODUCE.md) for optional WebKit and historical dependencies.

For concordances, open [the separate original demo](app/demo.html) or supply your own authorized, aligned texts following [the input format](app/docs/DATA.md). Its example labels and rates are simulated. Private exam passages, their positions and legacy TextBlob counts are excluded. Historical code is archived for inspection. Repeating the complete historical experiment requires separate lawful inputs.

MIT covers original software only. The Paul Nation BNC/COCA matches sourced through EAPFoundation.com are for educational, non-commercial use. Leech, Rayson and Wilson's BNC tables retain CC BY-SA 2.0 UK. MASC retains CC BY 3.0 US. The CEFR-J Wordlist 1.6 adaptation credits Yukio Tono, Tokyo University of Foreign Studies. See [third-party notices](THIRD_PARTY_NOTICES.md) before redistribution.
