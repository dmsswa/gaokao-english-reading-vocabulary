from pathlib import Path
from collections import Counter, defaultdict
import numpy as np,pandas as pd,openpyxl,re,sys
from scipy.special import xlogy
from scipy.stats import chi2,false_discovery_control,fisher_exact
from functools import lru_cache
O=Path(__file__).resolve().parent;T=Path(sys.argv[1])
sys.path.insert(0,str(T))
from build_target_export import TOKEN_RE,mask_cjk_parentheticals
def read(f,p=O):return pd.read_csv(p/(f+'.csv'),keep_default_na=False)
def save(d,name):d.to_csv(O/(name+'.csv'),index=False,encoding='utf-8-sig',float_format='%.10g')
A=read('target_manifest',T);B=read('masc_reference_manifest');B=B[B.included].reset_index(drop=True)
ex=read('alignment_excluded_audit',T)
save(ex.groupby(['alignment_status','surface']).size().reset_index(name='count'),'excluded_forms')
assert Counter(ex.alignment_status)=={'multi_token_span':663,'partial_token':435}
ctx=[];docs=[]
for r in A.itertuples():
 text=(T/'target_normalized'/r.filename).read_text('utf8')
 raw=(T/'target_raw'/r.filename).read_text('utf8')
 assert ''.join(raw.split()).replace('’',"'").replace('‘',"'")==''.join(text.split())
 chars=lambda s:[i for i,c in enumerate(s) if not c.isspace()]
 ix=dict(zip(chars(text),chars(raw)))
 skip=set(ex[ex.passage_id==r.passage_id].char_start)
 ms=[m for m in TOKEN_RE.finditer(mask_cjk_parentheticals(text)) if m.start() not in skip]
 seq=[(j,*t.rsplit('/',1)) for j,line in enumerate((T/'target_pretagged'/r.filename).read_text('utf8').splitlines(),1) for t in line.split()]
 assert len(ms)==len(seq)==r.pretagged_exact_tokens
 for m,(j,s,p) in zip(ms,seq):
  assert s==m[0],(m[0],s)
  u,v=ix[m.start()],ix[m.end()-1]+1
  ctx.append([s.lower(),raw[u:v],p,r.filename,r.year,r.passage_id,r.category,r.passage_label,j,u,' '.join((raw[max(0,u-90):u]+'【'+raw[u:v]+'】'+raw[v:v+100]).split())])
 docs.append(Counter(s.lower() for j,s,p in seq))
C=pd.DataFrame(ctx,columns='word original pos_fine filename year passage_id category slot line raw_start context'.split())
M=read('surface_lemma_pos_map',T).rename(columns={'surface_lower':'word'})
assert (C.groupby(['word','pos_fine']).size()==M.groupby(['word','pos_fine']).occurrence_count.sum()).all()
a=M.groupby(['word','pos_fine']).apply(lambda x:' | '.join(sorted(set(x.lemma+'/'+x.pos_coarse))),include_groups=False).rename('possible_lemma_pos')
C=C.join(a,on=['word','pos_fine'])
save(C,'candidate_contexts')
ref=[Counter(t.rsplit('/',1)[0].lower() for t in Path('work/masc',f).read_text('utf8').split()) for f in B.file]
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
L=read('keywords_log_likelihood');D=read('keywords_text_dispersion');disp=read('candidate_dispersion_profile')
assert set(L.WORD)==set(D.WORD)
V['official']=V.word.isin(L.WORD)
save(V,'coverage_comparison')
print('union, target, official, dispersion',len(V),sum(f>0),len(L),len(disp),flush=True)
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
V['train_pick']=(V.word.str.len()>1)&(V.train_docs>=5)&((V.train_LL>=3.84)|(V.train_TD>=3.84))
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
families=defaultdict(set)
for band,head,forms,total in list(openpyxl.load_workbook('work/list.xlsx',read_only=True).active.values)[1:]:
 head=str(head).lower().strip();families[head].add((head,band))
 for form in re.findall(r'([^,()]+?)\s*\(\d+\)',forms or ''):families[form.lower().strip()].add((head,band))
