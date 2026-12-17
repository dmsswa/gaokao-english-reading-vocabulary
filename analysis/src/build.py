from pathlib import Path
import csv,json,re,os,sqlite3,hashlib
from collections import defaultdict,Counter
os.chdir(Path(__file__).resolve().parent)
db=Path('gaokao_reading_v0_3_3.sqlite')
assert hashlib.sha256(db.read_bytes()).hexdigest()=='72fa8f23ed16d12fa1fd7369a41502acc2853e3009207c34af91c7847dfcf9cb'
con=sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)
assert con.execute('pragma integrity_check').fetchone()==('ok',)
base=Path('base.html').read_text('utf8')
d=json.loads(base.splitlines()[77].split('=',1)[1].rstrip(';'))
def read(name):
 with open(name+'.csv',encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def key(r):return r['lemma'],r['pos']
def table(name):
 rows=read(name)
 t={key(r):r for r in rows}
 assert len(t)==len(rows)
 return t
allrows,L,E,O=map(table,['content','learner','exam','overlap'])
assert list(map(len,[allrows,L,E,O]))==[3377,1337,248,45]
assert L.keys()&E.keys()==O.keys()
idx={(a,b,s):i for i,(a,b,_,_,_,s) in enumerate(d['occ'])}
ctx=defaultdict(list)
bad=[]
maps={}
for a,raw,norm in con.execute('select passage_id,raw_passage,normalized_passage from passages'):
 if str(a) not in d['docs']:continue
 assert d['docs'][str(a)][3]==norm
 raw=raw.replace('\r\n','\n')
 def chars(t):return [i for i,c in enumerate(t) if not c.isspace()]
 assert ''.join(raw.split()).replace('’',chr(39)).replace('‘',chr(39))==''.join(norm.split())
 maps[a]=dict(zip(chars(raw),chars(norm)))
for r in read('contexts_LOCAL_ONLY'):
 a=int(re.search(r'_p(\d+)_',r['filename'])[1])
 b=int(r['offset'])
 i=idx.get((a,maps[a].get(b),r['original']))
 if i is None:bad.append((a,b,r['original']))
 else:ctx[key(r)].append(i)
print('unmatched',len(bad),bad[:4])

assert not bad and sum(map(len,ctx.values()))==16571
assert len(maps)==118
for k,r in allrows.items():
 ids=ctx[k]
 articles=set()
 for i in ids:
  a,b,e,u,v,t=d['occ'][i]
  assert u<=b<e<=v and d['docs'][str(a)][3][b:e]==t
  articles.add(a)
 years=Counter(d['docs'][str(a)][0] for a in articles)
 assert (len(ids),len(articles),len(years))==tuple(int(r[f]) for f in ('freq','docs','years'))
 assert all(years[y]==int(r['y'+str(y)]) for y in range(2010,2023))
 for tab,flag in [(L,'learner'),(E,'exam'),(O,'both')]:
  assert (k in tab)==(r[flag]=='True')
  if k in tab:assert all(tab[k][f]==v for f,v in r.items())
fields='item lemma pos head band signal forms freq docs years ref_docs TD LL target_rate ref_rate target_pm ref_pm q_LL q_TD flags reading_use learn_use strength'.split()
data=[]
for k in dict.fromkeys([*E,*L]):
 r=O.get(k) or E.get(k) or L[k]
 data.append(dict({f:r.get(f,'') for f in fields},l=k in L,e=k in E,ids=ctx[k],rank=len(data)))
print('validated',len(ctx),len(data),sum(len(r['ids']) for r in data))
assert len(data)==1540
ui=Path('discover.html').read_text('utf8')
js=Path('discover.js').read_text('utf8')
out=base.replace('高考英语阅读词汇筛选器 v0.4','高考英语阅读词汇筛选工具').replace('高考英语阅读词汇筛选器','自由筛选').replace('<main>',ui+'<main id="legacy" hidden><button class="link" onclick="home()">← 返回词汇发现</button>').replace('从真实阅读文章中筛选词汇，查看它出现在哪些文章、哪些年份，以及原文语境。','在原版全部词汇中自选条件。这里使用原版词性与英国英语对比数据，计数可能与候选表不同。')
out=out.replace('</script></html>','\nconst entries='+json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')+';\n'+js+'\n</script></html>')
out=out.replace("const report=document.createElement('pre');","document.getElementById('legacy').hidden=false;const report=document.createElement('pre');")
out=out.replace("$('reason').textContent='筛选条件", """const related=unit()==='form'?[...new Set(rows.lemma.filter(x=>x[1]===p&&x[6].some(id=>ids.includes(id))).map(x=>x[0]))]:[t];
 $('info').append(document.createElement('br'),'基本形式　'+(related.join(' / ')||'未对齐，无法确认')+'　·　出现年份　'+counts(ids,o=>docs[o[0]][0]).map(x=>x[0]).sort().join('、'));
 $('reason').textContent='筛选条件""")
out=out.replace('<div id="refinfo"></div>','<details><summary>查看英国英语对比依据</summary><div id="refinfo"></div></details>')
Path('../高考英语阅读词汇筛选工具.html').write_text(out,'utf8')
