import csv,json,collections as co,sys,platform,hashlib,openpyxl
from pathlib import Path
O=Path(__file__).resolve().parent.parent
def read(n):
 with (O/'data'/(n+'.csv')).open(encoding='utf-8-sig',newline='') as f:
  return list(csv.DictReader(f))
print('Python',platform.python_version(),platform.platform(),'openpyxl',openpyxl.__version__)
m=read('form_lemma_map');links={r['mapping_id']:r for r in m}
assert len(m)==len(links)==6473
cx=read('contexts');assert len(cx)==32618 and sum(bool(x['lemma']) for x in cx)==31520
n=co.Counter(x['mapping_id'] for x in cx)
assert all(int(a['freq'])==n[a['mapping_id']] for a in m)
assert all('【'+r['original']+'】' in r['sentence'] for r in cx)
print('mapped positions, highlights',len(cx))
topics={(r['field'],r['label'],r['parent']):r for r in read('topic_summary')}
tagged=co.defaultdict(set)
for r in read('cefrj_match'):
 for f in ['Coreinventory1','Coreinventory2','Threshold']:
  if r[f]:tagged[r['mapping_id']].add(topics[f,r[f],r['Coreinventory1'] if f=='Coreinventory2' else '']['topic_id'])
bytopic=co.defaultdict(set);art=co.Counter();pairs=co.Counter();years=co.defaultdict(set)
for x in cx:
 for t in tagged[x['mapping_id']]:
  bytopic[t].add((x['lemma'],x['pos']));art[x['article_id'],t]+=1;pairs[t,x['lemma'],x['pos']]+=1;years[t].add(x['year'])
assert art=={(x['article_id'],x['topic_id']):int(x['occurrences']) for x in read('article_topics')}
assert pairs=={(x['topic_id'],x['lemma'],x['pos']):int(x['freq']) for x in read('topic_words')}
for r in topics.values():
 t=r['topic_id']
 assert [int(r[k]) for k in ['entries','docs','years','freq']]==[len(bytopic[t]),sum(j==t for i,j in art),len(years[t]),sum(a for (i,j),a in art.items() if j==t)]
print('topics, article-topic, term-topic totals',len(topics),len(art),len(pairs))
for unit in ['lemma','form']:
 a=read('vocabulary_'+unit)
 assert sum(int(x['freq']) for x in a)==(31520 if unit=='lemma' else 32618)
 for r in a:
  mids=r['mappings'].split(' | ')
  assert int(r['freq'])==sum(n[x] for x in mids)
  assert all(links[x][unit]==r['word'] and links[x]['pos']==r['pos'] for x in mids)
 print(unit,len(a),'prior',sum(r['prior_signal']=='1' for r in a))
a=read('vocabulary_lemma')
save=[x for x in a if x['prior_signal']=='1']
assert len(save)==286
with (O/'data/candidates.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=a[0].keys());w.writeheader();w.writerows(save)
print('candidate rows',len(save),'with topic',sum(bool(x['Threshold'] or x['Coreinventory1'] or x['Coreinventory2']) for x in save))
for name in ['keywords_text_dispersion','keywords_log_likelihood']:
 a=read(name)
 assert len(a)==761 and any(float(x['KEYNESS'])<0 for x in a)
 print(name,len(a))
if len(sys.argv)>1:
 totals=json.loads((Path(sys.argv[1])/'counts.json').read_text('utf8'))
 for r in read('level_summary'):
  key='/'.join([r['unit'],'band' if r['resource']=='BNC/COCA' else 'cefr',r['level'].replace('unmatched','none')])
  assert totals[key]==int(r['entries']),key
 for r in topics.values():assert totals['lemma/theme/'+r['topic_id']]==int(r['entries'])
 print('both level resources and 74 lemma topics match browser')
 for f,size in [('combo',1),('form',1),('all',4774),('education',11)]:
  with (Path(sys.argv[1])/(f+'.csv')).open(encoding='utf-8-sig',newline='') as h:
   rows=list(csv.DictReader(h))
   assert all("【" in r["原文例句"] for r in rows) and len(rows)==size and all(None not in x and None not in x.values() for x in rows)
   if f=='education':assert all(r['Coreinventory1']=='Education' and r['既有突出候选']=='1' for r in rows)
   if f=='combo':assert rows[0]['CEFR-J']=='B1' and rows[0]['词族头词及等级']=='research@2K'
   print('browser CSV',f,size,'OK')
print('PASS')
