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

manifest=list(read('target_manifest'))
docs={int(r['passage_id']):[int(r['year']),r['category'],r['passage_label']] for r in manifest}
source_meta={int(r['passage_id']):[r['filename'],int(r['paper_id'])] for r in manifest}
assert len(source_meta)==len(manifest)==len({r['filename'] for r in manifest})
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
put('<h2>原文片段</h2><small>按出现位置列出，黄色为当前词。下方选择只改变原文范围。','<h2>篇章分布与原文追溯</h2><small>选择年份或篇章，查看卷别、篇名和原始文件名。公开版不含题文。')
put('<div id="contexts"></div>', '''<div class="trace-controls">
<div class="bar">
<button type="button" id="trace-files">选择 TXT 文件（可多选）</button>
<button type="button" id="trace-folder">选择原文文件夹</button>
<button type="button" id="trace-clear">清空本地原文</button>
<input type="file" id="trace-file-input" accept=".txt,text/plain" multiple hidden>
<input type="file" id="trace-folder-input" webkitdirectory multiple hidden>
</div>
<small>选已有权使用的原项目 target_raw 文件夹（按文件名自动对应），无需逐篇操作；文件仅在当前浏览器页面读取，不上传、不保存、不进入导出。</small>
<p id="trace-status" role="status" aria-live="polite">尚未选择原文文件。请勿公开分发未获授权的试题。</p>
</div><div id="contexts"></div>''')
put('</style>',''' .trace-controls{padding:10px 12px;border:1px solid var(--line);border-radius:10px;margin:8px 0;background:#f5f8fa}
.trace-controls small{display:block;margin-top:8px}.trace-controls #trace-status{margin-top:5px;color:#365662;font-size:13px}
.trace-identifier{margin:5px 0;overflow-wrap:anywhere;font-size:13px}.trace-identifier code{overflow-wrap:anywhere;font-size:12px}
.trace-search{color:var(--green);display:inline-block;margin:4px 0;padding:4px 0}.trace-local article{white-space:pre-wrap!important}
</style>''')
put('<footer><button id="back">','<footer hidden><button id="back">')
put('o=>o[5]','o=>o[1]')
put(",'例句来源','原文例句'",'')
put(',title(a),example]',']')
put('匹配位置数','匹配次数')
page=page.replace('原文年份','出现年份').replace('原文文章','文章编号')
page=re.sub(r' const \[a,b,e,u,v\]=occ.*?\n const example=.*?\n','',page)
trace=(root/'scripts/source_trace.js').read_text('utf8').replace('@@SOURCE_META@@',js(source_meta))
page=page[:page.index('function context(n)')]+trace+"""
function context(){
 const ids=subset.filter(i=>!$('doc').value||occ[i][0]===+$('doc').value);
 traceContext(ids);
}
"""+page[page.index('function refExport(r)'):]
put('@@PRIVATE_DATA@@',js(dict(docs=docs,occ=occ,rows=rows)))
put('@@SUMMARY@@',js([links,topics,facets]))
put('</title>','</title>\n<!-- Original code only\n'+(root/'LICENSE').read_text('utf8').strip()+'\n-->')
# The public export travels independently of the site, so carry its CEFR-J credit and terms.
cefrj_notice='CEFR-J Wordlist 1.6 · Yukio Tono, Tokyo University of Foreign Studies · 官方下载：https://www.cefr-j.org/data/CEFRJ_wordlist_ver1.6.zip · 词性匹配、等级标注与主题译注。CEFR-J 项目不为本工具背书，不监督或推荐本工具。基于其数据的新开放语言资源须在相同条件下免费分发，不得出售包含该数据的数据集；商业应用须登记。此授权仅涉及本项目申请用途中的 CEFR-J 词表，不涵盖其他来源。'
license_url='https://github.com/dmsswa/gaokao-english-reading-vocabulary/blob/main/DATA_LICENSES.md'
put("...header5],...results.map", "...header5,'CEFR-J 来源与使用条件','数据许可'],...results.map")
put("...export5(r)];", "...export5(r),"+js(cefrj_notice)+","+js(license_url)+"];")
put('</main>','''<p class="note"><small>CEFR-J Wordlist 1.6 · Yukio Tono, Tokyo University of Foreign Studies · <a href="https://www.cefr-j.org/data/CEFRJ_wordlist_ver1.6.zip">官方词表下载</a> · 词性匹配、等级标注与主题译注。CEFR-J 项目不为本工具背书，不监督或推荐本工具。 基于其数据的新开放语言资源须在相同条件下免费分发，不得出售包含该数据的数据集；商业应用须登记。此授权仅涉及本项目申请用途中的 CEFR-J 词表，不涵盖其他来源。Paul Nation, BNC/COCA v2.0.0 · EAPFoundation.com。MASC · American National Corpus · <a href="https://creativecommons.org/licenses/by/3.0/us/">CC BY 3.0 US</a> · 切片比较。BNC · Leech, Rayson &amp; Wilson (2001) · <a href="https://creativecommons.org/licenses/by-sa/2.0/uk/">CC BY-SA 2.0 UK</a> · 词频换算。<a href="https://github.com/dmsswa/gaokao-english-reading-vocabulary/blob/main/DATA_LICENSES.md">来源与使用条件</a></small></p></main>''')
from layout import apply_layout
page=apply_layout(page)
(root/'site').mkdir(exist_ok=True)
(root/'site/index.html').write_bytes(page.encode())
print('v0.5',len(rows['lemma']),len(rows['form']),len(links),len(topics))
