from pathlib import Path
import csv,zipfile,re,spacy,gzip,sys
from collections import defaultdict,Counter
from gaokao_upgrade_v0_3_1 import coarse_pos
O=Path(__file__).resolve().parent
B=O/'baseline'
sys.path.insert(0,str(O/'input'))
from build_target_export import mask_cjk_parentheticals,TOKEN_RE
z=zipfile.ZipFile(B/'masc_500k_texts.zip')
sources=defaultdict(list)
for r in csv.DictReader(open(B/'masc_reference_manifest.csv',encoding='utf-8-sig')):
 if r['included']=='True':sources[r['source']].append(r)
def texts():
 for name,rows in sources.items():
  raw=z.read(name).decode('utf8')
  text=mask_cjk_parentheticals(raw).translate(str.maketrans("‘’“”","''\"\""))
  text=re.sub('[•◆★●◇■▲※☆▶♦▪○□→✓✔✦\ufeff]',' ',text)
  if rows[0]['genre']=='email':text=re.sub(r'(?im)^[ \t]*(?:[\w-]+:|[\w-]+=)[^\r\n]*',lambda m:' '*len(m[0]),text)
  yield text
nlp=spacy.load('en_core_web_sm')
print(spacy.__version__,nlp.meta['version'],nlp.pipe_names,flush=True)
assert spacy.__version__=='3.8.21'
cnt=Counter()
with gzip.open(O/'masc_lemmas.csv.gz','wt',newline='',encoding='utf8') as out:
 w=csv.writer(out);w.writerow('file word lemma pos penn original_penn start'.split())
 for j,(doc,(name,rows)) in enumerate(zip(nlp.pipe(texts(),batch_size=3),sources.items())):
  tokens=[]
  for m in TOKEN_RE.finditer(doc.text):
   s=doc.char_span(*m.span(),alignment_mode='strict')
   if s is not None and len(s)==1:tokens.append(s[0])
  for r in rows:
   expected=[t.rsplit('/',1) for t in (B/'masc_tagged'/r['file']).read_text('utf8').split()]
   a,b=int(r['char_start']),int(r['char_end'])
   ts=[t for t in tokens if a<=t.idx<b]
   assert [t.text for t in ts]==[x[0] for x in expected],(name,r['file'])
   for t,(_,p) in zip(ts,expected):
    w.writerow([r['file'],t.text.lower(),(t.lemma_ or t.text).lower(),coarse_pos(t.pos_),t.tag_,p,t.idx])
    cnt['tags_changed']+=int(p!=t.tag_)
    cnt['tokens']+=1
  if j%25==0:print(j,cnt,flush=True)
assert cnt['tokens']==278097
print('complete',cnt)
