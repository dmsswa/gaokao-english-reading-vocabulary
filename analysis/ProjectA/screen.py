from pathlib import Path
from collections import Counter, defaultdict
import numpy as np,pandas as pd,openpyxl,re,sys
from scipy.special import xlogy
from scipy.stats import chi2,false_discovery_control,fisher_exact
from functools import lru_cache
O=Path(__file__).resolve().parent;T=O/'input'
sys.path.insert(0,str(T))
from build_target_export import TOKEN_RE,mask_cjk_parentheticals
def read(f,p=O):return pd.read_csv(p/(f+'.csv'),keep_default_na=False)
def save(d,name):d.to_csv(O/(name+'.csv'),index=False,encoding='utf-8-sig',float_format='%.10g')

base=O/'baseline'
A=read('target_manifest',T);B=read('masc_reference_manifest',base);B=B[B.included].reset_index(drop=True)
C=read('lemma_contexts')
C['surface']=C.word
C['word']=C.key
Yraw=pd.read_csv(O/'masc_lemmas.csv.gz',keep_default_na=False)
Yraw['key']=Yraw.lemma+'__'+Yraw.pos.str.lower()
def counters(frame,col,order):
 groups={f:Counter(g.key) for f,g in frame.groupby(col)}
 return [groups[f] for f in order]
docs=counters(C,'filename',A.filename);ref=counters(Yraw,'file',B.file)
words=sorted(set().union(*docs,*ref));idx={w:i for i,w in enumerate(words)}
def mat(ds):
 x=np.zeros((len(ds),len(words)),dtype=np.int32)
 for i,di in enumerate(ds):
  for w,c in di.items():x[i,idx[w]]=c
 return x
X,Y=mat(docs),mat(ref)
assert X.sum()==31520 and Y.sum()==B.length.sum()
def G(a,b,n,m):
 p=(a+b)/(n+m)
 def cell(c,e):return xlogy(c,c)-xlogy(c,e)
 return 2*(cell(a,n*p)+cell(b,m*p)+cell(n-a,n*(1-p))+cell(m-b,m*(1-p)))*np.sign(a/n-b/m)
def stat(x):
 return x.sum(0),np.count_nonzero(x,axis=0),x.sum(),len(x)
f,d,N,n=stat(X);g,h,R,m=stat(Y)
def ratio(a,b):return np.divide(a,b,out=np.full_like(a,np.inf,dtype=float),where=b!=0)
ll=G(f,g,N,R);td=G(d,h,n,m)
@lru_cache(None)
def fisher(a,b):return fisher_exact([[a,n-a],[b,m-b]])[1]
P=np.array([fisher(i,j) for i,j in zip(d,h)])
Q=false_discovery_control
V=pd.DataFrame(dict(word=words,freq=f,ref_freq=g,target_pm=f*1e6/N,ref_pm=g*1e6/R,diff_pm=1e6*(f/N-g/R),LL=ll,log_ratio=np.log2(np.maximum(f,.5)/N*R/np.maximum(g,.5)),docs=d,ref_docs=h,target_docs_total=n,ref_docs_total=m,target_rate=d/n,ref_rate=h/m,diff_pp=100*(d/n-h/m),coverage_ratio=ratio(d/n,h/m),TD=td,p_fisher=P,q_fisher=Q(P),q_LL=Q(chi2.sf(abs(ll),1)),q_TD=Q(chi2.sf(abs(td),1))))
L=read('keywords_log_likelihood');D=read('keywords_text_dispersion')
assert set(L.WORD)==set(D.WORD)
V['official']=V.word.isin(L.WORD)
V['lemma']=V.word.str.split('__').str[0];V['pos']=V.word.str.split('__').str[-1].str.upper()
save(V,'coverage_comparison')
print('union, target, official, dispersion',len(V),sum(f>0),len(L),len(read('dispersion_all')),flush=True)
V=V[V.freq>0].copy().reset_index(drop=True)
X=X[:,f>0];Y=Y[:,f>0]
V=V.join(read('dispersion_all').set_index('WORD')[['DP','JUILLAND_D']],on='word')
assert V.loc[V.official,'DP'].notna().all()
F,U,N,n=stat(X);H,J,_,m=stat(Y);assert R==B.length.sum()
train=A.year.values<=2018
assert (sum(train),X[train].sum(),X[~train].sum())==(81,21551,9969)
for name,mask in [('train',train),('hold',~train)]:
 a,b,c,k=stat(X[mask]);V[name+'_freq']=a;V[name+'_docs']=b;V[name+'_pm']=1e6*a/c;V[name+'_rate']=b/k
 V[name+'_LL']=G(a,H,c,R);V[name+'_TD']=G(b,J,k,m)
 V[name+'_years']=sum(np.any(X[(A.year==y).values]>0,0) for y in set(A.year[mask]))
