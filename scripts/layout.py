"""Reorganize the vocabulary explorer; does not read or embed any corpus."""
import re

CSS = """
/* Reading-oriented layout: quiet paper, compact search, progressive research. */
:root{color-scheme:light}*{box-sizing:border-box}
body{background:#f4f6f7;color:#1b2931;font:15px/1.65 system-ui,"Microsoft YaHei",sans-serif;--green:#186958;--line:#e1e7e9;--ink:#1b2931;--muted:#53646b}
main{max-width:1120px;width:calc(100% - 64px);margin:38px auto 56px}
main>header{align-items:flex-start;gap:18px;margin-bottom:25px;background:transparent}
h1{font-size:clamp(24px,3vw,34px);font-weight:700;letter-spacing:-.035em;line-height:1.25}
main>header p{font-size:14px;color:var(--muted);margin:10px 0 0;max-width:640px}
small,p,.muted,footer{color:var(--muted)}
button,select,input{min-height:42px;border:1px solid #d5dfe1;background:#fff;color:var(--ink);font:inherit;border-radius:7px;padding:8px 13px}
button{font-weight:580;cursor:pointer}button:hover,select:hover{border-color:var(--green)}button:focus-visible,select:focus-visible,input:focus-visible,summary:focus-visible,a:focus-visible,tr:focus-visible{outline:2px solid #157364;outline-offset:3px}
button.primary{background:#186958;color:#fff;border-color:#186958}
button.link{color:var(--green);background:transparent;border:none}button.link:hover{background:#e8f0ed}
#help{border:1px solid #d5dfe1;background:#fff;flex-shrink:0;font-size:13px}
.box{background:#fff;border:1px solid var(--line);border-radius:12px;box-shadow:0 6px 20px #152f3e06;overflow:hidden}
#filters{padding:0;overflow:visible}
.search-primary{display:grid!important;grid-template-columns:minmax(180px,1fr) minmax(112px,auto) minmax(162px,auto) minmax(175px,auto);gap:10px!important;padding:18px 20px;align-items:center}
.search-primary .search{display:flex;min-width:0;border:1px solid #c0d0d3;border-radius:8px;color:#61757a;background:white;min-height:49px}
.search-primary .search input{min-height:48px;font-size:16px;background:transparent;padding:8px 12px}
.search-primary select{height:48px;min-width:0;padding-left:12px}
.family-primary{display:flex;align-items:center;gap:8px;white-space:nowrap;font-size:13px;font-weight:650;color:#40585b}.family-primary select{flex:1;min-width:96px;width:100%;padding-inline:8px}
.family-cell{display:block!important;width:auto;text-align:left!important;color:#42695f!important;font:600 11px/1.4 system-ui,sans-serif;margin-top:4px;white-space:normal;letter-spacing:0}
.advanced-disclosure{border-top:1px solid var(--line);margin:0!important}
.advanced-disclosure>summary{display:flex;align-items:center;gap:10px;list-style:none;padding:13px 20px;cursor:pointer;font-size:14px;font-weight:650;color:var(--green)}
.advanced-disclosure>summary::-webkit-details-marker{display:none}
.advanced-disclosure>summary::before{content:'+';width:24px;height:24px;border-radius:5px;text-align:center;line-height:24px;background:#eaf2ef;font-size:18px}
.advanced-disclosure[open]>summary::before{content:'−'}
.advanced-disclosure>summary small{font-weight:400;margin-left:auto;color:var(--muted);font-size:12px}
.advanced-inner{padding:2px 20px 21px;display:grid;gap:18px}
.filter-group{border-top:1px solid var(--line);padding-top:14px}
.filter-group h3{margin:0 0 10px;font-size:13px;color:#41555c;font-weight:700}
.filter-group .quick{margin:0;padding:0;border:0;gap:8px}
.filter-group .quick strong{display:none}
.filter-group .quick button{background:#f4f7f6;border-color:#dbe4e1;font-weight:500;flex:0 1 auto;min-height:37px}
.filter-group .quick small{font-size:12px}
#dims{margin:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
#dims label,.pos-field{font-size:13px;font-weight:550;color:#43565c}
#dims select,.pos-field select{display:block;width:100%;margin-top:6px}
.pos-field{display:block}
.class-filter{display:grid;gap:13px;grid-template-columns:1fr 3fr}
#dims label:last-child{grid-column:1/-1}
#scope5{font-size:12px}
.filter-footer{display:flex;justify-content:space-between;align-items:center;gap:14px;padding:8px 20px;border-top:1px solid var(--line)}
#status{margin:0!important;flex:1;line-height:1.55;max-width:none!important;overflow-wrap:anywhere}
#status:empty{display:block!important}#status:empty::before{content:'未设置额外筛选';color:#6b797e}
#reset{flex-shrink:0}
#compare{display:flex;align-items:center;margin:0 0 12px;flex-wrap:wrap;gap:8px}
#compare small{flex-basis:100%;padding-left:24px;font-size:12px}
.rule{display:flex;flex-wrap:wrap;gap:8px}
.rule select{max-width:100%;min-width:160px}
#rules:not(:empty){margin-top:10px;border:none;padding:0}
#summary{margin:27px 0 12px;align-items:center;gap:10px}
#summary strong{font-size:24px;color:#1b2931;font-weight:700}
#summary small{font-size:12px}
.result-caption{font-size:12px;color:var(--muted);display:block}
.result-actions{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
#metric-toggle{font-size:13px;background:#fff}
#metric-toggle[aria-pressed=true]{border-color:#186958;color:#186958;background:#eaf2ef}
#export{font-size:13px}
table{font-size:14px;text-align:right}
th{background:#f5f7f8;color:#52646b;font-weight:600;font-size:12px;padding:8px 12px}
th button{min-height:32px;white-space:nowrap;font-size:12px;font-weight:600}
td{padding:13px 12px;border-bottom:1px solid #eef1f2;vertical-align:middle}
td:first-child{font-size:17px;font-weight:700;color:#186958;letter-spacing:-.02em}
td:last-child{width:35%;max-width:440px;min-width:190px;font-size:12px}
td small{display:block;width:auto;text-align:right;color:#738188}
tbody tr:hover{background:#f2f8f5}
.tag{background:#edf1f2;color:#465a62;font-size:11px;font-weight:600;padding:3px 7px}
.chips span{background:#edf4f0;font-size:11px}
footer{padding:12px 16px;font-size:13px}body:not(.show-metrics) table :is(th,td):nth-child(5),body:not(.show-metrics) table :is(th,td):nth-child(6){display:none}
.source-notices{border-top:1px solid #dce4e7;margin:20px 2px 0;padding:12px 0;font-size:12px}
.source-notices summary{cursor:pointer;font-weight:600;color:#53646b}.source-notices p{line-height:1.7;margin:10px 0}
.source-notices a{color:var(--green)}
dialog{background:#fff;color:var(--ink)}
#detail{width:min(800px,100%);padding:0;margin:0 0 0 auto;height:100%;box-shadow:-14px 0 42px #1b29312c}
#detail>header{padding:22px 30px;margin:0;top:0;gap:16px;background:#fafffc;border-bottom:1px solid var(--line);position:sticky;z-index:5}
#detail #name{font:700 38px/1.25 Georgia,"Microsoft YaHei",serif;letter-spacing:-.045em;color:#186958}
.reader-stats{width:100%;font-size:13px;color:#55676c;margin:0}
#detail-body{padding:24px 30px 40px}
.reader-heading{display:flex;justify-content:space-between;align-items:baseline;gap:8px;flex-wrap:wrap;border-bottom:1px solid var(--line);padding-bottom:12px;margin-bottom:14px}
.reader-heading h2{font-size:23px;font-weight:670;letter-spacing:-.025em}
.reader-heading small{font-size:12px}
.reader-filters{display:grid!important;grid-template-columns:minmax(100px,1fr) minmax(160px,2fr);gap:10px;margin:12px 0 20px}
.reader-filters label{font-size:12px;color:#51636a;min-width:0;font-weight:600}
.reader-filters select{display:block;width:100%;margin-top:5px;min-width:0}
.reader-meta{border:1px solid var(--line);border-radius:8px;margin:0 0 23px!important;background:#f7f9fa;padding:0 14px}
.reader-meta>summary{font-size:13px;color:#496068;padding:12px 0;cursor:pointer;font-weight:600}
.reader-meta>#multi{padding:0 0 8px}
#multi .measure{background:#eef4f2}
#contexts section{margin:0 0 22px;padding:25px;border:1px solid #e1e8e7;border-radius:11px;background:#fff;box-shadow:0 2px 8px #182d2704}
#contexts section>strong{display:block;font-size:16px;font-weight:680;color:#1c3940;letter-spacing:-.018em}
#contexts section>p.trace-identifier{font-size:11px;color:#6d7c80;overflow-wrap:anywhere;margin:4px 0 10px}
#contexts section>small{font-size:12px;color:var(--muted);display:block}
#detail .trace-local{margin:14px 0 0;border-top:1px solid var(--line);padding-top:11px}
#detail .trace-local summary{font-size:13px;color:#186958}
#detail article{font:19px/1.9 Georgia,"Times New Roman",serif;max-width:68ch;margin:17px auto 0;letter-spacing:.003em;color:#202b31;white-space:pre-wrap!important}
mark{background:#f7e3a4;color:#2c291e;border-radius:3px;padding:0 .06em}
.trace-controls{background:#f3f7f5;border-color:#d9e5de;font-size:13px;padding:13px;margin:0 0 16px}
.trace-controls button{font-size:12px;min-height:38px}
#guide{width:min(690px,100%);padding:26px}#guide dl{line-height:1.8}
.private-label{color:#785519;font-size:11px;display:inline-block;padding:3px 8px;margin:0 0 8px;border:1px solid #e2cfaa;border-radius:4px;background:#fff8e9;font-weight:600}
.private-notice{font-size:12px;color:#775a24;margin:5px 0 0}
@media(max-width:760px){
 main{width:calc(100% - 24px);margin:24px auto 35px}
 main>header{gap:12px;margin-bottom:18px}
 h1{font-size:25px}main>header p{font-size:13px}
 .search-primary{grid-template-columns:1fr 1fr;gap:8px!important;padding:13px 12px}
 .search-primary .search{grid-column:1/-1}
 .family-primary{grid-column:1/-1;justify-content:space-between}.family-primary select{max-width:65%}
 .search-primary select{height:43px;font-size:13px}
 .advanced-disclosure>summary{padding:12px;font-size:13px}
 .advanced-disclosure>summary small{display:none}
 .advanced-inner{padding:0 12px 14px;gap:12px}
 .class-filter{display:block}.pos-field{margin-bottom:12px}
 #dims{grid-template-columns:1fr 1fr;gap:10px}
 .filter-footer{padding:9px 12px}
 #summary{margin:19px 0 9px;align-items:flex-start}
 .result-actions{gap:5px}
 #summary strong{font-size:21px}
 #export,#metric-toggle{min-height:36px;font-size:12px;padding:6px 9px}
 th,td{padding:10px 8px}th button{font-size:11px;min-height:32px}
 td{font-size:13px}td:first-child{font-size:15px}
 td:last-child{width:auto;min-width:160px}
 body:not(.show-metrics) table :is(th,td):last-child:not([colspan]){display:none}
 body:not(.show-metrics):not(:has(#toggle:checked)) table{table-layout:fixed}
 body:not(.show-metrics) table :is(th,td):first-child{width:38%;white-space:normal;overflow-wrap:anywhere}
 body:not(.show-metrics) table :is(th,td):nth-child(2){width:22%;white-space:normal}
 .scroll{overflow-x:auto;overscroll-behavior-x:contain}
 #detail>header{padding:15px 17px}
 #detail #name{font-size:29px}
 #detail-body{padding:17px 15px 30px}
 .reader-heading h2{font-size:20px}
 .reader-filters{grid-template-columns:minmax(100px,1fr) minmax(0,1.7fr);gap:8px;margin-bottom:15px}
 .reader-filters select{font-size:13px;padding:7px}
 #contexts section{padding:16px 13px;margin-bottom:13px;border-radius:9px}
 #detail article{font-size:18px;line-height:1.78}
 #contexts section>strong{font-size:14px}
 .rule input{width:80px}.rule select{max-width:100%;min-width:0}
 .private-notice{font-size:11px}
}
"""

