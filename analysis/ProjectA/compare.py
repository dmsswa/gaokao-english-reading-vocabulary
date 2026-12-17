from pathlib import Path
import pandas as pd,numpy as np
from scipy.stats import chi2_contingency
import math
O=Path(__file__).resolve().parent
def load(f):return pd.read_csv(O/(f+'.csv'),keep_default_na=False)
def save(d,f):d.to_csv(O/(f+'.csv'),index=False,encoding='utf-8-sig')
v=load('all_lemma_pos').set_index('word')
c=load('lemma_contexts')
c['before']=c.old_lemma+'__'+c.pos.str.lower()
r=pd.read_csv(O/'masc_lemmas.csv.gz',keep_default_na=False)
r['key']=r.lemma+'__'+r.pos.str.lower()
x=load('version_diff')
audit=load('lemma_audit_22')
x=x.merge(audit[['occurrence_id','new_lemma_3_8_21_rule_patch','context_review','sentence_text']],on='occurrence_id',validate='one_to_one')
assert (x.new_lemma==x.new_lemma_3_8_21_rule_patch).all() and len(x)==22
save(x,'version_review')
def score(a,b,n,m):
 if a+b in [0,n+m]: return 0.
 return math.copysign(chi2_contingency([[a,n-a],[b,m-b]],correction=False,lambda_='log-likelihood')[0],a/n-b/m)
tab=pd.DataFrame(index=sorted(set(c.key)|set(c.before)))
tab.index.name='key'
for frame,k,col,name in [(c,'before','passage_id','old'),(c,'key','passage_id','new'),(r,'key','file','ref')]:
 t=frame.groupby(k)[col]
 tab[name+'_freq']=t.size().reindex(tab.index,fill_value=0)
 tab[name+'_docs']=t.nunique().reindex(tab.index,fill_value=0)
for name in ['old','new']:
 tab[name+'_LL']=[score(f,g,31520,278097) for f,g in zip(tab[name+'_freq'],tab.ref_freq)]
 tab[name+'_TD']=[score(f,g,118,1000) for f,g in zip(tab[name+'_docs'],tab.ref_docs)]
 tab[name+'_hit']=(tab[name+'_docs']>=5)&((tab[name+'_LL']>=3.84)|(tab[name+'_TD']>=3.84))
assert np.allclose(tab.loc[v.index,'new_LL'],v.LL,atol=1e-6)
assert np.allclose(tab.loc[v.index,'new_TD'],v.TD,atol=1e-6)
assert (tab.loc[v.index,'new_hit']==v.selected).all()
old=load('input/v0.4_wordlist')
old['key']=old.单词+'__'+old.词性代码.str.lower()
old=old.set_index('key')
assert (tab.loc[old.index,'old_freq']==old.出现次数).all() and (tab.loc[old.index,'old_docs']==old.文章覆盖数).all()
base=load('baseline/history304')
tab['v04']=tab.index.isin(base.单词+'__'+base.词性代码.str.lower())
tab['delta']=tab.new_freq-tab.old_freq
tab['selection_change']=tab.old_hit!=tab.new_hit
save(tab.reset_index(),'version_impact')
save(tab[tab.delta!=0].reset_index(),'affected_before_after')
save(tab[tab.v04].reset_index(),'v04_links')
print('verified old, new, changes',len(old),len(v),sum(tab.delta!=0))
print(tab[tab.selection_change].to_string())
print(tab[tab.delta!=0].round(2).to_string())
new=v[v.new].copy()
new['priority']=np.select([new.verified_cross,new.stable,new.repeat],['双项校正且稳定','稳定','留出复现'],'探索')
new['family']=new.band.where(new.band!='review','归属待核')
new['display']=new.lemma+' / '+new.pos
new['target']=new.docs.astype(str)+'/118'
new['reference']=new.ref_docs.astype(str)+'/1000'
new['holdout']=new.hold_docs.astype(str)+'/37'
new['notice']=np.where(new.focused,'少数文章集中，需核语境','')
cols='display priority family forms freq target reference diff_pp LL TD q_LL q_fisher years holdout hold_years why_old_missed notice filename context'.split()
d=new[cols].copy()
d.columns='词元及词性 证据 词族等级 实见词形及次数 高考次数 高考覆盖 参考覆盖 覆盖差百分点 词频LL 覆盖TD 频率校正q 覆盖校正q 出现年份数 留出覆盖 留出年份数 旧表遗漏原因 复核提示 例句来源 原文窗口'.split()
save(d,'新增候选速查')
save(c[c.key.isin(new.index)],'new_contexts')
print('new contexts',sum(c.key.isin(new.index)))
print('holdout and stable new',new.priority.value_counts())
print('verified')