V['years']=V.train_years+V.hold_years
V['train_pick']=(V.lemma.str.len()>1)&(V.train_docs>=5)&((V.train_LL>=3.84)|(V.train_TD>=3.84))
V['repeat']=V.train_pick&(V.hold_years>=2)&(((V.train_LL>=3.84)&(V.hold_LL>=3.84))|((V.train_TD>=3.84)&(V.hold_TD>=3.84)))
save(V,'year_holdout_check')
print('holdout',sum(V.train_pick),sum(V.repeat),flush=True)



assert np.allclose(V.LL,G(F,H,N,R),atol=1e-6)
for tab,col in [(L,'LL'),(D,'TD')]:
 assert np.max(abs(tab.KEYNESS.values-V.set_index('word').loc[tab.WORD,col].values))<.00501
V['freq_hit']=V.official&(V.LL>=3.84)
V['cover_hit']=V.official&(V.TD>=3.84)
V['selected']=V.freq_hit|V.cover_hit
V['broad']=V.freq_hit&V.cover_hit
V['cross']=V.cover_hit
V['freq_only']=V.freq_hit&~V.cover_hit
V['top_doc_id']=A.passage_id.values[X.argmax(0)]
V['max_share']=X.max(0)/F
V['top2_share']=np.sort(X,axis=0)[-2:].sum(0)/F
V['focused']=(V.LL>=3.84)&(F>=3)&(U<=11)&(V.top2_share>=.5)&(V.DP>=.9)&(V.JUILLAND_D<=.7)
V['low_range_review']=V.focused&~V.official
V['type']=V.apply(lambda r:'|'.join(k for k,v in [('广泛突出型',r.broad),('跨文章突出型',r.cross),('文章集中型',r.focused),('仅词频信号',r.freq_only)] if v),axis=1)
V['context_key']=V.word
example=C.drop_duplicates('word').set_index('word')
V=V.join(example[['filename','context']],on='word')
def groupcheck(s,ref,name):
 out=[];worst=[];low=[];lowf=[]
 for v in sorted(s.unique()):
  mask=s.values==v
  mat=Y if ref else X
  a,b,_,k=stat(mat[mask]);tot=(B.length if ref else A.pretagged_exact_tokens).values[mask].sum()
  if ref:
   ll=G(F,H-a,N,R-tot);td=G(U,J-b,n,m-k)
   gap=U/n-(J-b)/(m-k);fgap=F/N-(H-a)/(R-tot)
  else:
   ll=G(F-a,H,N-tot,R);td=G(U-b,J,n-k,m)
   gap=(U-b)/(n-k)-J/m;fgap=(F-a)/(N-tot)-H/R
  worst.append(np.maximum(ll,td));low.append(gap);lowf.append(fgap)
  out.append(pd.DataFrame(dict(word=V.word,group=v,tokens=tot,documents=k,freq=a,docs=b,pm=a/tot*1e6,rate=b/k,within_diff_pp=100*(U/n-b/k if ref else b/k-J/m),drop_LL=ll,drop_TD=td,drop_diff_pp=100*gap,drop_diff_pm=1e6*fgap)))
 V['min_drop_'+name]=np.min(worst,0)
 V['min_pp_'+name]=np.min(low,0)*100
 V['min_pm_'+name]=np.min(lowf,0)*1e6
 return pd.concat(out)
save(groupcheck(B.genre,True,'genre'),'genre_sensitivity_check')
save(groupcheck(A.year,False,'year'),'by_year')
save(groupcheck(A.category,False,'paper'),'by_paper_category')
save(groupcheck(A.passage_label,False,'slot'),'by_passage_slot')
# Remove the two most prolific articles, tie break by manifest order.
for k in [1,2]:
 ids=np.argsort(-X,axis=0,kind='stable')[:k]
 count=np.take_along_axis(X,ids,0)
 tot=N-A.pretagged_exact_tokens.values[ids].sum(0)
 V[f'drop{k}_LL']=G(F-count.sum(0),H,tot,R)
 V[f'drop{k}_TD']=G(U-(count>0).sum(0),J,n-k,m)
 V[f'drop{k}_ids']=[';'.join(map(str,v)) for v in A.passage_id.values[ids].T]
# Cluster bootstrap for the full official vocabulary, stratification not assumed.
sel=V.official.values
rng=np.random.default_rng(20261216)
def boot(mat,group):
 codes,g=pd.factorize(group);K=len(g)
 w=rng.multinomial(K,np.ones(K)/K,size=2000).astype(float)
 z=np.zeros((K,sel.sum()))
 np.add.at(z,codes,mat[:,sel]>0)
 return (w@z)/(w@np.bincount(codes))[:,None]
