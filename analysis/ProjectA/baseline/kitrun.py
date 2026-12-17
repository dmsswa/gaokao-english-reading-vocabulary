from pathlib import Path
from kitconc.kit_corpus import Corpus
import tempfile,math
from collections import Counter
from scipy.stats import chi2_contingency
O=Path(__file__).resolve().parent
def score(a,b,n,m):
 if a==n and b==m:return 0.0
 return math.copysign(chi2_contingency([[a,n-a],[b,m-b]],correction=False,lambda_='log-likelihood')[0],a/n-b/m)
def run(test):
 root=Path(tempfile.mkdtemp(dir='work')).resolve()
 def load(name,docs):
  src=root/name
  if test:
   src.mkdir()
   for i,d in enumerate(docs):(src/f'{i}.txt').write_text(d,encoding='utf8')
  else:src=Path('work',name).resolve()
  inp={f.name:[tuple(w.rsplit('/',1)) for w in f.read_text(encoding='utf8').split()] for f in src.glob('*.txt')}
  c=Corpus(root.as_posix()+'/',name+'_'+('test' if test else 'target' if name=='gaokao' else 'reference'),'english')
  c.add_texts(src.as_posix()+'/',tagged=True,verbose=False)
  c.wordlist()
  freq=Counter();ran=Counter()
  assert set(c.textfiles())==set(inp)
  for f,i in zip(c.textfiles(),c.fileids()):
   seq=list(c.tagged_words(i))
   assert seq==inp[f],(f,seq[:3],inp[f][:3])
   w=[x.lower() for x,t in seq];freq.update(w);ran.update(set(w))
  print(name,len(inp),c.tokens(),freq.total(),flush=True)
  assert c.tokens()==freq.total()
  return c,freq,ran,len(inp)
 a,x,r,n=load('gaokao',['Red/JJ birds/NNS fly/VBP','birds/NNS fly/VBP'])
 if not test:
  import subprocess,sys
  assert n==118 and x.total()==31520 and sum(len(f.read_text('utf8').splitlines()) for f in Path('work/gaokao').glob('*.txt'))==1894
  subprocess.run([sys.executable,str(O/'reference.py'),sys.argv[2]],check=True)
 b,y,s,m=load('masc',['birds/NNS sing/VBP','cats/NNS sleep/VBP','dogs/NNS sleep/VBP'])
 disp=a.wordlist(dispersion=True,min_freq=1 if test else 3,min_range=1 if test else 5).df
 print(disp.head(),flush=True)
 assert {'DP','JUILLAND_D','RANGE'}<=set(disp)
 if not test:disp.to_csv(O/'candidate_dispersion_profile.csv',index=False,encoding='utf-8-sig')
 for measure in ['text-dispersion','log-likelihood']:
  df=a.keywords(measure=measure,ref_corpus=b.corpus_name,effect='log-ratio',min_freq=1 if test else 3,min_range=1 if test else 5).df
  print(df.head(4),len(df),flush=True)
  for _,d in df.iterrows():
   w=d.WORD
   assert (d.FREQUENCY,d.REF_FREQUENCY,d.RANGE,d.REF_RANGE)==(x[w],y[w],r[w],s[w])
   g=score(r[w],s[w],n,m) if measure.startswith('text') else score(x[w],y[w],x.total(),y.total())
   assert abs(g-d.KEYNESS)<.00501 and abs(math.log2((x[w] or .5)/x.total()*y.total()/(y[w] or .5))-d['LOG-RATIO'])<.000051
  if not test:df.to_csv(O/('keywords_'+measure.replace('-','_')+'.csv'),index=False,encoding='utf-8-sig')
if __name__=='__main__':
 import sys
 run('full' not in sys.argv)


