import sqlite3,sys,runpy,types,json,csv,hashlib
from pathlib import Path
from collections import Counter
import gaokao_upgrade_v0_3_1 as src
O=Path(__file__).resolve().parent
db=Path(sys.argv[1]).resolve()
mod=types.ModuleType('build')
mod.DB=db
def check(ok,msg):
 if not ok: raise ValueError(msg)
mod.check=check
sys.modules['build']=mod
runpy.run_path(str(O/'audit.py'))
con=sqlite3.connect(db.as_uri()+'?mode=ro&immutable=1',uri=True)
con.row_factory=sqlite3.Row
class Capture:
 def execute(self,q,*params):
  if q.lstrip().startswith('SELECT'):return con.execute(q,*params)
  assert q.lstrip().startswith('UPDATE analysis_runs')
 def executemany(self,q,records):
  if 'INSERT INTO segment_analyses' in q:self.seg=records
  elif 'INSERT INTO occurrence_analyses' in q:self.occ=records
  else:raise ValueError(q)
sink=Capture()
src.build_lexical_metrics=lambda *a:None
summary=src.analyze_with_spacy(sink,1)
print(summary,flush=True)
assert summary['spacy_version']=='3.8.21' and summary['model_version']=='3.8.0'
columns='lemma pos_coarse pos_fine dep_label head_surface head_char_start head_occurrence_id token_text morph alignment_status'.split()
old={r['occurrence_id']:r for r in con.execute("""select o.occurrence_id,o.surface,o.passage_id,o.sentence_id,o.char_start,o.char_end,p.quality_status,pa.year,a.* from occurrences o join occurrence_analyses a using(occurrence_id) join passages p using(passage_id) join papers pa using(paper_id) where a.run_id=1""")}
h=['occurrence_id','surface','passage_id','sentence_id','char_start','char_end','quality_status','year']
out=[];changes=[];counts=Counter();newids=set()
for _,oid,*vals in sink.occ:
 r=old[oid]
 diffs=[k for k,v in zip(columns,vals) if r[k]!=v]
 row=[r[k] for k in h+columns]+vals+['|'.join(diffs)]
 out.append(row)
 if diffs:
  changes.append(row)
  counts.update((r['quality_status'],k) for k in diffs)
  if 'lemma' in diffs and r['quality_status']=='unverified':newids.add(oid)
def save(n,header,data):
 with open(O/(n+'.csv'),'w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(header);w.writerows(data)
head=h+['old_'+k for k in columns]+['new_'+k for k in columns]+['changes']
assert len(out)==len(old)
save('version_all',head,out);save('version_diff',head,changes)
segments={r[0]:tuple(r[1:]) for r in con.execute('select sentence_id,parser_token_count,parser_sentence_count from segment_analyses where run_id=1')}
save('segment_check',['sentence_id','old_tokens','old_sentences','new_tokens','new_sentences'],[[i,*segments[i],a,b] for _,i,a,b,*_ in sink.seg])
pred={int(r['occurrence_id']) for r in csv.DictReader(open(O/'lemma_audit_22.csv',encoding='utf-8-sig'))}
print('scope changes',counts,'segment count differences',sum(segments[i]!=(a,b) for _,i,a,b,*_ in sink.seg))
print('predicted',len(pred),'actual',len(newids),'overlap',len(pred&newids),'extra',newids-pred,'missing',pred-newids)
print('DB after',hashlib.sha256(db.read_bytes()).hexdigest())
