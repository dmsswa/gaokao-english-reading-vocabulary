"""Bind public counts to the original v0.5 front end. No private inputs."""
import csv,json,re
from pathlib import Path
from collections import Counter

root=Path(__file__).resolve().parents[1]
S=root/'analysis/v0.5/source'
def read(name,group='core'):
    with (root/'data'/group/'v05'/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        yield from csv.DictReader(f)
def js(o):
    return json.dumps(o,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('<',r'\u003c')
def mid(x):
    return int(x[1:])-1

docs={int(r['passage_id']):[int(r['year']),r['category'],r['passage_label']] for r in read('target_manifest')}
maps=list(read('form_lemma_map'))
links=[[r['form'],r['lemma'],[],[],r['note'],[],[]] for r in maps]
topics=[(r['field'],r['label'],r['parent']) for r in sorted(read('topic_summary'),key=lambda r:int(r['topic_id']))]
for r in read('family_match','bnccoca'):
    if r['band_K']:
        links[mid(r['mapping_id'])][2].append([int(r['band_K']),r['head']])
for r in read('cefrj_match'):
    if not r['CEFR']:
        continue
    rec=links[mid(r['mapping_id'])]
    rec[3].append([r[k] for k in ['CEFR','Coreinventory1','Coreinventory2','Threshold','headword','cefr_pos']])
    for k in ['Coreinventory1','Coreinventory2','Threshold']:
        if r[k]:
            i=topics.index((k,r[k],r['Coreinventory1'] if k=='Coreinventory2' else ''))
            if i not in rec[6]:
                rec[6].append(i)

# These indices count identical (mapping, document, spelling) cells, never source positions.
occ=[]
for r in read('article_counts'):
    i=mid(r['mapping_id'])
    assert maps[i]['mapping_id']==r['mapping_id']
    n=int(r['freq'])
    links[i][5].extend(range(len(occ),len(occ)+n))
    occ.extend([[int(r['article_id']),r['surface']]]*n)
rates={(w,p):a for w,p,*a in json.loads((root/'data/bnc/v05/ratios.json').read_text('utf8'))}
rows,facets={},{}
for mode in ['lemma','form']:
    rows[mode],facets[mode]=[],[]
    for r in read('vocabulary_'+mode):
        group=[mid(k) for k in r['mappings'].split(' | ')]
        ids=[j for i in group for j in links[i][5]]
        count=Counter(occ[j][0] for j in ids)
        years={docs[j][0] for j in count}
        assert (len(ids),len(count),len(years))==tuple(int(r[k]) for k in ('freq','docs','years'))
        w,p=r['word'],r['pos']
        row=[w,p,len(ids),len(count),len(years),max(count.values())/len(ids),ids]
        if mode=='lemma':
            row.extend(rates[w,p])
        rows[mode].append(row)
        stats=[float(r[k]) for k in 'sample_freq sample_docs masc_freq masc_docs LL TD prior_signal target_pm masc_pm log_ratio'.split()] if r['sample_freq'] else []
        facets[mode].append([group,stats])
assert len(occ)==32618 and len(docs)==118
base=(S/'base.template.html').read_text('utf8')
payload='@@SUMMARY@@'
# Use the existing v0.5 substitutions, omitting the private file write.
exec((S/'page.py').read_text('utf8').rsplit("(O/'",1)[0])
put('在真实高考原句中判断哪些用法值得学。','查看它出现在哪些年份、哪些文章中。公开版不含试题原文。')
put('点击词条查看原文。含试题原文，仅供本地使用。','点击词条查看分布。词族数据由 EAPFoundation.com 提供，仅限非商业教育使用。')
put('就能看原文','可看统计依据')
put('原文窗口','篇章窗口')
put('<h2>原文片段</h2><small>按出现位置列出，黄色为当前词。下方选择只改变原文范围。','<h2>篇章分布</h2><small>按文章汇总出现次数。下方选择只改变查看范围。')
put('<footer><button id="back">','<footer hidden><button id="back">')
put('o=>o[5]','o=>o[1]')
put(",'例句来源','原文例句'",'')
put(',title(a),example]',']')
put('匹配位置数','匹配次数')
page=page.replace('原文年份','出现年份').replace('原文文章','文章编号')
page=re.sub(r' const \[a,b,e,u,v\]=occ.*?\n const example=.*?\n','',page)
page=page[:page.index('function context(n)')]+"""function context(){
 const ids=subset.filter(i=>!$('doc').value||occ[i][0]===+$('doc').value);
 $('contexts').innerHTML=counts(ids,o=>o[0]).sort((a,b)=>a[0]-b[0]).map(([id,n])=>'<section>'+esc(title(id))+' · '+n+' 次</section>').join('');
}
"""+page[page.index('function refExport(r)'):]
put('@@PRIVATE_DATA@@',js(dict(docs=docs,occ=occ,rows=rows)))
put('@@SUMMARY@@',js([links,topics,facets]))
put('</title>','</title>\n<!-- Original code only\n'+(root/'LICENSE').read_text('utf8').strip()+'\n-->')
put('</main>','''<p class="note"><small>CEFR-J Wordlist 1.6 · Yukio Tono, Tokyo University of Foreign Studies · 词性匹配与主题译注。Paul Nation, BNC/COCA v2.0.0 · EAPFoundation.com。MASC · American National Corpus · <a href="https://creativecommons.org/licenses/by/3.0/us/">CC BY 3.0 US</a> · 切片比较。BNC · Leech, Rayson &amp; Wilson (2001) · <a href="https://creativecommons.org/licenses/by-sa/2.0/uk/">CC BY-SA 2.0 UK</a> · 词频换算。<a href="https://github.com/dmsswa/gaokao-english-reading-vocabulary/blob/main/DATA_LICENSES.md">来源与使用条件</a></small></p></main>''')
(root/'site').mkdir(exist_ok=True)
(root/'site/index.html').write_bytes(page.encode())
print('v0.5',len(rows['lemma']),len(rows['form']),len(links),len(topics))