fam=pd.DataFrame([(w,head,band,'head' if head==w else 'member' if head else 'unmatched',len(families[w])) for w in V.word for head,band in sorted(families[w] or {('','')})],columns=['word','head','band','relation','family_matches'])
old=read('v0.4_wordlist',T)
base=old[old.词性代码.isin(['NOUN','VERB','ADJ','ADV'])&(old.文章覆盖数>=5)&pd.to_numeric(old.BNC每百万词,errors='coerce').between(1,500)&(pd.to_numeric(old.相对BNC倍数,errors='coerce')>=1.5)]
keys=lambda z:set(zip(z.单词,z.词性代码))
print('old',len(base),base.单词.nunique())
assert keys(base)==keys(read('history304'))
old['prior']=[k in keys(base) for k in zip(old.单词,old.词性代码)]
old['historical73_lemma']=old.单词.isin(read('history73').lemma)
old=old[['单词','词性代码','出现次数','文章覆盖数','年份覆盖数','BNC每百万词','相对BNC倍数','prior','historical73_lemma']].rename(columns={'单词':'lemma','词性代码':'pos_coarse'})
M=M.merge(old,on=['lemma','pos_coarse'],how='left',validate='many_to_one')
assert not M.prior.isna().any()
V['any_prior']=V.word.isin(M.word[M.prior])
V['any_content']=V.word.isin(M.word[M.pos_coarse.isin(['NOUN','VERB','ADJ','ADV'])])
V['ambiguous']=V.word.isin(M.word[M.lemma_pos_mapping_count>1])
V['audit']=V.word.isin(M.word[M.lemma_audit_occurrence_count>0])
V['new_form_link']=V.selected&~V.any_prior
M=M.rename(columns={'years':'mapping_years'})
V['year_list']=V.word.map(C.groupby('word').year.apply(lambda x:';'.join(map(str,sorted(set(x))))))
V['context_examples']=V.word.map(C.groupby('word').passage_id.apply(lambda x:';'.join(map(str,x.value_counts().head(3).index))))
V['form_pos']=V.word.map(M.groupby('word').apply(lambda g:' | '.join(sorted(set(g.lemma+'/'+g.pos_coarse))),include_groups=False))
V['family_band']=V.word.map(fam.groupby('word').apply(lambda g:' | '.join(sorted(set(g['head']+'@'+g.band))) if g.band.iloc[0] else 'unmatched',include_groups=False))
V['context_note']=V.word.map({
 'researchers':'#87、96 涉及不同研究团队，核对研究主体与发现。',
 'people':'#4、5、6 分别涉及实验参与者、村民和路人。',
 'says':'#99、39、63 可定位引语来源。不可直接外推到 say 的所有写法。',
 'student':'#15、24、33 涉及身份、学习行为和参赛资格。',
 'theatre':'#65、121 以剧院名称和场馆介绍为主。注意专名混入。',
 'tour':'#73、48、69 集中在行程介绍，含线路名。与旅游体裁单独比较差距缩小。',
 'help':'#4、11、15 有帮助做某事及直接接人的用法。',
 'plastic':'#111 涉及海洋污染，#64、78 为材料或容器。低覆盖复核。',
 'artists':'#9、21、32 含邀请设计、授课及馆藏作者等场景。',
 'train':'#5、40、55 涉及列车与车站，另有动词标注。',
 'free':'#28、32、40 均涉及免费，MASC 也常见。',
 'example':'#39、52 为举例，#50 为效仿。'
}).fillna('')
profile=V.merge(fam,on='word').merge(M,on='word')
specific=C.drop_duplicates(['word','pos_fine']).set_index(['word','pos_fine'])[['filename','context']].add_prefix('penn_')
profile=profile.join(specific,on=['word','pos_fine'])
assert profile.penn_context.notna().all()
assert len(set(profile.word))==len(V)
save(profile,'gaokao_bnc_coca_family_profile')
save(profile[profile.selected&profile.band.isin(['2k','3k'])],'candidate_words_2k_3k')
save(profile[profile.selected],'candidates_complete')
save(V.sort_values('TD',ascending=False),'candidate_types')
save(V[V.low_range_review],'focused_below_range')
save(profile[profile.prior|profile.selected],'old_rule_comparison')
save(profile[profile.lemma_audit_occurrence_count>0],'lemma_audit_links')
print('maps',len(profile),len(M),M.lemma_audit_occurrence_count.sum(),V.new_form_link.sum())
