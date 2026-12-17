def put(a,b):
 global page
 assert a in page,a
 page=page.replace(a,b,1)
page=base.split('// Runs only when explicitly launched')[0]+'</script></html>'
put('高考英语阅读词汇筛选器 v0.4','高考英语阅读词汇筛选工具 v0.5')
put('高考英语阅读词汇筛选器','高考英语阅读词汇筛选工具 <small class="tag">v0.5</small>')
put('工具 v0.4','工具 v0.5')
put('从真实阅读文章中筛选词汇，查看它出现在哪些文章、哪些年份，以及原文语境。','按等级、主题和出现情况找词，点开词条，在真实高考原句中判断哪些用法值得学。')
put('</style>',"""#dims{display:grid;grid-template-columns:1.1fr .85fr 1.55fr 1.2fr;gap:12px;margin:15px 0 7px}
#dims label{min-width:0;font-size:13px;font-weight:600;color:#365662}
#dims select{display:block;margin-top:5px;width:100%;font-weight:400;font-size:14px}
#scope5{display:block}#summary{margin-top:17px}
.chips{display:flex;gap:4px;flex-wrap:wrap}
.chips span{font-size:12px;color:#15675b;background:#e7f5f0;padding:2px 6px;border-radius:5px}
.chips+small{width:auto;color:#547080;margin-top:2px}
td:last-child{min-width:190px;width:25%}
#multi{overflow-wrap:anywhere;line-height:1.65;margin:12px 0}
#multi b{display:inline-block;min-width:83px;color:#486574}
#multi>div{margin:4px 0}
#multi .measure{margin:13px 0;background:#edf7f5;padding:13px 15px;border-radius:10px}
.measure p,.warning{margin:4px 0}.measure strong{color:var(--green)}
.warning{color:#8c5413;background:#fff6dd;padding:8px}
#detail header{z-index:2}
#detail details{margin:9px 0}#detail article{white-space:pre-line}
#guide dt{margin-top:10px}
@media(max-width:800px){#dims{grid-template-columns:1fr 1fr;gap:9px}#dims select{font-size:13px;padding:7px 4px}#filters .quick button{flex:1 1 42%;text-align:center}h1{font-size:20px}#homehelp{font-size:13px}td:last-child{min-width:157px}.quick strong{width:100%}}
</style>""")
put('<div class="quick">','''<div id="dims">
<label>词族等级 · BNC/COCA<select id="band"><option value="">全部词族</option></select></label>
<label>学习等级 · CEFR-J<select id="cefr"><option value="">全部等级</option><option>A1</option><option>A2</option><option>B1</option><option>B2</option><option value="none">未匹配等级</option></select></label>
<label>词汇主题<select id="theme"><option value="">全部主题</option><option value="yes">有主题标签</option><option value="none">无主题标签</option></select></label>
<label>高考阅读与一般英语相比<select id="signal">
<option value="">全部词条</option><option value="prior">研究中的突出候选</option><option value="freq">出现更频繁</option><option value="docs">出现在更多篇章中</option><option value="both">两项都更高</option><option value="none">没有可比数据</option>
</select></label>
</div><small id="scope5"></small>
<div class="quick">''')
put('（124条）','');put('（86条）','')
put('快捷筛选会替换数值条件；你仍可继续修改。','快捷筛选会重设分类和数值条件，保留搜索词。')
put('<dl><dt>词元','''<dl><dt>从哪里开始？</dt><dd>试试选 2K、B1，再选“工作与职业”。点开 researcher 就能看原文。各下拉条件同时生效，数值条件可以另选“满足任一”。</dd>
<dt>两种等级怎么看？</dt><dd>词族把相关写法分组，1K 是最常见的一组。CEFR-J 按词性列出 A1 至 B2。两套等级各自独立，不能判断你会不会。未匹配可能因为拼写、词性或词表范围。</dd>
<dt>主题从哪里来？</dt><dd>主题来自 CEFR-J 的大项、下位项与概念分类。一个词可有多个标签，很多词没有标签。主题描述词表里的词，并不代表整篇文章的主题。</dd>
<dt>什么叫突出？</dt><dd>“更频繁”比较相同词数里的次数，“更多篇章”比较遇到这个词的文章比例。参考材料是 MASC 的 1,000 个书面片段。“突出候选”沿用研究名单，比只看数值高低更严格。突出不等于必考。</dd>
<dt>多个写法如何筛选？</dt><dd>同一写法需要同时满足所选等级与主题。表格保留整个词条的总数，原文窗口和导出的匹配列只列符合分类的写法。搜索按当前模式查找。</dd>
<dt>词元''')
put('<div id="info"></div><div id="refinfo"></div><div class="why" id="reason"></div>','''<div id="multi"></div><details><summary>整个词条的统计与筛选条件</summary><div id="info"></div><div id="refinfo"></div><div class="why" id="reason"></div></details>''')
put('function positions(){',(S/'extend.js').read_text('utf8').replace('__DATA__',payload)+'\nfunction positions(){')
put('function setPreset(name){','function setPreset(name){clear5();')
put("$('reset').onclick=()=>{","$('reset').onclick=()=>{clear5();")
put('p&&tags[p]].filter','p&&tags[p],...setup5()].filter')
put('const v=values(r);return !filters.length','if(!matches5(r))return false;const v=values(r);return !filters.length')
put('<th>入选依据</th>','<th>等级、主题与高考表现</th>')
put('esc(why(results[start+i]))','preview5(results[start+i])')
put('active=results[index];const [t,p,f,d,y,m,ids]=active;',"""active=results[index];const [t,p,f,d,y,m,ids]=active;explain5(active);const ids5=visibleHits(active);$('detail').querySelectorAll('details').forEach(d=>d.open=false);""")
put("'全部年份 · '+f+' 次'],...counts(ids,","'全部年份 · '+ids5.length+' 次'],...counts(ids5,")
put('subset=active[6].filter','subset=visibleHits(active).filter')
put("'去一年最低倍数'],...results.map","'去一年最低倍数',...header5],...results.map")
put('...refExport(r)];','...refExport(r),...export5(r)];')
put("positions();$('pos').value='NOUN';update();","positions();update();")
put("String(v).replaceAll", "String(v).replace(/^[=+@-](?![0-9.])/,x=>\"'\"+x).replaceAll")
put('按出现位置列出，片段可能不完整。','按出现位置列出，黄色为当前词。')
put('BNC 只比较词元。切回词元可用倍数筛选。','英国英语倍数只用于基本形式。词族等级仍可用。')
put('原始词形模式不提供比较。','原始词形模式不提供英国英语倍数，仍可查看与一般书面材料的比较。')
put('点击词条查看原文。','点击词条查看原文。含试题原文，仅供本地使用。')
put('参考数据源　','词表来源　CEFR-J Wordlist Version 1.6，Yukio Tono，Tokyo University of Foreign Studies（2026-12-16 取自 www.cefr-j.org/download.html）。Nation BNC/COCA v2.0.0，EAP Foundation。参考材料 MASC，American National Corpus，CC BY 3.0 US。<br>参考数据源　')
(O/'高考英语阅读词汇筛选工具_v0.5.html').write_text(page,'utf8')
