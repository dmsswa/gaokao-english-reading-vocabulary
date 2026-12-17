'use strict';
const {docs,occ,rows,links,topics,facets,totals}=JSON.parse(document.getElementById('dataset').textContent);
const [N,Y,F,R,M]=totals;
const $=id=>document.getElementById(id),esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const tags={NOUN:'名词',VERB:'动词',PROPN:'专有名词',ADJ:'形容词',ADV:'副词',PRON:'代词',ADP:'介词',DET:'限定词',AUX:'助动词',CCONJ:'并列连词',SCONJ:'从属连词',NUM:'数词',PART:'小品词',INTJ:'感叹词',X:'其他'};
const groupNames={};
const groupName=g=>groupNames[g]||tags[g]||g;
const multiple=x=>x==null?'—':x===0?'0×':x<0.005?'<0.005×':(x!==1&&x.toFixed(2)==='1.00'?(x>1?'>1':'<1'):x.toFixed(2))+'×';
const enabled=()=>unit()==='lemma'&&$('toggle').checked;
const fields=['出现次数','文章覆盖（篇）','年份覆盖（年）','单篇最高占比 %','文章覆盖率 %','年份覆盖率 %','相对外部词表倍数','去一年最低倍数'],labels=['次数','篇数','年数','单篇占比','文章覆盖率','年份覆盖率','相对外部词表','去一年最低'];
const pct=x=>(x*100).toFixed(1)+'%',values=r=>[r[2],r[3],r[4],100*r[5],100*r[3]/N,100*r[4]/Y,r[7]?.[4],r[7]?.[5]];
const unit=()=>$('unit').value,opts=(el,items)=>el.replaceChildren(...items.map(([v,t])=>new Option(t,v)));
let results=[],page=0,sort=3,dir=-1,filters=[],base='',description='',active,cp=0,subset=[];

