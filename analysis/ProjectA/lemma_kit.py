from pathlib import Path
import pandas as pd,numpy as np,tempfile,sys
from collections import Counter
from kitconc.kit_corpus import Corpus
O=Path(__file__).resolve().parent
B=O/'baseline'
def read(n,root=O):return pd.read_csv(root/(n+'.csv'),keep_default_na=False)
def save(df,n):df.to_csv(O/(n+'.csv'),index=False,encoding='utf-8-sig')
def getdata():
 x=read('version_all')
 x=x[(x.quality_status=='unverified')&(x.new_alignment_status=='exact_single_token')].sort_values(['passage_id','char_start']).reset_index(drop=True)
 c=read('candidate_contexts',B).sort_values(['passage_id','raw_start']).reset_index(drop=True)
 assert len(c)==len(x)==31520 and (c.word==x.surface.str.lower()).all() and (c.pos_fine==x.new_pos_fine).all()
 c['occurrence_id']=x.occurrence_id;c['lemma']=x.new_lemma;c['old_lemma']=x.old_lemma;c['pos']=x.new_pos_coarse
 c['changed']=c.lemma!=c.old_lemma
 y=pd.read_csv(O/'masc_lemmas.csv.gz',keep_default_na=False)
 assert len(y)==278097
 for df in [c,y]:
  df['key']=df.lemma+'__'+df.pos.str.lower()
  assert not df.key.str.contains(r'[\s/]').any()
 return c,y
if __name__=='__main__':
 c,y=getdata()
 save(c,'lemma_contexts')
 # Encode lemma/POS as an alphabetic identifier; restore keys after Kitconc.
 from itertools import product
 codes=map(''.join,product('abcdefghijklmnopqrstuvwxyz',repeat=4))
 enc=dict(zip(sorted(set(c.key)|set(y.key)),codes));dec={v:k for k,v in enc.items()}
 assert len(enc)==len(set(c.key)|set(y.key))
 for t in [c,y]:t['key']=t.key.map(enc)
 with tempfile.TemporaryDirectory() as tmp:
  root=Path(tmp)
  def load(df,name,col):
   src=root/('in'+name);src.mkdir()
   for f,d in df.groupby(col,sort=False):
    (src/f).write_text(' '.join(d.key+'/'+d.pos),encoding='utf8')
   corpus=Corpus(root.as_posix()+'/',name,'english')
   corpus.add_texts(src.as_posix()+'/',tagged=True,verbose=False)
   corpus.wordlist()
   assert corpus.tokens()==len(df)
   print(name,corpus.tokens(),len(list(corpus.textfiles())),flush=True)
   return corpus
  a=load(c,'examlemma','filename');b=load(y,'reflemma','file')
  df=a.wordlist(dispersion=True,min_freq=1,min_range=1).df
  df['WORD']=df.WORD.map(dec);save(df,'dispersion_all')
  for measure in ('log-likelihood','text-dispersion'):
   df=a.keywords(measure=measure,ref_corpus=b.corpus_name,effect='log-ratio',min_freq=3,min_range=5).df
   df["WORD"]=df.WORD.map(dec);assert len(df)>0 and not df.WORD.isna().any();print(measure,len(df),df.head(4))
   save(df,'keywords_'+measure.replace('-','_'))


