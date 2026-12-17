"""Create a new projection, never a copy of source pages. Requires original local DB."""
from pathlib import Path
from hashlib import sha256
import csv,sqlite3,sys,zipfile,os,re
from tempfile import TemporaryDirectory

src=Path(sys.argv[1]).resolve()
root=Path(sys.argv[2]).resolve()
expected='72fa8f23ed16d12fa1fd7369a41502acc2853e3009207c34af91c7847dfcf9cb'
assert sha256(src.read_bytes()).hexdigest()==expected
db=sqlite3.connect(src.as_uri()+'?mode=ro&immutable=1',uri=True)
assert db.execute('pragma integrity_check').fetchone()==('ok',)
assert not db.execute('pragma foreign_key_check').fetchall()
dest=root/'database'
schema=dest/'schema'
schema.mkdir(exist_ok=True,parents=True)
(dest/'sqlite').mkdir(exist_ok=True)
objects=db.execute("select type,name,tbl_name,sql from sqlite_master where sql is not null and name not like 'sqlite_%' order by rowid").fetchall()
(schema/'original.sql').write_text(';\n\n'.join(x[3] for x in objects)+';\n',encoding='utf8')
keep=set('analysis_runs lexical_metrics reference_corpora reference_lexemes reference_lexeme_statistics reference_comparisons reference_import_audit reference_comparison_yearly reference_comparison_stability papers'.split())
projection={
 'passages':'passage_id,paper_id,passage_label,quality_status,token_count',
 'quality_flags':'passage_id,issue_code,severity',
 'vocabulary_metrics':'scope,unit,term,frequency,document_frequency,year_frequency,tokens_per_million,idf,dispersion_dp,max_document_share',
 'word_stats':'form_lower,token_frequency,document_frequency',
 'word_stats_unverified':'form_lower,token_frequency,document_frequency'}
summaries={'segment_analyses':'run_id,parser_token_count,parser_sentence_count,ends_with_terminal_punctuation,segment_type',
 'sentence_features':'token_count,verb_tag_count,noun_phrase_start_count,verb_phrase_start_count,subordinating_or_preposition_tag_count'}
def qi(n):
    return '"'+n.replace('"','""')+'"'

with TemporaryDirectory(ignore_cleanup_errors=True) as td:
    file=Path(td)/'public.sqlite'
    out=sqlite3.connect(file.as_uri(),uri=True)
    out.execute('pragma journal_mode=off')
    out.execute('pragma temp_store=MEMORY')
    out.execute('attach database ? as private',(src.as_uri()+'?mode=ro&immutable=1',))
    report=[]
    for typ,t,_,sql in objects:
        if typ not in ('table','view'):continue
        names=','.join(a[1] for a in db.execute('pragma table_info('+qi(t)+')'))
        count=db.execute('select count(*) from '+qi(t)).fetchone()[0]
        action='不复制原表，含文本、顺序、注释、旧参考来源或可关联位置'
        if t in keep:
            out.execute(sql)
            out.execute('insert into main.'+qi(t)+' select * from private.'+qi(t))
            action='全表'
        elif t in projection or t in summaries:
            cols=projection.get(t,summaries.get(t))
            extra=(',count(*) as records' if t in summaries else '')
            group=' group by '+cols if t in summaries else ''
            out.execute(f'create table {qi(t)} as select {cols}{extra} from private.{qi(t)}{group} order by {cols}')
            action='分组计数' if group else '仅选列'
        elif t in ['metadata','metadata_v0_2']:
            out.execute(f"create table {t} as select key,value from private.{t} where key not in ('source_file','reference_source','reference_total_ascii_tokens') order by key")
            action='去文件名和旧参考源'
        report.append([typ,t,count,names,action])
    for typ,t,tab,sql in objects:
        if typ=='index' and tab in keep:out.execute(sql)
    out.execute('''create table form_stems as select w.form_lower,s.stem from private.word_forms w join private.form_stems s using(word_id) order by 1,2''')
    out.execute('''create table spacy_mapping as select w.form_lower,a.lemma,a.pos_coarse,a.pos_fine,a.morph,a.dep_label,a.alignment_status,count(*) as frequency,count(distinct o.passage_id) as docs
    from private.occurrence_analyses a join private.occurrences o using(occurrence_id) join private.word_forms w using(word_id)
    group by 1,2,3,4,5,6,7''')
    out.commit()
    out.execute('detach database private')
    for path in sorted((root/'data/core/v05').glob('*.csv'))+[root/'data/bnccoca/v05/family_match.csv']:
        with path.open(encoding='utf-8-sig',newline='') as f:
            r=csv.reader(f)
            cols=next(r)
            t='v05_'+path.stem
            types={'freq','docs','years','year','entries','occurrences','prior_signal','matches','sample_freq','sample_docs','masc_freq','masc_docs','band_K'}
            nums={'LL','TD','target_pm','masc_pm','log_ratio','KEYNESS','LOG-RATIO'}
            spec=','.join(qi(x)+(' INTEGER' if x in types else ' REAL' if x in nums else ' TEXT') for x in cols)
            out.execute(f'create table {t} ({spec})')
            out.executemany('insert into '+t+' values ('+','.join('?'*len(cols))+')',([v or None for v in row] for row in r))
    out.commit()
    assert out.execute('pragma integrity_check').fetchone()==('ok',)
    assert not out.execute('pragma foreign_key_check').fetchall()
    assert out.execute("pragma freelist_count").fetchone()==(0,)
    with (schema/'source_objects.csv').open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f).writerows([['type','object','rows','source_columns','decision'],*report])
    with (schema/'public_columns.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['object','rows','field','type','pk'])
        for t, in out.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%' order by name"):
            n=out.execute('select count(*) from '+qi(t)).fetchone()[0]
            for _,col,kind,_,_,pk in out.execute("pragma table_info("+qi(t)+")"):
                w.writerow([t,n,col,kind,pk])
    (schema/'public.sql').write_text(';\n\n'.join(x[0] for x in out.execute("select sql from sqlite_master where sql is not null and name not like 'sqlite_%'"))+';\n',encoding='utf8')
    out.close()
    target=dest/'sqlite/public.sqlite.zip'
    with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
        archive.writestr('public.sqlite',file.read_bytes())
    print('SQLite',sqlite3.sqlite_version,'bytes',file.stat().st_size,'compressed',target.stat().st_size,'sha256',sha256(file.read_bytes()).hexdigest())
assert sha256(src.read_bytes()).hexdigest()==expected

