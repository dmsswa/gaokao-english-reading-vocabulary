"""Build v0.5 from the existing v0.4 snapshot and saved analytical tables."""
from pathlib import Path
import csv,json,re,io,zipfile,hashlib,sys,collections as co,openpyxl,math
from urllib.request import urlopen
S=Path(__file__).resolve().parent
O=S.parent;D=O/'data'
cache=Path(sys.argv[1]) if len(sys.argv)>1 else S/'cache'
cache.mkdir(parents=True,exist_ok=True)
def resource(name,url,sha):
 p=cache/name
 if not p.exists():
  b=urlopen(url,timeout=60).read()
  assert hashlib.sha256(b).hexdigest()==sha
  p.write_bytes(b)
 assert hashlib.sha256(p.read_bytes()).hexdigest()==sha
 return p
bn=resource('list.xlsx','https://www.eapfoundation.com/vocab/general/bnccoca/download/xlsx/index.php','ffa12ecc6109c5ea4ecc1b80d9202c6e39b03feee55edc405b347135768bdcfe')
cj=resource('cefr.zip','https://www.cefr-j.org/data/CEFRJ_wordlist_ver1.6.zip','c837d2c00ab8954ed8db48e79afd8ef37099570295fec36950dbf9322303a37a')
def load(n):
 with (D/(n+'.csv')).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def save(n,h,rows):
 with (D/(n+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(h.split());w.writerows(rows)
def js(x):return json.dumps(x,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
def unique(xs):return list(dict.fromkeys(x for x in xs if x!='' and x!=None))
def join(xs):return ' | '.join(map(str,unique(xs)))
def norm(x):return str(x).lower().strip().replace('’',"'")
base=(S/'base.html').read_text('utf8')
data=json.loads(base.split('const {docs,occ,rows}=',1)[1].splitlines()[0].rstrip(';'))
docs,occ,rows=[data[k] for k in ('docs','occ','rows')]
def info(ids):
 ps=sorted({occ[i][0] for i in ids})
 ys=sorted({docs[str(p)][0] for p in ps})
 return [len(ids),len(ps),len(ys),join(ys),join(ps)]
# Independent word-family lookup. Never use a guessed stem to fill in missing forms.
families=co.defaultdict(set);bands=co.Counter()
for band,head,forms,_ in list(openpyxl.load_workbook(bn,read_only=True,data_only=True).active.values)[1:]:
 k=int(band[:-1]);bands[k]+=1
 for w in [head]+re.findall(r'([^,()]+?)\s*\(\d+\)',forms or ''):families[norm(w)].add((k,norm(head)))
assert set(bands)==set(range(1,26))
with zipfile.ZipFile(cj) as z:
 sheet=list(openpyxl.load_workbook(io.BytesIO(z.read(z.namelist()[0])),read_only=True,data_only=True)['ALL_sep'].values)
pos={'noun':['NOUN'],'verb':['VERB'],'adjective':['ADJ'],'adverb':['ADV'],'number':['NUM'],'conjunction':['CCONJ','SCONJ'],'pronoun':['PRON'],'preposition':['ADP'],'determiner':['DET'],'interjection':['INTJ'],'modal auxiliary':['AUX'],'infinitive-to':['PART'],'be-verb':['AUX','VERB'],'do-verb':['VERB','AUX'],'have-verb':['VERB','AUX']}
ce=co.defaultdict(list)
for j,(head,p,l,c1,c2,t) in enumerate(sheet[1:],2):
 assert l in ('A1','A2','B1','B2')
 for tag in pos[p]:ce[norm(head),tag].append([l,c1 or '',c2 or '',t or '',head,p,j])
assert len(sheet)==7989
vmap={r['key']:r for r in load('version_impact')}
fmap={r['word']:r for r in load('coverage_comparison')}
oldsample={r['word']:r for r in load('form_signals')}
changes={(int(r['passage_id']),int(r['char_start'])):r['new_lemma'] for r in load('version_diff')}
def signals(mode,x):
 w,p=x[:2]
 if p=='UNALIGNED':return []
 if mode=='lemma':
  r=vmap[w+'__'+p.lower()]
  assert int(r['old_freq'])==x[2] and int(r['old_docs'])==x[3]
  f,d,ll,td=[float(r[k]) for k in ['old_freq','old_docs','old_LL','old_TD']]
  hit=r['new_hit']=='True'
 else:
  r=fmap[w];f,d,ll,td=[float(r[k]) for k in ['freq','docs','LL','TD']]
  hit=oldsample[w]['selected']=='True'
 g,h=int(r['ref_freq']),int(r['ref_docs'])
 return [int(f),int(d),g,h,round(ll,6),round(td,6),int(hit),round(1e6*f/31520,4),round(1e6*g/278097,4),round(math.log2(f/31520*278097/(g or .5)),5)]
index={};group=co.defaultdict(list)
for mode in rows:
 for j,r in enumerate(rows[mode]):
  for i in r[6]:index[mode,i]=j
for i,o in enumerate(occ):
 fj=index['form',i];lj=index.get(('lemma',i),-1)
 group[lj,fj,changes.get(tuple(o[:2]),'')].append(i)
L=[];related=co.defaultdict(list);keys={};tally=co.defaultdict(set);byart=co.defaultdict(set);bytopic=co.defaultdict(set)
topics={};dictionary=[];bnlist=[];celist=[];links=[];unions=co.defaultdict(set)
for idx,((lj,fj,alt),ids) in enumerate(group.items()):
 f,p=rows['form'][fj][:2];l=rows['lemma'][lj][0] if lj>=0 else ''
 assert all(occ[i][-1].lower()==f for i in ids)
 assert lj<0 or rows['lemma'][lj][1]==p
 for i in ids:keys[i]=idx
 for mode,j in [('form',fj),('lemma',lj)]:
  if j>=0:related[mode,j].append(idx)
 b=sorted(families[f]);c=ce[l,p];source='lemma'
 if f!=l and (not c or any(r[5] in ('be-verb','do-verb','have-verb','modal auxiliary') for r in ce[f,p])):
  if ce[f,p]:c=ce[f,p];source='form'
 if alt and alt!=l and ce[alt,p]!=c:
  # retain both readings for review, do not infer a unique topic from disputed analyses
  c=[];source='review'
 if not c and not alt:source=''
 if l=='clothe' and p=='NOUN' and f=='clothes':c=ce[f,p];source='form'
 note='版本异读 '+l+' / '+alt if alt else '旧词元标注待核，实见 clothes' if l=='clothe' and p=='NOUN' else '原文为 according to' if f=='according' and l=='accord' else ''
 cid=f'M{idx+1:05d}'
 stats=info(ids)
 formnames=join(occ[i][-1] for i in ids)
 pre=[cid,f,l,p]
 for k,h in b or [('', '')]:bnlist.append(pre+[h,k,'head' if f==h else 'member' if h else '',len(b),*stats])
 for v in c or [['']*7]:celist.append(pre+[source,*v,len(c),note,*stats])
 for e in c:
  for field,label,parent in [('Coreinventory1',e[1],''),('Coreinventory2',e[2],e[1]),('Threshold',e[3],'')]:
   if not label:continue
   key=(field,label,parent)
   if key not in topics:topics[key]=len(topics)
   ti=topics[key]
   tally[ti].update(ids);bytopic[ti,lj].update(ids)
   for i in ids:byart[occ[i][0],ti].add(i)
 links.append(pre+[formnames,alt,source,note,*stats])
 L.append([f,l,b,c,note,ids])
def topicids(c):
 return unique(topics[k] for e in c for k in [('Coreinventory1',e[1],''),('Coreinventory2',e[2],e[1]),('Threshold',e[3],'')] if k[1])
for item in L:item.append(topicids(item[3]))
statshead='freq docs years year_list article_ids'
prefix='mapping_id form lemma pos '
save('form_lemma_map',prefix+'original_forms alternate_lemma cefr_source note '+statshead,links)
save('family_match',prefix+'head band_K relation matches '+statshead,bnlist)
save('cefrj_match',prefix+'source CEFR Coreinventory1 Coreinventory2 Threshold headword cefr_pos sheet_row matches note '+statshead,celist)
def context():
 for i,(pid,a,b,u,v,f) in enumerate(occ):
  y,paper,slot,text=docs[str(pid)]
  assert text[a:b]==f
  j=keys[i]
  yield [i,*links[j][:4],f,y,pid,paper,slot,a,b,text[u:a]+'【'+f+'】'+text[b:v]]
save('contexts','index '+prefix+'original year article_id paper slot start end sentence',context())
T=list(topics)
meta={int(r['passage_id']):r for r in load('target_manifest')}
def topicrow(t,ids):
 return [t,*T[t],len({index['lemma',i] for i in ids}),*info(ids)]
th='topic_id field label parent '
save('topic_summary',th+'entries '+statshead,[topicrow(t,ids) for t,ids in tally.items()])
save('article_topics','article_id year category slot '+th+'entries occurrences terms',([p,docs[str(p)][0],*docs[str(p)][1:3],t,*T[t],len({index['lemma',i] for i in ids}),len(ids),join(sorted({L[keys[i]][1] for i in ids}))] for (p,t),ids in sorted(byart.items())))
save('topic_words',th+'lemma pos form_list CEFR prior_signal '+statshead,([t,*T[t],*rows['lemma'][lj][:2],join(sorted({L[keys[i]][0] for i in ids})),join(e[0] for j in related['lemma',lj] for e in L[j][3] if t in topicids([e])),signals('lemma',rows['lemma'][lj])[6],*info(ids)] for (t,lj),ids in sorted(bytopic.items())))
names='sample_freq sample_docs masc_freq masc_docs LL TD prior_signal target_pm masc_pm log_ratio'
extra={}
for mode,rr in rows.items():
 arr=[];full=[]
 for j,r in enumerate(rr):
  w,p,f,d,y,m,ids=r[:7]
  k=related[mode,j];z=[L[a] for a in k];s=signals(mode,r)
  arr.append([k,s])
  ff=[b for x in z for b in x[2]];cc=[e for x in z for e in x[3]]
  _,nd,ny,yl,pl=info(ids)
  assert f==len(ids) and nd==d and ny==y
  full.append([mode,w,p,join(x[1] for x in z),join(occ[i][-1] for i in ids),f,d,y,yl,pl,join(links[a][0] for a in k),join(h+'@'+str(b)+'K' for b,h in ff),join(e[0] for e in cc),*[join(e[n] for e in cc) for n in (1,2,3)],join(x[4] for x in z),*(s or ['']*10),ids[0],docs[str(occ[ids[0]][0])][3][occ[ids[0]][3]:occ[ids[0]][4]]])
 extra[mode]=arr
 save('vocabulary_'+mode,'unit word pos lemma original_forms '+statshead+' mappings families CEFR Coreinventory1 Coreinventory2 Threshold note '+names+' example_index example_sentence',full)
 print(mode,len(rr),'BNC',sum(bool(x[11]) for x in full),'CEFR',sum(bool(x[12]) for x in full),'theme',sum(any(x[13:16]) for x in full),'signals',sum(x[23]==1 for x in full),'both levels',sum(bool(x[11] and x[12]) for x in full))
print('bands',dict(bands),'links',len(L),'topics',co.Counter(t[0] for t in T),'article links',len(byart),'docs',len({p for p,t in byart}),'tokens',len(set.union(*tally.values())))
summ=[]
for kind,levels in [('BNC/COCA',list(range(1,26))+['1-3','4-9','10-25','unmatched']),('CEFR-J',['A1','A2','B1','B2','unmatched'])]:
 for level in levels:
  for mode in rows:
   ids=set();entries=0
   for j,r in enumerate(rows[mode]):
    groups=[L[h] for h in related[mode,j]]
    def marks(g):return {b[0] for b in g[2 if kind=='BNC/COCA' else 3]}
    def ok(g):
     if level=='unmatched':return not any(marks(x) for x in groups)
     if '-' in str(level):
      a,b=map(int,level.split('-'));return any(a<=x<=b for x in marks(g))
     return level in marks(g)
    subset=[i for g in groups if ok(g) for i in g[5]]
    if subset:entries+=1;ids.update(subset)
   summ.append([kind,level,mode,entries,*info(ids)])
save('level_summary','resource level unit entries '+statshead,summ)
payload=js([L,T,extra])
if (S/'extend.js').exists():exec((S/'page.py').read_text('utf8'))