def apply_layout(page):
    def rep(a,b):
        nonlocal page
        assert a in page,a[:80]
        page=page.replace(a,b,1)
    private='const privateOriginals=' in page
    if private:
        # Move the previous banner into the title section; no duplicate bulky warning.
        rep('<aside class="trace-controls" style="border-color:#a47332;background:#fff5df"><strong>私人原文版 v0.5.2 · 仅本人本地研究和软件测试</strong><p>内置原项目 118 篇阅读材料，无需导入。请勿公开上传、转发或再分发本文件。</p></aside>','')
        rep('<header><div><h1>','<header><div><span class="private-label">私人原文版 · 仅本人本地使用</span><h1>')
        rep('</p></div><button class="link" id="help">','</p><p class="private-notice">内置 118 篇原文。请勿公开上传或转发本文件。</p></div><button class="link" id="help">')
    rep('<div id="filters" class="box"><div class="bar">','<div id="filters" class="box"><div class="search-primary">')
    family='<label>词族等级 · BNC/COCA<select id="band"><option value="">全部词族</option></select></label>'
    # Keep the genuine BNC/COCA band selector in the default toolbar, never in the
    # research disclosure. Its ID, options, matching and reset handlers are unchanged.
    rep(family,'')
    rep('<select id="pos" aria-label="词性"></select><button id="add">','<label class="family-primary">词族分类<select id="band" aria-label="词族分类（BNC/COCA）" title="BNC/COCA 词族等级"><option value="">全部词族</option></select></label><select id="pos" aria-label="词性"></select><button id="add">')
    rep("esc(t)+'</td><td><span class=\"tag\">'","esc(t)+'<small class=\"family-cell\">'+esc(properties(results[start+i]).bands||'未匹配词族')+'</small></td><td><span class=\"tag\">'")
    rep('[bands,levels,ts.length?','[levels,ts.length?')
    rep('<select id="pos" aria-label="词性"></select><button id="add">＋ 添加条件</button><button id="reset" class="link">重置</button></div>','</div><details class="advanced-disclosure" id="advanced"><summary>筛选条件<small>分类、快捷筛选、数值与对照指标</small></summary><div class="advanced-inner"><div class="filter-group"><h3>按词汇类别筛选</h3><div class="class-filter"><label class="pos-field">词性<select id="pos" aria-label="词性"></select></label>')
    rep('</div><small id="scope5"></small>','</div></div><small id="scope5"></small></div>')
    rep('<div class="quick"><strong>快速开始</strong>','<div class="filter-group"><h3>快捷筛选</h3><div class="quick"><strong>快速开始</strong>')
    rep('保留搜索词。</small></div>','保留搜索词。</small></div></div><div class="filter-group"><h3>研究指标与数值条件</h3>')
    rep('<small id="status" aria-live="polite"></small>','<button id="add" type="button">＋ 添加数值条件</button>')
    rep('<div id="rules"></div></div>','<div id="rules"></div></div></div></details><div class="filter-footer"><small id="status" aria-live="polite"></small><button id="reset" class="link">重置</button></div></div>')
    rep('<div aria-live="polite"><strong id="total"></strong> 个词条　<small>118 篇 · 2010–2022</small></div><button class="primary" id="export">↓　导出 CSV</button>','<div aria-live="polite"><strong id="total"></strong> 个词条 <span class="result-caption">118 篇 · 2010–2022 · 点击词条查看详情</span></div><div class="result-actions"><button id="metric-toggle" type="button" aria-pressed="false">更多指标</button><button class="primary" id="export">导出 CSV</button></div>')
    rep('<p class="note"><small>点击词条查看','<details class="source-notices"><summary>数据范围、来源与使用条件</summary><p class="note"><small>点击词条查看')
    rep('</small></p></main>','</small></p></details></main>')
    rep('<button onclick="this.closest(\'dialog\').close()">关闭</button></header>\n<div id="multi"></div><details><summary>整个词条的统计与筛选条件</summary><div id="info"></div><div id="refinfo"></div><div class="why" id="reason"></div></details><h2>篇章分布与原文追溯</h2><small>','<button onclick="this.closest(\'dialog\').close()">关闭</button><p class="reader-stats" id="reader-stats"></p></header>\n<div id="detail-body"><div class="reader-heading"><h2>篇章与原文</h2><small>')
    rep('<div class="bar note"><select id="year" aria-label="出现年份"></select><select id="doc" aria-label="文章编号"></select></div>','</div><div class="bar reader-filters"><label>出现年份<select id="year" aria-label="出现年份"></select></label><label>阅读篇章<select id="doc" aria-label="文章编号"></select></label></div><details class="reader-meta"><summary>词汇等级、主题与研究指标</summary><div id="multi"></div><div id="info"></div><div id="refinfo"></div><div class="why" id="reason"></div></details>')
    rep('<button id="more">下一页</button></footer></dialog>','<button id="more">下一页</button></footer></div></dialog>')
    rep("$('name').textContent=t;$('tag').textContent=tags[p]+' · '+p;","$('name').textContent=t;$('tag').textContent=tags[p]+' · '+p;$('reader-stats').textContent=f+' 次出现 · '+d+' 篇 · '+y+' 年';")
    # Opening research controls or enabling BNC shows every relevant table metric,
    # while the default table keeps only practical reading columns.
    rep("$('help').onclick=()=>", """$('metric-toggle').onclick=()=>{const show=document.body.classList.toggle('show-metrics');$('metric-toggle').setAttribute('aria-pressed',String(show));$('metric-toggle').textContent=show?'收起指标':'更多指标';};
$('toggle').addEventListener('change',()=>{if($('toggle').checked){document.body.classList.add('show-metrics');$('metric-toggle').setAttribute('aria-pressed','true');$('metric-toggle').textContent='收起指标';}});
$('help').onclick=()=>""")
    rep('</style>',CSS+'\n</style>')
    return apply_v053(page)

