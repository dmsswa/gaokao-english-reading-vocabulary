"""Descriptive contextual checks. Patterns chosen after viewing results."""
import pandas as pd,zipfile,re
from pathlib import Path
O=Path(__file__).resolve().parent
def read(f):return pd.read_csv(O/f,keep_default_na=False)
c=read('lemma_contexts.csv')
r=read('masc_lemmas.csv.gz')
r['key']=r.lemma+'__'+r.pos.str.lower()
z=zipfile.ZipFile(O/'baseline/masc_500k_texts.zip')
m=read('baseline/masc_reference_manifest.csv').set_index('file')
t={s:z.read(s).decode('utf8') for s in m.source.unique()}
results=[];examples=[]
for key,w in [('number__noun','of'),('show__verb','that'),('year__noun','ago'),('find__verb','that'),('find__verb','in'),('accord__verb','to'),('more__adj','than'),('say__verb','that')]:
 a=c[c.key==key].copy();b=r[r.key==key].copy()
 pat=re.compile(r'^\s+'+w+r'\b',re.I)
 a=a[a.context.map(lambda x:bool(pat.match(x.split('】',1)[1])))]
 b=b[b.apply(lambda x:bool(pat.match(t[m.at[x.file,'source']][x.start+len(x.word):m.at[x.file,'char_end']])),axis=1)]
 A=a.passage_id.nunique();B=b.file.nunique()
 results.append([key,w,len(a),A,a.year.nunique(),a[a.year<=2018].passage_id.nunique(),a[a.year>=2019].passage_id.nunique(),len(b),B,A/118,B/1000,100*(A/118-B/1000)])
 a['next_word']=w;examples.append(a)
p=pd.DataFrame(results,columns='unit next_word freq docs years train_docs hold_docs ref_freq ref_docs share ref_share diff_pp'.split())
print(p.round(4).to_string(index=False))
p.to_csv(O/'patterns.csv',index=False,encoding='utf-8-sig')
pd.concat(examples).to_csv(O/'pattern_contexts.csv',index=False,encoding='utf-8-sig')
