/* Source tracing: no original text in the public build; selected files stay in this page. */
const sourceMeta=@@SOURCE_META@@;
const sourceIdByName=new Map(Object.entries(sourceMeta).map(([id,meta])=>[meta[0],+id]));
const localSources=new Map();
let sourceBusy=false;

function traceEl(tag,text,className){
 const el=document.createElement(tag);
 if(text!=null)el.textContent=text;
 if(className)el.className=className;
 return el;
}
function traceSetBusy(value){
 sourceBusy=value;
 for(const id of ['trace-files','trace-folder','trace-clear'])$(id).disabled=value||(id==='trace-clear'&&!localSources.size);
}
async function traceImport(input){
 if(sourceBusy)return;
 const files=Array.from(input.files||[]);
 input.value='';
 if(!files.length)return;
 traceSetBusy(true);
 $('trace-status').textContent='正在读取所选文件…';
 const candidates=new Map(),duplicates=new Set();
 let ignored=0,invalid=0,loaded=0;
 for(const file of files){
  const id=sourceIdByName.get(file.name);
  if(id===undefined){ignored++;continue;}
  if(candidates.has(id)){duplicates.add(id);continue;}
  candidates.set(id,file);
 }
 for(const [id,file] of candidates){
  if(duplicates.has(id)||(localSources.has(id))){ignored++;continue;}
  // Only the exact known basename and a small UTF-8 text file may be loaded.
  if(file.size===0||file.size>256*1024){invalid++;continue;}
  try{
   const content=new TextDecoder('utf-8',{fatal:true}).decode(await file.arrayBuffer());
   if(!content.trim()||content.includes('\u0000')){invalid++;continue;}
   localSources.set(id,content);
   loaded++;
  }catch{invalid++;}
 }
 $('trace-status').textContent='已关联 '+localSources.size+'/'+Object.keys(sourceMeta).length+' 篇（本次新增 '+loaded+'，跳过 '+ignored+'，重名冲突 '+duplicates.size+'，无效文本 '+invalid+'）。关闭或刷新网页后需重新选择。';
 traceSetBusy(false);
 if(active)context();
}
function traceClear(){
 if(sourceBusy)return;
 localSources.clear();
 $('trace-status').textContent='已清空本地原文。';
 traceSetBusy(false);
 if(active)context();
}
function traceQuery(id){
 const [year,category,label]=docs[id];
 const paper=category.replace(/[（）]/g,'');
 return year+'年 '+(paper==='解析版'?'':paper+' ')+'高考英语试题 阅读理解 '+label+'篇';
}
function tracePaperAmbiguous(id){
 return docs[id][0]===2010||docs[id][1].includes('解析版');
}
function traceMark(article,content,forms){
 const safeTerms=[...new Set(forms.filter(Boolean))].sort((a,b)=>b.length-a.length)
  .map(term=>term.replace(/[.*+?^${}()|[\]\\]/g,'\\$&'));
 if(!safeTerms.length){article.textContent=content;return 0;}
 // Boundary checks use Unicode letters/numbers and leave the separator intact.
 const re=new RegExp('(^|[^\\p{L}\\p{N}_])('+safeTerms.join('|')+')(?=$|[^\\p{L}\\p{N}_])','giu');
 let previous=0,n=0;
 for(const match of content.matchAll(re)){
  const start=match.index+match[1].length;
  article.append(document.createTextNode(content.slice(previous,start)),traceEl('mark',match[2]));
  previous=start+match[2].length;n++;
 }
 article.append(document.createTextNode(content.slice(previous)));
 return n;
}
function traceContext(ids){
 const groups=new Map();
 for(const i of ids){
  const id=occ[i][0],surface=occ[i][1];
  if(!groups.has(id))groups.set(id,{n:0,forms:new Set()});
  const row=groups.get(id);row.n++;row.forms.add(surface);
 }
 const sections=[];
 for(const [id,{n,forms}] of [...groups].sort((a,b)=>a[0]-b[0])){
  const section=traceEl('section');
  section.dataset.sourceId=id;
  section.append(traceEl('strong',title(id)+' · '+n+' 次'));
  const meta=sourceMeta[id];
  const identifier=traceEl('p',null,'trace-identifier');
  identifier.append('原项目卷号 #'+meta[1]+'；文件：',traceEl('code',meta[0]));
  section.append(identifier);
  if(tracePaperAmbiguous(id))section.append(traceEl('small','原档卷别标注尚未独立核对，请以原卷为准。'));
  const lookup=traceEl('a','检索试卷（非已核验原文）','trace-search');
  // This is explicitly a search, not an asserted mapping to an external paper.
  // Only bibliographic information enters the URL; imported text never does.
  lookup.href='https://www.baidu.com/s?wd='+encodeURIComponent(traceQuery(id));
  lookup.target='_blank';lookup.rel='noopener noreferrer';lookup.referrerPolicy='no-referrer';
  const query=traceEl('p',null,'trace-identifier');
  query.append('检索词：'+traceQuery(id)+' ',lookup);
  section.append(query);
  if(localSources.has(id)){
   const view=traceEl('details',null,'trace-local');
   const summary=traceEl('summary','查看本地原文');
   const hint=traceEl('small','按文件名关联。文本版本未由工具独立核验；高亮为当前匹配写法，不区分词性，可能与上方统计次数不同。');
   const result=traceEl('p',null,'trace-identifier');
   const article=traceEl('article');
   view.append(summary,hint,result,article);
   // Materialize user text only when expanded, and only as text/mark nodes.
   view.addEventListener('toggle',()=>{
    if(view.open&&!article.hasChildNodes()&&localSources.has(id)){
     const hits=traceMark(article,localSources.get(id),[...forms]);
     result.textContent='本地文本找到 '+hits+' 处写法'+(hits?'。':'，请核对文件版本或拼写。');
    }
   });
   section.append(view);
  }else section.append(traceEl('small','未关联本地原文。上方选择原项目 TXT 文件即可查看。'));
  sections.push(section);
 }
 $('contexts').replaceChildren(...sections);
}
$('trace-files').onclick=()=>$('trace-file-input').click();
$('trace-file-input').onchange=()=>traceImport($('trace-file-input'));
$('trace-folder').hidden=!('webkitdirectory' in $('trace-folder-input'));
$('trace-folder').onclick=()=>$('trace-folder-input').click();
$('trace-folder-input').onchange=()=>traceImport($('trace-folder-input'));
$('trace-clear').onclick=traceClear;
traceSetBusy(false);
