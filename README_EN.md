# Gaokao English Reading Vocabulary

Compare frequency, document coverage, family bands, levels and topics across 118 Gaokao English reading passages from 2010–2022.

**[Open the live explorer](https://dmsswa.github.io/gaokao-english-reading-vocabulary/)** · [中文](README.md)

Search for `researcher`. Select a row to see years and document counts, click a column heading to sort, or export matching rows as CSV. No installation is required. The interface is in Chinese.

- [Single offline HTML](https://github.com/dmsswa/gaokao-english-reading-vocabulary/releases/latest/download/gaokao-vocabulary.html) — download one file and open it in a browser.
- [Full research ZIP](https://github.com/dmsswa/gaokao-english-reading-vocabulary/releases/latest/download/research.zip) — data, source, tests, methods and notices.
- [SQLite only](https://github.com/dmsswa/gaokao-english-reading-vocabulary/releases/latest/download/public.sqlite.zip) — unzip to obtain `public.sqlite`.

The official page uses real aggregate results without embedding exam passages. Word details identify each passage by year, paper, label and original filename; users with their own authorized source TXT files may select the original target_raw folder to view local text and matching forms. See [source tracing](docs/SOURCE_TRACE.md). The [separate demo](app/demo.html) uses original sample texts and fictional classifications for concordances and highlighting.

[Contributing](docs/CONTRIBUTING.md) · [Shared files](docs/SHARED_FILES.tsv) · [Data terms](DATA_LICENSES.md)

[The lemma table](data/core/v05/vocabulary_lemma.csv) contains 4,774 entries. The [form table](data/core/v05/vocabulary_form.csv) contains 6,470. In a separate lemma analysis, 55 content entries were absent from the earlier screening and 13 satisfied the study's stability checks. These are sample-specific comparisons. They do not measure learner knowledge or predict future exams.

## Reproduce locally

Use Python 3.12. Run `python scripts/build_site.py` in the repository root to rebuild the public page from the included aggregate files. No external downloads are required. Unzip [public.sqlite.zip](https://github.com/dmsswa/gaokao-english-reading-vocabulary/releases/latest/download/public.sqlite.zip) into a separate directory for SQL queries. See the [schema](database/schema/public_columns.csv) and [data inventory](data/inventory.csv).

Run `python tests/check_data.py` to check both builds and the database. For browser tests install `python -m pip install -r requirements.txt` and `python -m playwright install chromium`, then run `python tests/public_view.py`. See [reproduction notes](docs/REPRODUCE.md) for optional WebKit and historical dependencies.

For concordances, open [the separate original demo](app/demo.html) or supply your own authorized, aligned texts following [the input format](app/docs/DATA.md). Its example labels and rates are simulated. Private exam passages, their positions and legacy TextBlob counts are excluded. Historical code is archived for inspection. Repeating the complete historical experiment requires separate lawful inputs.

MIT covers original software only. The Paul Nation BNC/COCA matches sourced through EAPFoundation.com are for educational, non-commercial use. Leech, Rayson and Wilson's BNC tables retain CC BY-SA 2.0 UK. MASC retains CC BY 3.0 US. The CEFR-J Wordlist 1.6 adaptation credits Yukio Tono, Tokyo University of Foreign Studies ([download](https://www.cefr-j.org/data/CEFRJ_wordlist_ver1.6.zip)). Written permission received on 2026-12-31 covers the specified project uses. The CEFR-J Project does not officially endorse, supervise, or recommend this tool. New open linguistic resources derived from its data must be distributed free under the same conditions; datasets containing its data must not be sold. Commercial apps must be registered. Other sources retain their own terms. See [third-party notices](THIRD_PARTY_NOTICES.md) before redistribution.
