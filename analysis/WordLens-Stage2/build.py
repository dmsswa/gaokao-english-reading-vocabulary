"""Generate a self-contained, private offline page. No DB writes."""
import sqlite3, hashlib, json
from pathlib import Path
from collections import Counter,defaultdict
ROOT=Path(__file__).resolve().parent
DB=ROOT/'gaokao_reading_v0_3_3.sqlite'
SHA='72fa8f23ed16d12fa1fd7369a41502acc2853e3009207c34af91c7847dfcf9cb'
def check(ok,msg):
    if not ok: raise ValueError(msg)
def build():
    check(hashlib.sha256(DB.read_bytes()).hexdigest()==SHA,'SHA256')
    db=sqlite3.connect(DB.as_uri()+'?mode=ro&immutable=1',uri=True)
    check(db.execute('pragma integrity_check').fetchall()==[('ok',)],'integrity')
    print('SHA256, integrity OK',sqlite3.sqlite_version)
    docs={i:[y,c,l,t] for i,y,c,l,t in db.execute("""select passage_id,year,category_raw,passage_label,normalized_passage
    from passages join papers using(paper_id) where quality_status='unverified' order by year,passage_id""")}
    check(len(docs)==118 and db.execute("select count(*) from passages where quality_status='quarantine'").fetchone()[0]==6,'scope')
    occ=[]
    groups=defaultdict(list)
    for pid,start,end,a,b,surf,lemma,form,pos in db.execute("""
    select o.passage_id,o.char_start,o.char_end,s.char_start,s.char_end,o.surface,x.lemma,w.form_lower,coalesce(x.pos_coarse,'UNALIGNED')
    from occurrences o join occurrence_analyses x using(occurrence_id)
    join word_forms w using(word_id) join passages p using(passage_id)
    join sentences s on s.sentence_id=o.sentence_id and s.passage_id=o.passage_id
    where x.run_id=1 and p.quality_status='unverified' order by o.passage_id,o.char_start"""):
        t=docs[pid][3]
        check(a<=start<end<=b<=len(t) and t[start:end]==surf,'offset')
        n=len(occ)
        occ.append([pid,start,end,a,b,surf])
        groups['form',form,pos].append(n)
        if lemma: groups['lemma',lemma,pos].append(n)
    rows={'lemma':[],'form':[]}
    for unit,term,pos,f,d,y,m in db.execute("""select unit,term,pos_coarse,frequency,document_frequency,year_frequency,max_document_share
    from lexical_metrics where run_id=1 and scope='unverified' and unit in ('form','lemma') order by term,pos_coarse"""):
        ids=groups.pop((unit,term,pos))
        counts=Counter(occ[i][0] for i in ids)
        check((f,d,y)==(len(ids),len(counts),len({docs[p][0] for p in counts})) and abs(m-max(counts.values())/f)<1e-10,(term,pos))
        rows[unit].append([term,pos,f,d,y,m,ids])
    check(not groups and len(occ)==32618,'coverage')
    for u,rs in rows.items():
        print(u,len(rs),'rows checked, tokens',sum(r[2] for r in rs))
        for r in rs:
            if r[0] in ('result','wolf'): print(r[:6])
    from reference import attach
    attach(db,rows)
    db.close()
    data=json.dumps(dict(docs=docs,occ=occ,rows=rows),ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    page=(ROOT/'template.html').read_text('utf8').replace('/*DATA*/',data)
    page=page.replace('</script></html>',(ROOT/'browser-test.js').read_text('utf8')+'\n</script></html>')
    (ROOT/'WordLens.html').write_text(page,'utf8')
if __name__=='__main__': build()