# Editorial reading workspace. Guidance consulted:
# Anthropic frontend-design (subject-specific typography/container discipline);
# Vercel web-design-guidelines (keyboard access, narrow layouts, labels/touch).
# No third-party code is executed, and no external styles/fonts are required.
READING_CSS = """
:root{color-scheme:light}
body{background:#f8fafb;color:#172c3c;--green:#214f80;--line:#dce5eb;--ink:#172c3c;--muted:#526675;font-family:system-ui,"Microsoft YaHei","PingFang SC",sans-serif}
main{width:calc(100% - 72px);max-width:1330px;margin:35px auto 45px}
main>header{margin:0 0 26px;padding-bottom:17px;border-bottom:2px solid #214f80;align-items:center}
h1{font-size:clamp(24px,2.8vw,32px);font-weight:680;letter-spacing:-.025em}
main>header p{margin:7px 0 0;color:#526675;line-height:1.6;font-size:14px}
#help{border:0;padding:8px 0;min-height:44px;background:transparent;color:#214f80}
#workspace-grid{display:grid;grid-template-columns:minmax(245px,278px) minmax(0,1fr);gap:30px;align-items:start}
#results-panel{min-width:0}
#filters{border:0;background:transparent;box-shadow:none;overflow:visible;border-right:1px solid var(--line);padding-right:23px;border-radius:0}
.filter-title{font-size:14px;color:#214f80;font-weight:700;margin:0 0 9px}
.search-primary{display:grid!important;grid-template-columns:1fr!important;gap:10px!important;padding:0 0 17px;align-items:stretch}
.search-primary .search{border:1px solid #b7c9d6;background:#fff;border-radius:5px;min-height:48px}
.search-primary .search input{font-size:16px}
.search-primary select{min-width:0;width:100%;height:44px;white-space:normal}
.family-primary{display:grid!important;gap:5px;align-items:start;white-space:normal;font-size:12px;color:#344e61;font-weight:650}
.family-primary select{width:100%;max-width:none;font-size:14px}
.advanced-disclosure>summary{padding:14px 0;border-bottom:0;min-height:44px;font-weight:650}
.advanced-disclosure>summary small{display:none}
.advanced-disclosure>summary::before{background:#e5edf4;color:#214f80}
.advanced-inner{padding:2px 0 16px;gap:14px}
.class-filter{display:block}.pos-field{margin-bottom:12px}
#dims{grid-template-columns:minmax(0,1fr)!important}
#dims label:last-child{grid-column:auto}
.filter-group{padding-top:11px}
.filter-group .quick{display:grid;grid-template-columns:1fr;gap:7px}
.filter-group .quick button{text-align:left;background:#fff;min-height:44px}
#rules .rule{gap:7px;display:flex;flex-wrap:wrap}
#rules .rule select{width:100%;min-width:0}
#rules .rule input{width:88px;min-width:0}
.filter-footer{padding:9px 0;border-top:1px solid var(--line);align-items:flex-start}
#status{font-size:12px;color:#526675}
#summary{margin:0 0 13px;gap:10px}
#summary strong{font-size:23px;font-weight:750;line-height:1.2;color:#172c3c;font-variant-numeric:tabular-nums}
.result-caption{font-size:12px;color:#526675;margin-top:4px}
.result-actions{justify-content:flex-end}
#metric-toggle,#export{min-height:44px;border-radius:5px;background:#fff}
#export.primary{color:#fff;background:#214f80;border-color:#214f80}
#metric-toggle[aria-pressed=true]{background:#e7eff5;color:#214f80;border-color:#214f80}
#results-panel>.box{box-shadow:none;border-radius:5px;border:1px solid var(--line)}
table{font-size:14px;text-align:right;font-variant-numeric:tabular-nums}
th{background:#edf3f7;color:#385167;padding:6px 12px}
th button{min-height:42px;padding:5px 0}
td{padding:14px 12px;border-bottom:1px solid #e3eaf0;color:#263d4e}
td:first-child{font:700 18px/1.45 Georgia,serif;color:#214f80;letter-spacing:0}
td:last-child{width:33%;min-width:165px;max-width:none;font-size:12px}
.tag{border-radius:3px;color:#3b5263;background:#edf2f5}
.chips span{border-radius:3px;background:#e6eff6;color:#214f80;white-space:normal;overflow-wrap:anywhere;font-size:11px}
.chips{gap:5px}
tbody tr:hover{background:#edf4f9}
tbody tr:focus-visible{outline:2px solid #214f80;outline-offset:-2px}
#detail{width:min(900px,100%);box-shadow:-12px 0 36px #24374b2e;overscroll-behavior:contain}
#detail>header{background:#f7fafc;padding:25px 36px;border-bottom:2px solid #214f80}
#detail #name{font:700 40px/1.12 Georgia,serif;color:#214f80;letter-spacing:-.035em}
#detail-body{max-width:820px;margin:auto;padding:29px 40px 48px}
.reader-heading{margin:0 0 15px;padding-bottom:13px}
.reader-heading h2{font-size:23px;color:#213d55}
.reader-filters{margin:12px 0 20px}
.reader-meta{background:#f4f8fb;border-color:#dce5eb;border-radius:4px}
.reader-meta>summary{color:#214f80;min-height:44px}
#contexts section{padding:29px 0 33px;border:0;border-bottom:1px solid #dce5eb;border-radius:0;box-shadow:none;margin:0}
#contexts section>strong{font-size:17px;letter-spacing:0;color:#214f80}
#contexts section>p.trace-identifier{font-size:12px;color:#526675}
#detail .trace-local{margin-top:8px;border:0;padding-top:6px}
#detail .trace-local summary{font-size:12px;color:#395e7b}
#detail article{font-family:Georgia,"Times New Roman",serif;font-size:20px;line-height:1.88;max-width:68ch;color:#20313d;white-space:pre-wrap!important}
mark{background:#ffdf89;color:#212d39;border-radius:2px}
.source-notices{margin-top:25px;color:#526675}
button,input,select,summary{touch-action:manipulation;scroll-margin-top:16px}
button,select{min-height:44px}
button:focus-visible,select:focus-visible,input:focus-visible,summary:focus-visible,a:focus-visible{outline:2px solid #214f80;outline-offset:2px}
@media(prefers-reduced-motion:reduce){*{animation: none!important;transition:none!important;scroll-behavior:auto!important}}
@media(max-width:1050px){
 main{width:calc(100% - 42px)}
 #workspace-grid{grid-template-columns:minmax(215px,235px) minmax(0,1fr);gap:20px}
 #filters{padding-right:14px}
 td:last-child{min-width:140px}
}
@media(max-width:760px){
 main{width:calc(100% - 28px);margin:21px auto 35px}
 main>header{gap:12px;align-items:flex-start;margin-bottom:16px;padding-bottom:14px}
 h1{font-size:25px}
 #help{font-size:12px;flex-shrink:0;max-width:75px;white-space:normal}
 #workspace-grid{display:block}
 #filters{border-right:0;border-bottom:1px solid #dce5eb;margin-bottom:18px;padding:0}
 .filter-title{font-size:13px;margin-bottom:7px}
 .search-primary{grid-template-columns:minmax(0,1fr) minmax(0,1fr)!important;gap:8px!important;padding:0 0 10px}
 .search-primary .search{grid-column:1/-1}
 .family-primary{grid-column:1/-1;display:grid!important;grid-template-columns:auto minmax(100px,1fr);align-items:center;gap:8px;font-size:13px}
 .family-primary select{max-width:none;width:100%}
 .advanced-disclosure>summary{padding:8px 0}
 .advanced-inner{padding:6px 0 15px}
 .class-filter{display:grid;grid-template-columns:1fr 2fr}
 #dims{grid-template-columns:1fr!important}
 #summary{margin:0 0 12px}
 #summary strong{font-size:21px}
 .result-actions{gap:5px}
 #metric-toggle,#export{font-size:12px;padding:6px 9px;min-height:44px}
 #results-panel>.box{border:0;border-radius:0;background:transparent}
 /* Compact, semantic table rows with the original v0.5.0 classification chips
    visible beneath numeric columns. Detailed view keeps its original table. */
 body:not(.show-metrics):not(:has(#toggle:checked)) table{display:block;table-layout:auto!important;min-width:0!important;width:100%}
 body:not(.show-metrics):not(:has(#toggle:checked)) :is(thead,tbody){display:block}
 body:not(.show-metrics):not(:has(#toggle:checked)) :is(#heads,#list tr){display:grid;grid-template-columns:minmax(0,1.6fr) minmax(0,.8fr) minmax(0,.7fr) minmax(0,.8fr);align-items:center}
 body:not(.show-metrics):not(:has(#toggle:checked)) :is(th,td){min-width:0!important;width:auto!important;max-width:none!important}
 body:not(.show-metrics):not(:has(#toggle:checked)) #list tr{border-bottom:1px solid #dce5eb;background:#fff}
 body:not(.show-metrics):not(:has(#toggle:checked)) td{padding:12px 5px 2px;border:0;white-space:normal;overflow-wrap:anywhere;position:static}
 body:not(.show-metrics):not(:has(#toggle:checked)) td:first-child{font-size:17px;padding-left:8px}
 body:not(.show-metrics):not(:has(#toggle:checked)) td:last-child:not([colspan]){display:block!important;grid-column:1/-1;padding:6px 8px 12px;text-align:left}
 body:not(.show-metrics):not(:has(#toggle:checked)) th{padding:2px 5px;white-space:normal}
 body:not(.show-metrics):not(:has(#toggle:checked)) th:last-child{display:none}
 body:not(.show-metrics):not(:has(#toggle:checked)) td[colspan]{display:block;grid-column:1/-1;padding:18px 8px}
 body:not(.show-metrics):not(:has(#toggle:checked)) td:last-child small{display:inline;text-align:left;margin-left:0}
 #detail>header{padding:17px 17px}
 #detail #name{font-size:32px}
 #detail-body{padding:20px 17px 35px}
 #contexts section{padding:22px 0 25px}
 #detail article{font-size:18px;line-height:1.83}
}
"""

