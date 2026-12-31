/* Executable source-trace logic checks when a full browser is unavailable.
 * This is a small DOM simulation, not a browser/visual test. */
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'..');
const html=fs.readFileSync(path.join(root,'site/index.html'),'utf8');
const payload=JSON.parse(html.match(/^const \{docs,occ,rows\}=(.*);$/m)[1]);
const {docs,occ,rows}=payload;
const inline=html.match(/<script>([\s\S]*)<\/script>/)[1];
new vm.Script(inline); // full generated script syntax, without DOM execution
const start=html.indexOf('/* Source tracing:');
const end=html.indexOf('function context(){',start);
assert.ok(start>0&&end>start);
const trace=html.slice(start,end);
class El{
 constructor(tag){this.tag=tag;this.children=[];this.dataset={};this.handlers={};this.webkitdirectory=true;this.open=false;}
 set textContent(t){this.children=[String(t)]}
 get textContent(){return this.children.map(x=>typeof x==='string'?x:x.textContent).join('')}
 append(...xs){this.children.push(...xs)}
 replaceChildren(...xs){this.children=[...xs]}
 hasChildNodes(){return this.children.length>0}
 addEventListener(k,fn){this.handlers[k]=fn}
 click(){if(this.onclick)this.onclick()}
 toggle(){this.open=!this.open;this.handlers.toggle?.()}
 tags(tag){return this.children.flatMap(x=>typeof x==='string'?[]:[...(x.tag===tag?[x]:[]),...x.tags(tag)])}
}
const elems={};
const $=id=>elems[id]??=new El('div');
const sandbox={TextDecoder,docs,occ,rows,$,active:{},context:()=>{},title:id=>docs[id].slice(0,3).join('')+' 篇 · #'+id,
 document:{createElement:tag=>new El(tag),createTextNode:t=>String(t)}};
vm.createContext(sandbox);
vm.runInContext(trace,sandbox);
const call=(value)=>vm.runInContext(value,sandbox);
const meta=call('sourceMeta');
assert.equal(Object.keys(meta).length,118);assert.equal(new Set(Object.values(meta).map(x=>x[0])).size,118);
assert.ok(Object.values(meta).every(x=>/^gaokao_\d{4}_paper\d+_p\d+_\w*\.txt$/.test(x[0])));
const researcher=rows.lemma.find(r=>r[0]==='researcher'&&r[1]==='NOUN');
assert.equal(researcher[2],25);
sandbox.ids=researcher[6];
call('traceContext(ids)');
const sections=$('contexts').children;
const articleId=Number(sections[0].dataset.sourceId);
const otherId=Number(sections[1].dataset.sourceId);
const invalidId=Number(Object.keys(meta).find(x=>![articleId,otherId].includes(+x)));
assert.ok(sections[0].textContent.includes(meta[articleId][0]));
assert.ok(sections[0].textContent.includes('未关联本地原文'));
assert.equal(sections[0].tags('a').length,1);
assert.ok(sections[0].tags('a')[0].href.startsWith('https://www.baidu.com/s?wd='));
const forms=researcher[6].filter(i=>occ[i][0]===articleId).map(i=>occ[i][1]);
const term=forms[0];
const content=`TRACE_TEST_ONLY ${term.toUpperCase()} ${term} ${term}ish <img src=x onerror=alert(1)>`;
function file(name,buffer){const bytes=Buffer.from(buffer);return {name,size:bytes.length,arrayBuffer:async()=>bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength)}}
async function load(files){sandbox.input={files,value:'chosen'};await call('traceImport(input)')}
(async()=>{
 await load([file(meta[articleId][0],content),file(meta[otherId][0],'A second fictional passage.'),file('other.txt','ignore'),file(meta[invalidId][0],[255,255])]);
 assert.equal(call('localSources.size'),2);
 assert.ok($('trace-status').textContent.includes('无效文本 1'));
 call('traceContext(ids)');
 const local=$('contexts').children[0].tags('details')[0];local.toggle();
 const article=local.tags('article')[0];
 assert.equal(article.textContent,content);assert.equal(article.tags('mark').length,2);
 assert.equal(article.tags('img').length,0);
 // Literal punctuation escaping and boundary matching, exact text round trip.
 sandbox.special=new El('article');
 sandbox.specialText='C++ c++ish c++ and [a] [a]ish.';
 assert.equal(call("traceMark(special,specialText,['C++','[a]'])"),3);
 assert.equal(sandbox.special.textContent,sandbox.specialText);
 await load([file(meta[invalidId][0],'one'),file(meta[invalidId][0],'two')]);
 assert.ok($('trace-status').textContent.includes('重名冲突 1'));assert.equal(call('localSources.size'),2);
 call('traceClear()');assert.equal(call('localSources.size'),0);
 const privateDir=process.env.TRACE_PRIVATE_DIR;
 if(privateDir){
  const files=Object.values(meta).map(([filename])=>file(filename,fs.readFileSync(path.join(privateDir,filename))));
  await load(files);
  assert.equal(call('localSources.size'),118);
  call('traceContext(ids)');
  const actual=$('contexts').children[0].tags('details')[0];actual.toggle();
  const view=actual.tags('article')[0];
  assert.ok(view.tags('mark').length>=1);
  assert.ok(view.textContent===new TextDecoder('utf-8',{fatal:true}).decode(fs.readFileSync(path.join(privateDir,meta[articleId][0]))));
  // File source metadata, not text, is the only outbound query.
  assert.ok(!$('contexts').children[0].tags('a')[0].href.includes(encodeURIComponent(view.textContent)));
 }
 assert.ok(!/\b(fetch|XMLHttpRequest|localStorage|sessionStorage|sendBeacon)\s*[.(]/.test(trace));
 console.log('PASS generated HTML script syntax, 118 trace identifiers, matched forms, safe text nodes, import/clear/duplicate logic'+(privateDir?' and exact 118-file private corpus':''));
})().catch(error=>{console.error(error.message);process.exitCode=1});
