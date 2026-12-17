let mode=2,visible=[],current,hits=[],at=0
const groups=['学习者重要性','高考阅读特殊价值','两者重合']
const yearsOf=r=>[...new Set(r.ids.map(i=>docs[occ[i][0]][0]))].sort()
const displayPos=r=>r.item==='according to'?'短语':tags[r.pos]
function promptFor(r){
 if(r.item==='according to')return '试着找出 according to 后面的信息来源。'
 return r.learn_use?'试一试，'+r.learn_use+'。':quiz[r.pos]
}
const quiz={NOUN:'这个词指谁或什么？它和句中的动作有什么关系？',VERB:'谁做了什么？换成自己的话，能说清这个动作吗？',ADJ:'这个词说明了谁或什么的特点？',ADV:'这个词改变了哪个动作或描述的意思？'}
function home(){$('legacy').hidden=true;$('home').hidden=false;scrollTo(0,0)}
function free(){$('home').hidden=true;$('legacy').hidden=false;$('reset').click();scrollTo(0,0)}
function choose(m){
 mode=m
 Array.from($('paths').children).forEach((b,i)=>b.setAttribute('aria-pressed',i===m))
 $('find').value='';$('kind').value='';$('min').value='1';searchGroup()
}
function searchGroup(){
 const q=$('find').value.trim().toLowerCase(),p=$('kind').value
 visible=entries.filter(r=>[r.l,r.e,r.l&&r.e][mode]&&(!p||p===r.pos)&&+r.docs>=+$('min').value&&[r.item,r.lemma,r.forms.replace(/\(\d+\)/g,'')].some(s=>s.toLowerCase().includes(q)))
 if(!mode)visible.sort((a,b)=>b.docs-a.docs||b.years-a.years||a.item.localeCompare(b.item))
 $('tally').textContent=groups[mode]+' · '+visible.length+' 项'
 $('save').disabled=!visible.length
 $('words').innerHTML=visible.map((r,i)=>'<button onclick="pick('+i+',true)"><strong>'+esc(r.item)+'</strong><small>'+displayPos(r)+'</small><small>'+r.docs+' 篇</small></button>').join('')
 $('words').scrollTop=0
 if(visible.length)pick(0)
 else $('entry').innerHTML='<b>本组没有匹配的词。</b><p>试试缩短拼写、重置条件，或到“自由筛选全部词汇”中查找。</p>'
}
$('tools').oninput=searchGroup
function reason(r){
 let list=[]
 if(r.l)list.push('原文写法都属于以 '+r.head+' 为代表的常用词族。'+(+r.docs===1?'118 篇里只见于一篇，先读懂这一处即可。':+r.years===1?'几篇文章都来自同一年。':'在 '+r.years+' 个年份都能见到，可以换句再试。'))
 if(r.e){
 let f='按相同篇幅折算，出现次数更多',d='含这个词的篇章比例也更高（'+pct(+r.target_rate)+' 对 '+pct(+r.ref_rate)+'）'
 list.push('这批高考阅读与参考英语材料相比，'+(r.signal==='仅词频'?f:r.signal==='仅分布'?d.replace('也更高','更高'):f+'，'+d)+'。')
 }
 return list
}
function pick(n,jump=false){
 const r=current=visible[n]
 $('words').querySelector('[aria-current=true]')?.removeAttribute('aria-current')
 $('words').children[n].setAttribute('aria-current','true')
 const years=yearsOf(r)
 $('entry').innerHTML='<div class="bar"><h3>'+esc(r.item)+'</h3><span class="tag">'+displayPos(r)+'</span><span class="tag">'+(r.l&&r.e?'两者重合':groups[r.l?0:1])+'</span></div>'+
 '<p>基本形式 <b>'+esc(r.lemma)+'</b>　 ·　原文写法 '+esc(r.forms.replace(/\((\d+)\)/g,' ×$1　'))+'</p>'+
 '<p><b>'+r.docs+' 篇 · '+r.freq+' 次</b>　'+years.join('、')+' 年</p>'+
 '<h4>为什么推荐看这个词？</h4>'+reason(r).map((s,i)=>'<p><b>'+(r.l&&!i?'学习角度　':'高考阅读　')+'</b>'+esc(s)+'</p>').join('')+
 '<h4>读一读原句</h4><div class="sample" id="sample"></div><div class="bar"><select id="when" aria-label="按年份看原句"><option value="">全部年份</option>'+years.map(y=>'<option>'+y+'</option>').join('')+'</select><button id="before" onclick="sentence(at-1)">上一处</button><small id="where"></small><button id="after" onclick="sentence(at+1)">下一处</button></div>'+
 '<h4>值得再学吗？</h4><p>'+esc(promptFor(r))+' 能读懂就继续，拿不准就结合上下文查一查。</p>'+
 '<details><summary>查看统计与研究依据</summary><p>按推定基本形式与词性合并。自动标注可能有误。词族等级不代表个人掌握程度，统计差异也不能预测考题或决定背诵顺序。</p>'+
 '<p>学习筛选用 Nation BNC/COCA v2 的 2k、3k 词族。所有实见词形须唯一匹配同一头词。本项'+(r.l?'符合':'未通过')+'，词族 '+esc(r.head||'待核')+'，等级 '+esc(r.band||'待核')+'。</p>'+
 '<p>高考筛选要求至少 5 篇，且有向对数似然 LL（频率）或 TD（篇章分布）至少一项达到 3.84。本项'+(r.e?'符合，'+r.signal:'未通过')+'。高考 '+r.docs+'/118 篇，MASC 参考 '+r.ref_docs+'/1,057 个近等长片段。每百万词分别约 '+(+r.target_pm).toFixed(1)+' 和 '+(+r.ref_pm).toFixed(1)+' 次。</p>'+
 '<p>LL '+r.LL+'，TD '+r.TD+'。在 3,377 项中分别做多重比较校正后，q 值为 '+r.q_LL+'、'+r.q_TD+'。筛选采用校正前的探索门槛。'+esc(r.flags)+'</p></details>'
 $('when').onchange=()=>{hits=r.ids.filter(i=>!$('when').value||docs[occ[i][0]][0]==$('when').value);sentence(0)}
 $('when').onchange()
 if(jump&&innerWidth<=820)$('entry').scrollIntoView()
}
function sentence(n){
 at=n
 const [a,b,e,u,v]=occ[hits[n]],chars=Array.from(docs[a][3]),part=(s,t)=>esc(chars.slice(s,t).join('')),hit='<mark>'+part(b,e)+'</mark>'
 $('sample').innerHTML='<small>'+esc(title(a))+'</small><article>'+part(u,b)+hit+part(e,v)+'</article><details><summary>回到整篇文章</summary><article>'+part(0,b)+hit+part(e)+'</article></details>'
 $('where').textContent=(n+1)+' / '+hits.length
 $('before').disabled=!n;$('after').disabled=n===hits.length-1
}
$('save').onclick=()=>{
 const data=[['当前组','单词','基本形式','词性','学习候选','高考候选','原文写法及次数','篇数','年份','出现次数','推荐理由','词族等级','LL','TD'],...visible.map(r=>[groups[mode],r.item,r.lemma,tags[r.pos],r.l?'是':'否',r.e?'是':'否',r.forms,r.docs,yearsOf(r).join('、'),r.freq,reason(r).join(' '),r.band,r.LL,r.TD])]
 const body=data.map(row=>row.map(x=>'"'+String(x).replaceAll('"','""')+'"').join(',')).join('\r\n')
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob(['\uFEFF',body],{type:'text/csv;charset=utf-8'}));a.download=groups[mode]+'_'+visible.length+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)
}
choose(2)