const fields5=['band','cefr','theme','signal'],unique=a=>[...new Set(a.filter(x=>x!==''&&x!=null))],str=a=>unique(a).join('、')
const shortTopic=i=>{const [,t,p]=topics[i];return (p?p+' › ':'')+t}
const fullTopic=i=>shortTopic(i)+' ('+topics[i][0]+')'
function group5(el,label,items){
 const g=document.createElement('optgroup');g.label=label
 for(const [v,t] of items)g.append(new Option(t,v))
 el.append(g)
}
for(const [a,b,title] of [[1,3,'常见'],[4,9,'中频'],[10,25,'低频']]){
 group5($('band'),title+'词族',[[a+'-'+b,title+' · '+a+'K–'+b+'K'],...Array.from({length:b-a+1},(_,j)=>[a+j,(a+j)+'K'])])
}
$('band').append(new Option('未匹配词族','none'))
for(const [field,label] of [['Coreinventory1','主题 · 大项'],['Coreinventory2','主题 · 下位项'],['Threshold','概念 · Threshold']]){
 const items=topics.map((t,i)=>[i,shortTopic(i)]).filter(([i])=>topics[i][0]===field).sort((a,b)=>a[1].localeCompare(b[1],'zh'))
 group5($('theme'),label,items)
}
const lookup=new Map()
for(const u of ['form','lemma'])rows[u].forEach((r,j)=>lookup.set(r,facets[u][j]))
let selected5=[],resultLinks=new Map()
function clear5(){for(const k of fields5)$(k).selectedIndex=0}
function setup5(){
 selected5=fields5.map(k=>$(k).value);resultLinks.clear()
 $('scope5').textContent=(unit()==='form'?'按原文写法比较，合并各词性。':'按基本形式和词性比较。')+' 词表等级供参考。主题来自词表，同一词在文中的意思可能不同。'
 return fields5.map(k=>$(k).value?$(k).selectedOptions[0].textContent:'').filter(Boolean)
}
function matches5(r){
 const [b,c,t,s]=selected5,[ids,v]=lookup.get(r)
 if(s){
  const [f,d,g,h]=v
  if(!({freq:f*R>g*F,docs:d*M>h*N,both:f*R>g*F&&d*M>h*N,prior:v[6],none:!v.length})[s])return false
 }
 if(ids.some(i=>b==='none'&&links[i][2].length||c==='none'&&links[i][3].length||t==='none'&&links[i][6].length))return false
 const pass=ids.filter(i=>{
  const [,,bn,ce,,,ts]=links[i]
  if(b&&!(b==='none'?!bn.length:bn.some(([n])=>{const [a,z=a]=b.split('-').map(Number);return n>=a&&n<=z})))return false
  if(c==='none'&&ce.length||t==='none'&&ts.length||t==='yes'&&!ts.length)return false
  if(t&&!['none','yes'].includes(t)&&!ts.includes(+t))return false
  if(c&&c!=='none'||t&&t!=='none'){
   return ce.some(([level,a,z,h])=>{
    if(c&&level!==c)return false
    if(!t||t==='none')return true
    if(t==='yes')return a||z||h
    const [field,label,parent]=topics[+t]
    return field==='Coreinventory1'?a===label:field==='Threshold'?h===label:z===label&&a===parent
   })
  }
  return true
 })
 if(!pass.length)return false
 resultLinks.set(r,pass);return true
}
const matching=r=>resultLinks.get(r).map(i=>links[i])
function properties(r){
 const m=matching(r),s=lookup.get(r)[1],bn=m.flatMap(x=>x[2]),ce=m.flatMap(x=>x[3]),ts=unique(m.flatMap(x=>x[6]))
 const forms=str(m.map(x=>x[0])),lemmas=str(m.map(x=>x[1])),bands=str(bn.map(x=>x[0]+'K')),levels=str(ce.map(x=>x[0]))
 const [f,d,g,h]=s,fr=f*R>g*F,dr=d*M>h*N
 const direction=!s.length?'未比较':fr&&dr?'更频繁 · 覆盖更广':fr?'更频繁':dr?'覆盖更广':'未高于参考'
 return {m,s,bn,ce,ts,forms,lemmas,bands,levels,direction,note:str(m.map(x=>x[4]))}
}
const visibleHits=r=>matching(r).flatMap(x=>x[5]).sort((a,b)=>a-b)
function preview5(r){
 const {bands,levels,ts,direction,s,note}=properties(r)
 return '<div class="chips">'+[bands,levels,ts.length?shortTopic(selected5[2]!==''&&ts.includes(+selected5[2])?+selected5[2]:ts[0])+(ts.length>1?' +'+(ts.length-1):''):'',s[6]?'突出候选':'',note?'查看标注':''].filter(Boolean).map(t=>'<span>'+esc(t)+'</span>').join('')+'</div><small>'+direction+'</small>'
}
function explain5(r){
 const {m,s,bn,ce,ts,forms,lemmas,bands,levels,direction,note}=properties(r)
 const [f,d,g,h,ll,td,hit,pm,rpm]=s
 const line=(l,v)=>'<div><b>'+l+'</b>'+esc(v||'未匹配')+'</div>'
 const x=visibleHits(r),ys=unique(x.map(i=>docs[occ[i][0]][0])).sort()
 $('multi').innerHTML=line('基本形式',lemmas)+line('词条合计',r[2]+' 次 · '+r[3]+' 篇 · '+r[4]+' 年')+line('匹配写法',forms)+line('词族等级',str(bn.map(([n,w])=>w+' · '+n+'K')))+line('词表等级',str(ce.map(e=>e[4]+' · '+e[0])))+
 line('词表主题',ts.map(fullTopic).join('；')||'暂无标签')+(note?'<p class="warning">'+esc(note)+'。请结合原句判断，保留原始分析供核对。</p>':'')+
 '<div class="measure"><strong>和参考文本比　'+direction+'</strong>'+
 (s.length?'<p>'+(unit()==='form'?'同一拼写合并词性。':'按基本形式和词性合并。')+'每万词中，目标语料约 '+(pm/100).toFixed(2)+' 次，参考材料约 '+(rpm/100).toFixed(2)+' 次。</p><p>目标 '+d+'/'+N+' 篇（'+pct(d/N)+'），参考 '+h+'/'+M+' 篇（'+pct(h/M)+'）。</p><details><summary>查看比较依据</summary>目标 '+f+' 次，参考 '+g+' 次。词频差异 LL '+ll.toFixed(2)+'，覆盖差异 TD '+td.toFixed(2)+'。'+(hit?'进入探索候选。':'未进入探索候选。')+' 只描述这批材料，不预测考试。</details>':'<p>未能严格对齐的写法未参与比较。</p>')+'</div>'+
 '<div class="mapped">'+line('原文年份',ys.join('、'))+(x.length!==r[2]?'以下只显示符合分类的 '+x.length+' 处，表格数字为整个词条的统计。':'')+'</div>'
}
const header5=['匹配基本形式','匹配写法','词族头词及等级','词表等级','Coreinventory1','Coreinventory2','Threshold','标注提示','比较方向','比较口径','目标比较次数','目标比较篇数','参考次数','参考文本数','词频LL','覆盖TD','突出候选','目标每百万词','参考每百万词','Log-ratio','匹配位置数','匹配年份','匹配文章ID','映射ID','例句来源','原文例句']
function export5(r){
 const {s,bn,ce,forms,lemmas,direction,note}=properties(r),ids=visibleHits(r)
 const [a,b,e,u,v]=occ[ids[0]],chars=Array.from(docs[a][3]),part=(i,j)=>chars.slice(i,j).join('')
 const example=(part(u,b)+'【'+part(b,e)+'】'+part(e,v)).replace(/\s+/g,' ').trim()
 return [lemmas,forms,str(bn.map(x=>x[1]+'@'+x[0]+'K')), ...[0,1,2,3].map(i=>str(ce.map(e=>e[i]))),note,direction,s.length?(unit()==='form'?'同形合并词性':'基本形式与词性'):'',...(s.length?s:Array(10).fill('')),ids.length,str(ids.map(i=>docs[occ[i][0]][0]).sort()),str(ids.map(i=>occ[i][0])),str(resultLinks.get(r).map(i=>'M'+String(i+1).padStart(5,'0'))),title(a),example]
}



