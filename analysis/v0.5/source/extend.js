const [links,topics,facets]=__DATA__
const zh={
"Adjectives: personality, description, feelings":"性格、描述与感受","Arts":"艺术","Books and literature":"书籍与文学","Clothes":"服装","Collocation":"搭配","Colours":"颜色","Daily life":"日常生活","Dimensions":"尺寸","Education":"教育","Family life":"家庭生活","Film":"电影","Food and drink":"饮食","Free time, entertainment":"休闲娱乐","Health and body care":"健康与身体护理","Hobbies and lifestyles":"爱好与生活方式","Hobbies and pastimes":"兴趣与消遣","Holidays":"假日","House and home, environment":"居家与环境","Language":"语言","Leisure activities":"休闲活动","Media":"媒体","Nationalities and countries":"国籍与国家","News, lifestyles and current affairs":"新闻、生活方式与时事","Objects and rooms":"物品与房间","Personal identification":"个人身份","Personal information":"个人信息","Places":"地点","Relations with other people":"人际关系","Scientific development":"科学发展","Services":"服务","Shopping":"购物","Things in the town, shops and shopping":"城镇、商店与购物","Travel":"旅行","Travel and services vocab":"旅行与服务","Ways of travelling":"出行方式","Weather":"天气","Work and jobs":"工作与职业","Technical and legal language":"技术与法律用语","Idiomatic expressions":"惯用表达"}
const fields5=['band','cefr','theme','signal'],unique=a=>[...new Set(a.filter(x=>x!==''&&x!=null))],str=a=>unique(a).join('、')
const shortTopic=i=>{const [,t,p]=topics[i];return (p?zh[p]+' › ':'')+zh[t]}
const fullTopic=i=>{const [field,t,p]=topics[i];return shortTopic(i)+' · '+(p?p+' › ':'')+t+' ('+field+')'}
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
 const items=topics.map((t,i)=>[i,shortTopic(i)+' · '+t[1]]).filter(([i])=>topics[i][0]===field).sort((a,b)=>a[1].localeCompare(b[1],'zh'))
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
  if(!({freq:f*278097>g*31520,docs:d*1000>h*118,both:f*278097>g*31520&&d*1000>h*118,prior:v[6],none:!v.length})[s])return false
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
 const [f,d,g,h]=s,fr=f*278097>g*31520,dr=d*1000>h*118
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
 $('multi').innerHTML=line('基本形式',lemmas)+line('词条合计',r[2]+' 次 · '+r[3]+' 篇 · '+r[4]+' 年')+line('匹配写法',forms)+line('词族等级',str(bn.map(([n,w])=>w+' · '+n+'K')))+line('CEFR-J',str(ce.map(e=>e[4]+' · '+e[0])))+
 line('词表主题',ts.map(fullTopic).join('；')||'暂无官方标签')+(note?'<p class="warning">'+esc(note)+'。请结合原句判断，保留原始分析供核对。</p>':'')+
 '<div class="measure"><strong>和一般英语书面材料比　'+direction+'</strong>'+
 (s.length?'<p>'+(unit()==='form'?'同一拼写合并词性。':'按基本形式和词性合并。')+'每万词中，高考约 '+(pm/100).toFixed(2)+' 次，参考材料约 '+(rpm/100).toFixed(2)+' 次。</p><p>高考 '+d+'/118 篇（'+pct(d/118)+'），参考 '+h+'/1,000 段（'+pct(h/1000)+'）。</p><details><summary>查看比较依据</summary>高考 '+f+' 次，参考 '+g+' 次。词频差异 LL '+ll.toFixed(2)+'，覆盖差异 TD '+td.toFixed(2)+'。'+(hit?'进入研究的突出候选。':'未进入研究的突出候选。')+' 只描述这批材料，不预测考试。</details>':'<p>未能严格对齐的写法未参与比较。</p>')+'</div>'+
 '<div class="mapped">'+line('原文年份',ys.join('、'))+(x.length!==r[2]?'以下只显示符合分类的 '+x.length+' 处，表格数字为整个词条的统计。':'')+'</div>'
}
const header5=['匹配基本形式','匹配写法','词族头词及等级','CEFR-J','Coreinventory1','Coreinventory2','Threshold','标注提示','比较方向','比较口径','高考比较次数','高考比较篇数','MASC次数','MASC片段数','词频LL','覆盖TD','既有突出候选','高考每百万词','MASC每百万词','Log-ratio','匹配位置数','匹配年份','匹配文章ID','映射ID','例句来源','原文例句']
function export5(r){
 const {s,bn,ce,forms,lemmas,direction,note}=properties(r),ids=visibleHits(r)
 const [a,b,e,u,v]=occ[ids[0]],chars=Array.from(docs[a][3]),part=(i,j)=>chars.slice(i,j).join('')
 const example=(part(u,b)+'【'+part(b,e)+'】'+part(e,v)).replace(/\s+/g,' ').trim()
 return [lemmas,forms,str(bn.map(x=>x[1]+'@'+x[0]+'K')), ...[0,1,2,3].map(i=>str(ce.map(e=>e[i]))),note,direction,s.length?(unit()==='form'?'同形合并词性':'基本形式与词性'):'',...(s.length?s:Array(10).fill('')),ids.length,str(ids.map(i=>docs[occ[i][0]][0]).sort()),str(ids.map(i=>occ[i][0])),str(resultLinks.get(r).map(i=>'M'+String(i+1).padStart(5,'0'))),title(a),example]
}


