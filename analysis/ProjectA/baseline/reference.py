from pathlib import Path
import spacy,re,zipfile,pandas as pd,sys,importlib.metadata as md
from collections import Counter
O=Path(__file__).resolve().parent
T=Path(sys.argv[1])
sys.path.insert(0,str(T))
from build_target_export import mask_cjk_parentheticals,TOKEN_RE
assert spacy.__version__=='3.8.11' and md.version('en_core_web_sm')=='3.8.0'
nlp=spacy.load('en_core_web_sm',disable=['ner','lemmatizer'])
z=zipfile.ZipFile('work/masc_500k_texts.zip')
genres='blog email essays fiction govt-docs journal letters newspaper:newswire non-fiction technical travel-guides ficlets'.split()
sources=[];segments=[];exclude=[]
out=Path('work/masc');out.mkdir(exist_ok=True)
for name in sorted(z.namelist()):
 if not name.endswith('.txt') or name.split('/')[-2] not in genres:continue
 g=name.split('/')[-2]
 raw=z.read(name).decode('utf8')
 text=mask_cjk_parentheticals(raw).translate(str.maketrans("‘’“”","''\"\""))
 text=re.sub('[•◆★●◇■▲※☆▶♦▪○□→✓✔✦\ufeff]',' ',text)
 # Preserve source offsets and mask mail envelope fields before tokenisation.
 if g=='email':text=re.sub(r'(?im)^[ \t]*(?:[\w-]+:|[\w-]+=)[^\r\n]*',lambda m:' '*len(m[0]),text)
 assert len(text)==len(raw)
 doc=nlp(text)
 tokens=[];ends=set();prev=None;counts=Counter()
 for m in TOKEN_RE.finditer(text):
  a,b=m.span();s=doc.char_span(a,b,alignment_mode='strict')
  status='slash' if '/' in m[0] else 'partial_token' if s is None else 'multi_token_span' if len(s)!=1 else 'exact'
  counts[status]+=1
  if status!='exact':
   exclude.append([name,g,a,b,m[0],status]);continue
  t=s[0];assert t.text==m[0] and t.tag_
  sid=t.sent.start
  if prev!=sid:ends.add(len(tokens))
  prev=sid;tokens.append((t.text+'/'+t.tag_,a,b))
 n=len(tokens);ends.add(n);i=k=0
 while i<n:
  count=max((n-i+359)//360,round((n-i)/282.5))
  if count==1:j=n
  else:
   lo=max(i+180,n-(count-1)*360);hi=min(i+360,n-(count-1)*180)
   j=min(range(lo,hi+1),key=lambda x:(x not in ends,abs(x-i-(n-i)/count)))
  k+=1;keep=j-i>=180
  f=f's{len(segments):04d}.txt'
  dest=out if keep else Path('work/short')
  dest.mkdir(exist_ok=True)
  (dest/f).write_text(''.join(tokens[h][0]+('\n' if h+1 in ends else ' ') for h in range(i,j)).strip(),encoding='utf8')
  segments.append([f,g,name,k,i,j,j-i,tokens[i][1],tokens[j-1][2],j not in ends,keep])
  i=j
 sources.append([name,g,counts.total(),n,counts['multi_token_span'],counts['partial_token'],counts['slash'],k if n>=180 else 0,n<180])
def save(rows,cols,f):
 d=pd.DataFrame(rows,columns=cols.split());d.to_csv(O/(f+'.csv'),index=False,encoding='utf-8-sig');return d
a=save(sources,'source genre regex exact multi partial slash kept_segments excluded','masc_sources')
b=save(segments,'file genre source seq start end length char_start char_end mid_sentence_end included','masc_reference_manifest')
save(exclude,'source genre start end form reason','masc_exclusions')
a['kept_tokens']=a.exact*(~a.excluded)
h=a.groupby('genre').agg(files=('source','size'),excluded_sources=('excluded','sum'),raw_words=('regex','sum'),exact=('exact','sum'),multi=('multi','sum'),partial=('partial','sum'),slash=('slash','sum'),segments=('kept_segments','sum'),tokens=('kept_tokens','sum'))
print(h.to_string(),h.sum(),b[b.included].length.describe(),a.exact.sum()/a.regex.sum())
h.to_csv(O/'genre_summary.csv',encoding='utf-8-sig')
assert len(h)==12 and .85<a.exact.sum()/a.regex.sum()<=1 and len(list(out.glob('*.txt')))==sum(b.included)