function positions(){
 $('compare').hidden=unit()!=='lemma';
 opts($('pos'),[['','全部词性'],...Object.entries(tags).map(([k,t])=>[k,t+' · '+k])]);
 $('coverage').textContent='每个词条按词性分列。';
}
function add(){
 const el=document.createElement('div');el.className='rule';
 el.innerHTML='<select aria-label="筛选指标"></select><input type="number" min="0" placeholder="最小值" aria-label="最小值">至<input type="number" min="0" placeholder="最大值" aria-label="最大值"><button class="link">删除</button><small role="alert"></small>';
 opts(el.firstChild,fields.slice(0,unit()==='lemma'?8:6).map((t,i)=>[i,t]));el.firstChild.value=[0,5,1,2,3,4].find(i=>![...$('rules').querySelectorAll('select')].some(e=>+e.value===i))??0;
 el.firstChild.oninput=()=>{if(+el.firstChild.value>=6)$('toggle').checked=true};
 el.querySelector('button').onclick=()=>{el.remove();update()};$('rules').append(el);update();el.firstChild.focus();
}
function setPreset(name){clear5();
 const oldQuery=$('query').value,oldMatch=$('match').selectedIndex;
 $('unit').value='lemma';positions();$('query').value=oldQuery;$('match').selectedIndex=oldMatch;
 $('rules').replaceChildren();$('logic').selectedIndex=0;
 const specs=name==='all'?[]:name==='spread'?[[1,5]]:name==='noun'?[[1,5],[6,2]]:[[1,5],[6,2],[7,2]];
 $('pos').value=(name==='spread'||name==='all')?'':'NOUN';$('toggle').checked=name!=='spread'&&name!=='all';
 for(const [k,v] of specs){
  add();const el=$('rules').lastElementChild;el.firstChild.value=String(k);el.querySelector('input').value=String(v);
 }
 update();
}
const pass=(v,[k,l,h])=>v[k]!=null&&v[k]>=l&&v[k]<=h;
function why(r){
 const v=values(r),parts=filters.filter(f=>pass(v,f)).map(([k])=>labels[k]+' '+(k>=6?multiple(v[k])+'（'+groupName(r[7][0])+'）':k>2?v[k].toFixed(1)+'%':v[k]));
 return [base,...parts].filter(Boolean).join(' · ')||'全部词条';
}
function update(){
 page=0;filters=[];let valid=true;
 $('logic').hidden=$('rules').childElementCount<2;
 for(const el of $('rules').children){
  const k=+el.firstChild.value,[a,b]=el.querySelectorAll('input'),l=a.value===''?0:+a.value,h=b.value===''?Infinity:+b.value;
  if(k>=6&&unit()==='lemma')$('toggle').checked=true;
  const percent=k>=3&&k<=5;
  for(const inp of [a,b]){inp.step=k>2?'any':'1';inp.max=percent?'100':''}
  const ok=a.validity.valid&&b.validity.valid&&l<=h;
  el.lastChild.textContent=ok?'':l>h?'下限不能高于上限':percent?'请输入 0–100':k>=6?'请输入非负倍数':'请输入非负整数';
  valid=valid&&ok;
  if(a.value||b.value)filters.push([k,l,h,labels[k]+' '+(a.value||'0')+'–'+(b.value||'不限')+(percent?' %':k>=6?' 倍':'')]);
 }
 const q=$('query').value.trim().toLowerCase(),p=$('pos').value,exact=$('match').selectedIndex,any=$('logic').selectedIndex;
 base=[q&&(exact?'等于 ':'包含 ')+q,p&&tags[p],...setup5()].filter(Boolean).join(' · ');
 description=[base,filters.map(f=>f[3]).join(any?' 或 ':' 且 ')].filter(Boolean).join(' 且（')+(base&&filters.length?'）':'')||'不限';
 results=valid?rows[unit()].filter(r=>{
  if(p&&p!==r[1]||q&&!(exact?r[0].toLowerCase()===q:r[0].toLowerCase().includes(q)))return false;
  if(!matches5(r))return false;const v=values(r);return !filters.length||filters[any?'some':'every'](f=>pass(v,f));
 }):[];
 $('status').textContent=unit()==='form'?'外部词频表倍数只用于基本形式。词族等级仍可用。':enabled()?
 '当前 '+results.filter(r=>r[7]?.[4]!=null).length+' 条可比较。逐年剔除取最低倍数。1× 表示同样常见，— 表示无法比较。'+(filters.some(f=>f[0]>=6)?' 倍数按未四舍五入的值筛选。':''):'';
 $('total').textContent=results.length;$('export').disabled=!results.length;order();
}
function order(){
 if(!enabled()&&sort>=6){sort=3;dir=-1}
 const value=r=>sort>=6?r[7]?.[sort-2]:r[sort];
 results.sort((a,b)=>{
  const x=value(a),y=value(b);
  if((x==null)!==(y==null))return x==null?1:-1;
  return (x==null?0:dir*(sort<2?x.localeCompare(y):x-y))||b[2]-a[2]||a[0].localeCompare(b[0]);
 });
 $('heads').innerHTML=['单词','词性','出现次数','文章覆盖','年份覆盖','单篇最高占比',...(enabled()?['相对外部词表','去一年最低']:[])].map((t,i)=>'<th '+(i===sort?'aria-sort="'+(dir>0?'ascending':'descending')+'"':'')+'><button onclick="change('+i+')">'+t+(i===sort?dir>0?' ↑':' ↓':' ↕')+'</button></th>').join('')+'<th>等级、主题与目标表现</th>';page=0;render();
}
function change(i){dir=sort===i?-dir:i<2?1:-1;sort=i;order()}
function refCells(r){
 if(!enabled())return '';
 const b=r[7],star=b&&groupNames[b[0]]&&b[4]!=null?'*':'';
 return [4,5].map(k=>'<td class="ratio">'+esc(multiple(b?.[k]))+star+'</td>').join('');
}
function render(){
 const n=results.length,start=page*25;
 $('list').innerHTML=results.slice(start,start+25).map(([t,p,f,d,y,m],i)=>'<tr tabindex="0" data-i="'+(start+i)+'"><td>'+esc(t)+'</td><td><span class="tag">'+tags[p]+'</span></td><td>'+f+'</td><td>'+d+' 篇 <small>'+pct(d/N)+'</small></td><td>'+y+' 年 <small>'+pct(y/Y)+'</small></td><td>'+pct(m)+'</td>'+refCells(results[start+i])+'<td>'+preview5(results[start+i])+'</td></tr>').join('')||'<tr><td colspan="9">没有匹配词条，请检查条件或重置。</td></tr>';
 $('range').textContent=n?(start+1)+'–'+Math.min(start+25,n)+' / '+n:'';$('page').textContent=(n?page+1:0)+' / '+Math.ceil(n/25);
 $('prev').disabled=!page;$('next').disabled=start+25>=n;
}
function counts(ids,key){
 const map=new Map();for(const i of ids){const k=key(occ[i]);map.set(k,(map.get(k)||0)+1)}return [...map];
}
const title=id=>docs[id].slice(0,3).join('')+' · #'+id;
function explainRef(r){
 if(unit()==='form')return '切换到词元模式可比较外部词频表。';
 const b=r[7];
 if(!b)return '外部词表未匹配到对应词元和词性，无法比较。';
 function block([g,n,e,rate,x,min]){
  const line=groupName(g)+'共 '+n+' 次。每百万词中，目标语料约 '+e.toFixed(2)+' 次，外部词表 约 '+rate+' 次。';
  if(rate===0)return line+'参考值为 0，无法计算倍数。';
  return '<b>相对外部词表 '+esc(multiple(x))+'　去一年最低 '+esc(multiple(min))+'</b><p>'+line+'</p>'+
  (x>1?(min==null?'年份不足，无法逐年剔除。':min>1?'去掉任意一年后，仍比外部词表中的频率高。':'去掉某一年后，就不再更常见。'):x<1?'本样本频率低于外部词表。':'两边的频率相同。');
 }
 return block(b)+(r[8]?'<details><summary>另看限定词和代词合并结果</summary>'+block(r[8])+'</details>':'')+
 '<p><small>外部词频表独立于参考文本。倍数只描述当前样本。</small></p>';
}
function openRow(index){
 active=results[index];const [t,p,f,d,y,m,ids]=active;explain5(active);const ids5=visibleHits(active);$('detail').querySelectorAll('details').forEach(d=>d.open=false);
 $('refinfo').innerHTML=explainRef(active);$('name').textContent=t;$('tag').textContent=tags[p]+' · '+p;
 $('info').textContent=(unit()==='lemma'?'词元':'词形')+' · '+f+' 次，覆盖 '+d+' 篇（'+pct(d/N)+'）、'+y+' 年（'+pct(y/Y)+'），单篇最高 '+Math.round(m*f)+' 次（'+pct(m)+'）。';
 $('info').append(document.createElement('br'),'原文写法　'+counts(ids,o=>o[5]).map(([s,n])=>s+' × '+n).join('，'));
 $('reason').textContent='筛选条件　'+description+'。入选依据　'+why(active);
 opts($('year'),[['','全部年份 · '+ids5.length+' 次'],...counts(ids5,o=>docs[o[0]][0]).sort((a,b)=>a[0]-b[0]).map(([k,n])=>[k,k+' 年 · '+n+' 次'])]);
 selectYear();$('detail').showModal();$('detail').scrollTop=0;
}
function selectYear(){
 subset=visibleHits(active).filter(i=>!$('year').value||docs[occ[i][0]][0]===+$('year').value);
 opts($('doc'),[['','全部文章 · '+subset.length+' 次'],...counts(subset,o=>o[0]).map(([id,n])=>[id,title(id)+' · '+n+' 次'])]);context(0);
}
function context(n){
 cp=n;const ids=subset.filter(i=>!$('doc').value||occ[i][0]===+$('doc').value);
 $('contexts').innerHTML=ids.slice(cp*5,cp*5+5).map(i=>{
  const [id,s,e,a,b]=occ[i],chars=Array.from(docs[id][3]),part=(x,y)=>esc(chars.slice(x,y).join(''));
  const hit='<mark>'+part(s,e)+'</mark>';
  return '<section><small>'+esc(title(id))+'</small><article>'+part(a,s)+hit+part(e,b)+'</article><details><summary>查看全文</summary><article>'+part(0,s)+hit+part(e)+'</article></details></section>';
 }).join('');
 $('cp').textContent=(cp+1)+' / '+Math.ceil(ids.length/5)+' 页 · '+ids.length+' 次';$('back').disabled=!cp;$('more').disabled=(cp+1)*5>=ids.length;
}
function refExport(r){
 const b=r[7],status=unit()==='form'?'词形不适用':!b?'未匹配':b[3]===0?'参考值为零':'可比较';
 return [unit()==='form'?'':'user rates',status,...(b||Array(6).fill('')).map(x=>x??'')];
}
function csv(){
 const data=[['单词','词性','词性代码','出现次数','文章覆盖数','文章覆盖率','年份覆盖数','年份覆盖率','单篇最高占比','入选依据','当前条件','统计单位','数据范围','工具版本','参考库','比较状态','比较词性','比较组次数','外部对比用目标每百万词','外部词表每百万词','相对外部词表倍数','去一年最低倍数',...header5],...results.map(r=>{
 const [t,p,f,d,y,m]=r;return [t,tags[p],p,f,d,d/N,y,y/Y,m,why(r),description,unit(),N+'篇 / '+Y+'年','0.5.0',...refExport(r),...export5(r)];
 })];
 return '\uFEFF'+data.map(line=>line.map(v=>'"'+(typeof v==='string'&&/^[\s\uFEFF]*[=+@-]/.test(v)?"'"+v:String(v)).replaceAll('"','""')+'"').join(',')).join('\r\n');
}
$('export').onclick=()=>{
 const url=URL.createObjectURL(new Blob([csv()],{type:'text/csv;charset=utf-8'})),a=document.createElement('a');
 a.href=url;a.download='vocabulary_'+unit()+'_'+results.length+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),3000)
};
$('help').onclick=()=>$('guide').showModal();
$('list').onclick=e=>{const tr=e.target.closest('[data-i]');if(tr)openRow(+tr.dataset.i)};
$('list').onkeydown=e=>{if(e.key==='Enter')e.target.click()};
$('prev').onclick=()=>turn(-1);$('next').onclick=()=>turn(1);
function turn(delta){page+=delta;render();$('summary').scrollIntoView()}
$('year').onchange=selectYear;$('doc').onchange=()=>context(0);
$('back').onclick=()=>{context(cp-1);$('detail').scrollTop=0};$('more').onclick=()=>{context(cp+1);$('detail').scrollTop=0};
$('add').onclick=add;
document.querySelectorAll('[data-preset]').forEach(button=>button.onclick=()=>setPreset(button.dataset.preset));
$('reset').onclick=()=>{clear5();
 $('toggle').checked=false;$('rules').replaceChildren();$('query').value='';for(const k of ['unit','logic','match'])$(k).selectedIndex=0;
 sort=3;dir=-1;positions();update();
};
$('filters').oninput=e=>{if(e.target===$('unit')){
  const old=$('pos').value;positions();$('pos').value=old;
  for(const el of [...$('rules').children]){
   const select=el.firstChild,k=+select.value;
   if(unit()==='form'&&k>=6){el.remove();continue}
   opts(select,fields.slice(0,unit()==='lemma'?8:6).map((t,i)=>[i,t]));select.value=k;
  }
 }
 if(e.target===$('toggle')&&!e.target.checked){
  for(const el of [...$('rules').children])if(+el.firstChild.value>=6)el.remove();
 }
 update()};
positions();update();
