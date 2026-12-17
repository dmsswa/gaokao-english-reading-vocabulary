from build import DB,check
import csv,sqlite3
db=sqlite3.connect(DB.as_uri()+'?mode=ro&immutable=1',uri=True)
base=" from lexical_metrics where scope='unverified' and run_id=1 and unit='lemma'"
for name,where in [('WordLens',''),('example',' and frequency>=10 and max_document_share<=0.2')]:
    expected={(t,p):(f,d,y,m) for t,p,f,d,y,m in db.execute('select term,pos_coarse,frequency,document_frequency,year_frequency,max_document_share'+base+where)}
    with open(name+'.csv',encoding='utf-8-sig',newline='') as file:
        rows=list(csv.reader(file))[1:]
    for row in rows:
        t,_,p,f,d,dr,y,yr,m,reason,filters,unit,scope,v=row
        a,b,c,x=expected.pop((t,p))
        check((int(f),int(d),int(y),float(dr),float(yr),float(m))==(a,b,c,b/118,c/13,x),t)
        check(v=='v0.3.3' and unit=='lemma' and reason and filters and '118' in scope,'metadata')
    check(not expected,'missing rows')
    print(name,len(rows),'CSV OK')
print('SQL OR',db.execute('select count(*)'+base+' and (frequency>=10 or max_document_share<=0.2)').fetchone()[0])
