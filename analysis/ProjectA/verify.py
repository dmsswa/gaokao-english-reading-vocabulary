from pathlib import Path
import pandas as pd, numpy as np, platform, importlib.metadata as md
P=Path(__file__).resolve().parent
def read(n):return pd.read_csv(P/(n+'.csv'),keep_default_na=False)
print(platform.python_version(),platform.platform())
for name in ['spacy','en_core_web_sm','kitconc','scipy','pandas','numpy']:print(name,md.version(name))
v=read('all_lemma_pos').set_index('word');x=read('version_all')
assert x.occurrence_id.nunique()==len(x)==33495
assert (x.changes!='').sum()==22 and (x.changes=='lemma').sum()==22
assert len(read('version_review'))==22
print('version rows',len(x),'changed lemma 22, other differences 0')
for t in ['keywords_log_likelihood','keywords_text_dispersion']:
 d=read(t).set_index('WORD')
 assert len(d)==763 and d.KEYNESS.min()<0
 assert set(d.index)==set(v[v.official].index)
 for col,k in zip(['FREQUENCY','REF_FREQUENCY','RANGE','REF_RANGE'],['freq','ref_freq','docs','ref_docs']):
  assert (d[col].values==v.loc[d.index,k].values).all()
 print(t,len(d),'positive',sum(d.KEYNESS>0),'negative',sum(d.KEYNESS<0))
for f in ['by_year','by_paper_category','by_passage_slot','genre_sensitivity_check']:
 g=read(f).groupby('word').sum(numeric_only=True).loc[v.index]
 ref=f.startswith('genre')
 for k in ['freq','docs']:assert (g[k]==v[('ref_' if ref else '')+k]).all()
 assert (g.tokens==(278097 if ref else 31520)).all() and (g.documents==(1000 if ref else 118)).all()
 print(f,'group totals passed')
assert np.allclose(v.freq,v.train_freq+v.hold_freq) and np.allclose(v.docs,v.train_docs+v.hold_docs)
assert np.allclose(v.ref_rate,v.ref_docs/1000) and np.allclose(v.target_rate,v.docs/118)
assert v.selected.sum()==286 and len(v)==4773 and (v.content&v.selected).sum()==238
assert v.new.sum()==55 and (v.new&v.stable).sum()==13 and sum(v.new&v.in23)==3
assert read('version_impact').query('selection_change').key.tolist()==['hop__verb']
assert len(read('new_contexts'))==v.freq[v.new].sum()==2409
assert (read('new_contexts').groupby('key').passage_id.nunique().loc[v[v.new].index]==v.docs[v.new]).all()
assert not v[v.new].context.eq('').any()
print('all totals and joins verified')
