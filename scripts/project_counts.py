"""Extract only unordered count cells and BNC comparisons from the original local page."""
import sys,json,csv,collections
from pathlib import Path

folder,out=map(Path,sys.argv[1:])
text=(folder/'source/base.html').read_text('utf8')
rows=json.loads(text.split('const {docs,occ,rows}=')[1].splitlines()[0].rstrip(';'))['rows']
rates=[[r[0],r[1],*r[7:]] for r in rows['lemma']]
assert all(len(a)<=4 and all(v is None or (len(v)==6 and all(i is None or isinstance(i,(float,int)) for i in v[1:])) for v in a[2:]) for a in rates)
(out/'data/bnc/v05').mkdir(parents=True,exist_ok=True)
(out/'data/bnc/v05/ratios.json').write_text(json.dumps(sorted(rates),allow_nan=False),encoding='utf8')
def read(name):
    with (folder/'data'/name).open(encoding='utf-8-sig',newline='') as f:
        yield from csv.DictReader(f)
links=sorted(read('form_lemma_map.csv'),key=lambda r:tuple(r[k] for k in ['form','lemma','pos','alternate_lemma']))
ids={r['mapping_id']:'M%05d'%(i+1) for i,r in enumerate(links)}
counts=collections.Counter((ids[r['mapping_id']],int(r['article_id']),r['original']) for r in read('contexts.csv'))
assert sum(counts.values())==32618
with (out/'data/core/v05/article_counts.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f)
    w.writerow(['mapping_id','article_id','surface','freq'])
    for k,v in sorted(counts.items()):
        w.writerow([*k,v])
