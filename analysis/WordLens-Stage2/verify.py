from build import DB,check
import csv,sqlite3,math
db=sqlite3.connect(DB.as_uri()+'?mode=ro&immutable=1',uri=True)
base=" from lexical_metrics where scope='unverified' and run_id=1 and unit='lemma'"
reference={(t,g):(n,e,b,lo) for t,g,n,e,b,lo in db.execute("""select term,pos_coarse,exam_frequency,exam_frequency*1000000.0/exam_denominator_tokens,reference_per_million,loo_min_rate_ratio from reference_comparison_stability where run_id=2 and scope='unverified' and unit='lemma' and reference_id='BNC1994_WHOLE_CORPUS_LEMMA' """)}
def match(t,p):
    for g in {'AUX':['VERB_AUX'],'VERB':['VERB_AUX'],'CCONJ':['CONJ'],'SCONJ':['CONJ'],'DET':['DET','DET_PRON'],'PRON':['PRON','DET_PRON']}.get(p,[p]):
        if (t,g) in reference:return g,reference[t,g]
    return '',None
condition=""" and pos_coarse='NOUN' and document_frequency>=5 and term in (select term from reference_comparison_stability where run_id=2 and scope='unverified' and unit='lemma' and reference_id='BNC1994_WHOLE_CORPUS_LEMMA' and pos_coarse='NOUN' and reference_per_million>0 and exam_frequency*1e6/exam_denominator_tokens>=2*reference_per_million and loo_min_rate_ratio>=2)"""
for name,where in [('WordLens',''),('example',' and frequency>=10 and max_document_share<=0.2'),('comparison',condition)]:
    expected={(t,p):(f,d,y,m) for t,p,f,d,y,m in db.execute('select term,pos_coarse,frequency,document_frequency,year_frequency,max_document_share'+base+where)}
    with open(name+'.csv',encoding='utf-8-sig',newline='') as file:
        rows=list(csv.reader(file))[1:]
    for row in rows:
        t,_,p,f,d,dr,y,yr,m,reason,filters,unit,scope,v,ref,status,g,n,e,b,ratio,lo=row
        group,record=match(t,p)
        check(g==group and ref=='BNC1994_WHOLE_CORPUS_LEMMA',(t,p))
        if record is None:
            check(status=='未匹配' and not any([n,e,b,ratio,lo]),t)
        else:
            num,exam,bnc,minimum=record
            check(int(n)==num and math.isclose(float(e),exam) and float(b)==bnc,t)
            if bnc==0:check(status=='参考值取整为零' and not ratio and not lo,t)
            else:check(status=='可比较' and math.isclose(float(ratio),exam/bnc) and math.isclose(float(lo),minimum),t)
        if name=='comparison':check('BNC' in reason and '去一年最低' in filters,t)
        a,b,c,x=expected.pop((t,p))
        check((int(f),int(d),int(y),float(dr),float(yr),float(m))==(a,b,c,b/118,c/13,x),t)
        check(v=='v0.3.3' and unit=='lemma' and reason and filters and '118' in scope,'metadata')
    check(not expected,'missing rows')
    print(name,len(rows),'CSV OK')
print('SQL OR',db.execute('select count(*)'+base+' and (frequency>=10 or max_document_share<=0.2)').fetchone()[0])
