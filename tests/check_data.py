"""Offline release checks on the public inputs, without the source database."""
import csv,sqlite3,zipfile,tempfile,hashlib,json,sys,subprocess,collections
from pathlib import Path
root=Path(__file__).resolve().parents[1]
data=root/'data'
def read(file):
    with file.open(encoding='utf-8-sig',newline='') as f:
        yield from csv.DictReader(f)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
with (root/'docs/SHARED_FILES.tsv').open(encoding='utf8') as shared:
    aliases={r['v0.5.0_path']:r['canonical_path'] for r in csv.DictReader(shared,delimiter='\t')}
for item in read(data/'inventory.csv'):
    path=data/(item['table']+'.csv')
    path=root/aliases.get(path.relative_to(root).as_posix(),path)
    assert digest(path)==item['sha256'],path
    assert sum(1 for r in read(path))==int(item['rows']),path
for file in data.rglob('*.csv'):
    with file.open(encoding='utf-8-sig',newline='') as f:
        reader=csv.reader(f)
        cols=next(reader)
        assert len(cols)==len(set(cols)),file
        assert not set('context context_review example example2 example_index example_sentence sentence_text raw_passage raw_question token_order occurrence_id penn_context 原文窗口'.split()).intersection(cols),file
        assert all(len(r)==len(cols) for r in reader),file
with tempfile.TemporaryDirectory() as td:
    with zipfile.ZipFile(root/'database/sqlite/public.sqlite.zip') as z:
        assert z.namelist()==['public.sqlite']
        db=sqlite3.connect(Path(z.extract('public.sqlite',td)).as_uri()+'?mode=ro',uri=True)
    def val(sql):return db.execute(sql).fetchone()[0]
    assert val('pragma integrity_check')=='ok' and not db.execute('pragma foreign_key_check').fetchall()
    assert val('pragma freelist_count')==0
    tables={r[0] for r in db.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'")}
    assert not tables.intersection('reference_counts source_records occurrences sentences questions occurrence_analyses token_annotations'.split())
    schema=collections.defaultdict(list)
    for r in read(root/'database/schema/public_columns.csv'):
        schema[r['object']].append(r['field'])
    assert set(schema)==tables
    for t in tables:
        assert schema[t]==[r[1] for r in db.execute(f'pragma table_info("{t}")')]
        if t.startswith('v05_'):
            path=data/('bnccoca' if t=='v05_family_match' else 'core')/'v05'/(t[4:]+'.csv')
            assert val(f'select count(*) from {t}')==sum(1 for _ in read(path))
    for t,n in [('reference_lexemes',635455),('reference_lexeme_statistics',635487),('reference_comparison_stability',4255),
                ('v05_vocabulary_lemma',4774),('v05_vocabulary_form',6470),('v05_candidates',286),('v05_form_lemma_map',6473),
                ('v05_target_manifest',118),('v05_topic_summary',74)]:
        assert val(f'select count(*) from {t}')==n,t
    for t in ['family_match','cefrj_match','article_counts']:
        assert val(f'select count(distinct mapping_id) from v05_{t} join v05_form_lemma_map using(mapping_id)')==6473
    assert val('select sum(freq) from v05_article_counts')==32618
    assert val('select sum(freq) from v05_vocabulary_lemma')==31520
    assert val('select sum(freq) from v05_vocabulary_form')==32618
    assert val('select count(*) from v05_form_lemma_map m join (select mapping_id,sum(freq) f,count(distinct article_id) d from v05_article_counts group by 1) a using(mapping_id) where a.f!=m.freq or a.d!=m.docs')==0
    assert val('select count(*) from v05_vocabulary_lemma where prior_signal=1')==286
    assert val('select count(*) from v05_vocabulary_lemma where CEFR is not null')==2877
    print('PASS SQLite',sqlite3.sqlite_version,len(tables),'tables')
    db.close()
for script,html in [('scripts/build_site.py','site/index.html'),('app/src/build.py','app/demo.html')]:
    before=digest(root/html)
    subprocess.run([sys.executable,str(root/script)],check=True)
    assert digest(root/('app/build/demo.html' if html.startswith('app') else html))==before
print('PASS CSV, schema, counts, joins and two HTML builds')