def apply_v053(page):
    """Restore v0.5.0 band presentation, then separate lookup controls and results."""
    def rep(a,b):
        nonlocal page
        assert a in page,a[:100]
        page=page.replace(a,b,1)
    # Exact v0.5.0 classifier label and grouped band chip, no substituted word badge.
    rep('<label class="family-primary">词族分类<select id="band" aria-label="词族分类（BNC/COCA）" title="BNC/COCA 词族等级">','<label class="family-primary">词族等级 · BNC/COCA<select id="band" aria-label="词族等级 · BNC/COCA">')
    rep("esc(t)+'<small class=\"family-cell\">'+esc(properties(results[start+i]).bands||'未匹配词族')+'</small></td><td><span class=\"tag\">'","esc(t)+'</td><td><span class=\"tag\">'")
    rep('[levels,ts.length?','[bands,levels,ts.length?')
    # The actual options and matching, preview, detail and CSV data are otherwise
    # untouched from v0.5.0. Keep the band selector default-visible.
    rep('<div id="filters" class="box"><div class="search-primary">','<div id="workspace-grid"><aside id="filters" class="box"><h2 class="filter-title">查找词汇</h2><div class="search-primary">')
    rep('<button id="reset" class="link">重置</button></div></div>','<button id="reset" class="link">重置</button></div></aside><section id="results-panel" aria-label="词汇查询结果">')
    rep('<details class="source-notices">','</section></div><details class="source-notices">')
    rep('高考英语阅读词汇筛选工具 <small class="tag">v0.5</small>','高考英语阅读词汇筛选工具')
    rep('<title>高考英语阅读词汇筛选工具 v0.5</title>','<title>高考英语阅读词汇筛选工具 v0.5.3</title>') if '<title>高考英语阅读词汇筛选工具 v0.5</title>' in page else None
    if 'const privateOriginals=' in page:
        rep('<title>高考英语阅读词汇筛选工具 v0.5.2 · 私人原文版</title>','<title>高考英语阅读词汇筛选工具 v0.5.3 · 私人原文版</title>')
    rep('工具 v0.5 · 数据库','工具 v0.5.3 · 数据库')
    rep("if(e.key==='Enter')e.target.click()","if(e.key==='Enter'||e.key===' '){e.preventDefault();e.target.click()}")
    # Append after previous style to preserve original control specificity.
    rep('</style>',READING_CSS+'\n</style>')
    return page
