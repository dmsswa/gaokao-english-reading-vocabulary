const {chromium}=require('playwright'),fs=require('fs'),assert=require('node:assert/strict'),path=require('path')
const url=require('url').pathToFileURL(path.join(__dirname,'../高考英语阅读词汇筛选工具_v0.5.html')).href
;(async()=>{
 const b=await chromium.launch({channel:'msedge',headless:true})
 try{
 const p=await b.newPage({offline:true,viewport:{width:1360,height:900}})
 const errors=[]
 p.setDefaultTimeout(6000)
 p.on('pageerror',e=>{errors.push(e.message);console.log(e.message)})
 p.on('request',r=>{if(!r.url().startsWith('file:'))errors.push(r.url())})
 await p.goto(url)
 const count=async n=>assert.equal(await p.innerText('#total'),String(n))
 const sel=(id,k)=>p.selectOption('#'+id,k),reset=()=>p.click('#reset')
 const topic=async(field,name)=>String(await p.evaluate(([f,t])=>topics.findIndex(a=>a[0]===f&&a[1]===t),[field,name]))
 await count(4774)
 const totals=await p.evaluate(()=>{
  const totals={}
  for(const u of ['lemma','form']){
   $('unit').value=u;positions()
   for(const k of ['band','cefr','theme']){
    for(const o of $(k).options){
     $(k).value=o.value;update()
     totals[[u,k,o.value].join('/')]=results.length
    }
    $(k).value=''
   }
  }
  $('reset').click()
  return totals
 })
 if(process.env.SNAP)fs.writeFileSync('work/v5/counts.json',JSON.stringify(totals))
 console.log('all selector counts',Object.keys(totals).length)
 await count(4774);console.log('Edge',b.version(),'offline')
 if(process.env.SNAP)await p.screenshot({path:'work/v5/desktop.png'})
 await sel('theme','yes');await count(834)
 await sel('theme',await topic('Coreinventory1','Education'));await count(69)
 await sel('theme',await topic('Threshold','Education'));await count(40)
 await sel('theme','none');await count(3940)
 await reset();await sel('band','none');await count(849)
 await reset();await sel('cefr','none');await count(1897)
 await reset();await sel('signal','prior');await count(286)
 console.log('unmatched, two Education categories, existing signals passed')
 await reset();await sel('band','2');await sel('cefr','B1');await sel('theme',await topic('Coreinventory1','Work and jobs'));await sel('signal','both')
 await sel('pos','NOUN')
 console.log('combined',await p.innerText('#total'),await p.evaluate(()=>results.map(r=>r[0])))
 await p.fill('#query','researcher');await count(1)
 await p.click('#list tr');assert.match(await p.innerText('#multi'),/research · 2K/)
 assert.match(await p.innerText('#multi'),/Work and jobs/)
 assert.match(await p.innerText('#multi'),/25 次/)
 assert.match(await p.innerText('#contexts mark:first-of-type >> nth=0'),/researcher/i)
 await sel('year','2022');assert.match(await p.innerText('#contexts'),/2022/)
 if(process.env.SNAP)await p.screenshot({path:'work/v5/detail.png'})
 await p.keyboard.press('Escape')
 const download=async(name,n)=>{
  const wait=p.waitForEvent('download');await p.click('#export')
  const d=await wait;const data=fs.readFileSync(await d.path(),'utf8')
  assert.equal(data.split('\r\n').length,n+1);assert(data.includes('Coreinventory2'))
  if(process.env.SNAP)fs.writeFileSync('work/v5/'+name+'.csv',data)
  console.log('download',name,n)
 }
 await download('combo',1)
 await sel('unit','form');console.log('form',await p.innerText('#total'));await count(2)
 await sel('match',{index:1});await p.fill('#query','researchers');await count(1);await download('form',1)
 await reset();await p.fill('#query','study');await sel('match',{index:1});await sel('cefr','A2');await count(1);assert.match(await p.innerText('#list'),/名词/)
 await sel('cefr','A1');await count(1);assert.match(await p.innerText('#list'),/动词/)
 await sel('theme','yes');await count(0);assert(await p.isDisabled('#export'))
 await reset();await p.click('#add');await p.fill('#rules input:first-of-type','10');await sel('signal','docs');await sel('band','1-3')
 assert(await p.evaluate(()=>results.length>0&&results.every(r=>r[2]>=10&&properties(r).bn.some(b=>b[0]<=3))))
 console.log('count + coverage + band group',await p.innerText('#total'))
 await p.click('#next');await p.click('#heads button');assert(await p.isDisabled('#prev'))
 await reset();await download('all',4774)
 await sel('band','25');await count(0)
 await sel('band','10-25');assert(+await p.innerText('#total')>0)
 await reset();await sel('theme',await topic('Coreinventory1','Education'));await sel('signal','prior');await count(11)
 await download('education',11)
 await reset();await sel('cefr','A2');await sel('match',{index:1});await p.fill('#query','be');await count(1)
 await p.click('#list tr');assert.match(await p.innerText('#multi'),/been/);assert.equal(await p.evaluate(()=>visibleHits(active).every(i=>occ[i][5].toLowerCase()==='been')),true)
 await p.keyboard.press('Escape');await reset()
 await sel('pos','NOUN');await sel('band','2');await p.check('#toggle');await p.click('#add');await p.selectOption('#rules select','6');await p.fill('#rules input:first-of-type','2')
 assert(await p.evaluate(()=>results.length&&results.every(r=>r[7][4]>=2&&properties(r).bn.some(b=>b[0]===2))))
 console.log('BNC comparison + family filter passed')
 await reset()
 await sel('unit','form');await count(6470);await sel('signal','none');await count(519)
 await reset();await p.setViewportSize({width:390,height:844})
 assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
 if(process.env.SNAP)await p.screenshot({path:'work/v5/mobile.png'})
 await sel('theme',await topic('Coreinventory2','Education'))
 await p.click('#list tr');assert(await p.isVisible('#multi'))
 console.log('mobile, nested topic OK')
 assert.deepEqual(errors,[]);console.log('PASS, no external requests or JS errors')
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