bs=boot(X,A.year)-boot(Y,B.source)
V.loc[sel,'lo_pp'],V.loc[sel,'hi_pp']=np.percentile(bs*100,[2.5,97.5],axis=0)
V['stable']=V.selected&V.repeat&(V.lo_pp>0)&(V[['min_drop_'+s for s in ['genre','year','paper','slot']]].min(axis=1)>=3.84)&(V[['drop2_LL','drop2_TD']].max(axis=1)>=3.84)&(((V.q_LL<.05)&V.freq_hit)|((V.q_fisher<.05)&V.cover_hit))
print(V[['selected','broad','cross','freq_only','focused','low_range_review','stable']].sum(),V.word[V.stable].tolist())
# Direct BNC/COCA v2 mappings for every attested surface; never fall back to a guessed head.
old=read('history304',base)
prev=set(old.单词+'__'+old.词性代码.str.lower())
surface=read('candidate_types',base).set_index('word')
family=surface.family_band.to_dict()
original=read('v0.4_wordlist',T)
original['word']=original.单词+'__'+original.词性代码.str.lower()
V=V.join(original.set_index('word')[['出现次数','文章覆盖数','年份覆盖数','BNC每百万词','相对BNC倍数']],on='word')
V['prior']=V.word.isin(prev)
V['content']=V.pos.isin(['NOUN','VERB','ADV','ADJ'])&(V.lemma.str.len()>1)
V['new']=V.selected&V.content&~V.prior
V['version_affected']=V.word.isin(set(C.key[C.changed])|set(C.old_lemma[C.changed]+'__'+C.pos[C.changed].str.lower()))
meta=[]
for key,z in C.groupby('key'):
 forms=Counter(z.surface)
 bands=set(family[w] for w in forms)
 shared=len(bands)==1 and 'unmatched' not in bands and ' | ' not in next(iter(bands))
 band=next(iter(bands)).split('@')[-1] if shared else 'review'
 meta.append([key,' '.join(f'{w}({n})' for w,n in forms.most_common()),' | '.join(sorted(bands)),band,band in ['2k','3k'],any(surface.at[w,'selected'] for w in forms),';'.join(map(str,sorted(z.year.unique()))),';'.join(map(str,z.passage_id.unique()))])
V=V.merge(pd.DataFrame(meta,columns='word forms families band in23 any_surface_hit year_list articles'.split()),on='word',validate='one_to_one')
V['new_by_pooling']=V.new&~V.any_surface_hit
V['verified_cross']=V.stable&V.broad&(V.q_fisher<.05)&(V.q_LL<.05)
V['why_old_missed']=V.apply(lambda r:'已入旧表' if r.prior else '新词元或原表无记录' if pd.isna(r.文章覆盖数) else '篇数不足' if r.文章覆盖数<5 else '旧参考无法比较' if str(r.BNC每百万词) in ('','0') or r.相对BNC倍数=='' else '旧参考频率超过500' if float(r.BNC每百万词)>500 else '相对旧参考低于1.5' if float(r.相对BNC倍数)<1.5 else '其他条件',axis=1)
V=V.sort_values(['verified_cross','stable','repeat','TD'],ascending=False)
save(V,'all_lemma_pos')
a=V[V.selected&V.content]
for name,z in [('all_candidates',V[V.selected]),('content_candidates',a),('new_candidates',a[a.new]),('stable_content',a[a.stable]),('new_stable',a[a.new&a.stable]),('family_2k3k',a[a.in23]),('changed_units',V[V.version_affected]),('pooled_new',a[a.new_by_pooling])]:
 save(z,name);print(name,len(z),flush=True)
print('stable new',a.word[a.new&a.stable].tolist())
print('new23',a.word[a.new&a.in23].tolist())
print('pooled',a.word[a.new_by_pooling].tolist())
print('universe',len(words),'official',len(L),'changed',V[V.version_affected&V.selected].word.tolist())
assert set(C.key)==set(V.word) and sum(V.freq)==31520
assert np.allclose(C.groupby('key').size().loc[V.word].values,V.freq)
assert np.allclose(C.groupby('key').passage_id.nunique().loc[V.word].values,V.docs)
assert np.allclose(C.groupby('key').year.nunique().loc[V.word].values,V.years)
assert np.max(abs(L['LOG-RATIO'].values-V.set_index('word').loc[L.WORD,'log_ratio'].values))<.000051
print('validation passed')

