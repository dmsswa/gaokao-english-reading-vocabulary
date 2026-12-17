from pathlib import Path
import sys,hashlib,platform,importlib.metadata as md,subprocess
import pandas as pd,numpy as np
O=Path(__file__).resolve().parent
def read(n):return pd.read_csv(O/(n+'.csv'),keep_default_na=False)
def save(d,n):d.to_csv(O/(n+'.csv'),encoding='utf-8-sig',index=False)
v=read('candidate_types');m=read('gaokao_bnc_coca_family_profile')
c=read('candidate_contexts')
r=read('masc_reference_manifest');z=read('coverage_comparison')
assert z.freq.sum()==31520 and z.ref_freq.sum()==278097 and len(z)==22619
assert r.included.sum()==1000 and r.loc[r.included,'length'].sum()==278097
for n in ['keywords_log_likelihood','keywords_text_dispersion']:
 t=read(n)
 assert len(t)==761 and t.KEYNESS.min()<0
 assert set(t.WORD)==set(v.loc[v.official,'word'])
 assert np.max(abs(t['LOG-RATIO']-v.set_index('word').loc[t.WORD,'log_ratio'].values))<.000051
 print(n,len(t),sum(t.KEYNESS>0),sum(t.KEYNESS<0),sum(t.KEYNESS==0))
a=v[v.selected];assert len(a)==278 and a.stable.sum()==38
assert all((v.train_freq+v.hold_freq)==v.freq) and all((v.train_docs+v.hold_docs)==v.docs)
assert np.allclose(v.hold_pm,v.hold_freq*1e6/9969)
assert np.allclose(v.target_rate,v.docs/118) and np.allclose(v.ref_rate,v.ref_docs/1000)
for file,ref in [('by_year',False),('by_passage_slot',False),('by_paper_category',False),('genre_sensitivity_check',True)]:
 tab=read(file).groupby('word')[['freq','docs','tokens','documents']].sum().loc[v.word]
 for k in ['freq','docs']:assert (tab[k].values==v[('ref_' if ref else '')+k].values).all()
 assert (tab.tokens==(278097 if ref else 31520)).all() and (tab.documents==(1000 if ref else 118)).all()
 print(file,'PASS')
for k,l in [('freq',c.groupby('word').size()),('docs',c.groupby('word').filename.nunique()),('years',c.groupby('word').year.nunique())]:
 assert (l.loc[v.word].values==v[k]).all()
assert m.lemma_audit_occurrence_count.sum()==22
assert np.all(m.groupby('word').occurrence_count.sum().loc[v.word].values==v.freq)
assert not a[['DP','JUILLAND_D','context']].eq('').any().any()
save(a,'candidates_278')
save(a[a.stable],'stable_forms')
save(a[a.new_form_link],'new_vs_v04')
prior=m[m.prior]
m0=prior.groupby(['lemma','pos_coarse'],as_index=False).agg(v04_freq=('出现次数','first'),v04_articles=('文章覆盖数','first'),v04_years=('年份覆盖数','first'),forms=('word',lambda x:'|'.join(sorted(set(x)))),any_selected=('selected','any'),any_ambiguous=('ambiguous','any'),any_stable=('stable','any'),max_LL=('LL','max'),max_TD=('TD','max'))
assert len(m0)==304
save(m0,'v04_304_summary')
print('old links',m0.any_selected.sum(),'not linked',sum(~m0.any_selected),'all nonpositive',sum((m0.max_LL<=0)&(m0.max_TD<=0)))
print('candidate mapping rows',len(read('candidates_complete')),'contexts',c.word.isin(a.word).sum())
print('genre loss',sum(a.min_drop_genre<3.84),'hold out',sum(a.repeat))
print('fisher & stable',a.word[(a.q_fisher<.05)&a.stable&a.cover_hit].tolist())
print('stable 2k3k',read('candidate_words_2k_3k').query('stable').word.unique())
print('all checks passed')
with open(O/'run_environment.txt','w',encoding='utf8') as f:
 print(platform.platform(),sys.version,platform.architecture(),sep='\n',file=f)
 for p in ['kitconc','spacy','en_core_web_sm','scipy','numpy','pandas','openpyxl']:print(p,md.version(p),file=f)
 print('Kitconc: PyPI wheel kitconc-4.1.1-py3-none-any.whl (local cache); dependencies: isolated copy of pinned Python 3.12 Windows packages from preceding pilot; model: explosion/spacy-models 3.8.0.',file=f)
 for p in Path('work').glob('*'):
  if p.is_file():print(p.name,p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest(),file=f)
 print(subprocess.check_output([sys.executable,'-m','pip','check'],text=True),file=f)
 for d in sorted(md.distributions(),key=lambda d:d.name.lower()):print(d.name+'=='+d.version,file=f)
