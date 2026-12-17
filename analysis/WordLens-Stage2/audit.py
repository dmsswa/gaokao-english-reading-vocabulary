"""Independent validation of DP, mapping, reference rates and leave-one-year-out values."""
from collections import Counter,defaultdict
from math import isclose,log2
from statistics import median
import sqlite3
from build import DB,check
db=sqlite3.connect(DB.as_uri()+'?mode=ro&immutable=1',uri=True)
q=db.execute
whole='BNC1994_WHOLE_CORPUS_LEMMA'
scope="run_id=1 and scope='unverified' and unit='lemma'"
mapping={'VERB':['VERB_AUX'],'AUX':['VERB_AUX'],'CCONJ':['CONJ'],'SCONJ':['CONJ'],'DET':['DET','DET_PRON'],'PRON':['PRON','DET_PRON']}
length=Counter()
years=Counter()
bydoc=defaultdict(Counter)
byyear=defaultdict(Counter)
for pid,y,t,p in q("""select passage_id, year,lemma,pos_coarse from passages join papers using(paper_id)
 join occurrences using(passage_id) join occurrence_analyses using(occurrence_id)
 where quality_status='unverified' and run_id=1"""):
    years[y]+=1
    if t is None: continue
    length[pid]+=1
    bydoc[t,p][pid]+=1
    for group in mapping.get(p,[p]): byyear[t,group][y]+=1
N=sum(years.values())
L=sum(length.values())
check((N,L,len(years),len(length))==(32618,31520,13,118),'scope')
dp=defaultdict(list)
keys=[]
for t,p,f,d,y,m,x in q('select term,pos_coarse,frequency,document_frequency,year_frequency,max_document_share,dispersion_dp from lexical_metrics where '+scope):
    v=sum(abs(bydoc[t,p][i]/f-size/L) for i,size in length.items())/2
    check(isclose(x,v,abs_tol=1e-12),(t,p,x,v))
    keys.append((t,p))
    if f>=5:dp[f,d].append((v,t,p))
spans=sorted((max(g)[0]-min(g)[0],key,min(g),max(g)) for key,g in dp.items() if len(g)>1)
print('DP verified',len(keys),'groups f>=5 same f,d',len(spans),'median span',median(i[0] for i in spans),'max',spans[-1])
print('DP groups span >=.05',sum(i[0]>=.05 for i in spans))
print('length-only DP',sum(isclose(1-sum(length[i] for i in c)/L, sum(abs(c[i]/sum(c.values())-l/L) for i,l in length.items())/2,abs_tol=1e-10) for c in bydoc.values()))
refs=defaultdict(dict)
for ref,t,p,f,rate,b,log,den,orig in q("""select c.reference_id,c.term,c.pos_coarse,c.exam_frequency,c.exam_per_million,c.reference_per_million,c.log2_rate_ratio,c.exam_denominator_tokens,l.frequency_per_million
 from reference_comparisons c left join reference_lexemes l on c.term=l.term and c.pos_coarse=l.pos_coarse and c.reference_id=l.reference_id and l.term_unit='lemma'
 where c.run_id=1 and c.scope='unverified' and c.unit='lemma'"""):
    counts=byyear[t,p]
    check(den==N and f==sum(counts.values()) and isclose(f/N*1e6,rate) and b==orig,(ref,t,p,f,sum(counts.values()),b,orig))
    ratio=rate/b if b else None
    check((not b and log is None) or (b and isclose(log2(ratio),log,abs_tol=1e-10)),(t,p))
    check((t,p) not in refs[ref],'duplicate')
    refs[ref][t,p]=ratio
for ref,table in refs.items():
    statuses=Counter()
    for t,p in keys:
        groups=[k for k in mapping.get(p,[p]) if (t,k) in table]
        statuses['missing' if not groups else 'zero' if not table[t,groups[0]] else 'positive']+=1
    print(ref,len(table),'keys; UI rows',statuses)
stable={}
for t,p,f,b,lo,hi in q("""select term,pos_coarse,exam_frequency,reference_per_million,loo_min_rate_ratio,loo_max_rate_ratio from reference_comparison_stability where run_id=2 and scope='unverified' and reference_id=? and unit='lemma'""",(whole,)):
    check((t,p) in refs[whole] and sum(byyear[t,p].values())==f,'join')
    if not b:
        check(lo is None and hi is None,'zero');continue
    vals=[(f-byyear[t,p][y])/(N-n)*1e6/b for y,n in years.items()]
    check(isclose(lo,min(vals),abs_tol=1e-10) and isclose(hi,max(vals),abs_tol=1e-10),(t,p,lo,min(vals)))
    stable[t,p]=lo
print('LOO checked',len(stable))
for t in ('expert','hand','scientist','member','wolf','result'):
    print(t,refs[whole].get((t,'NOUN')),stable.get((t,'NOUN')))
