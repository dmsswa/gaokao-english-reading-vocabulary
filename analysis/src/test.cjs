const {chromium}=require('playwright'),fs=require('fs'),assert=require('node:assert/strict'),path=require('path')
const url=require('url').pathToFileURL(path.join(__dirname,'../高考英语阅读词汇筛选工具.html')).href
;(async()=>{
 const browser=await chromium.launch({channel:'msedge',headless:true})
 try{
 const p=await browser.newPage({offline:true,viewport:{width:1350,height:960}})
 let errors=[];p.on('pageerror',e=>{errors.push(e.message);console.log(e.message)})
 p.on('request',r=>{if(!r.url().startsWith('file:'))errors.push(r.url())})
 await p.goto(url)
 const count=async n=>assert.equal(await p.locator('#words button').count(),n)
 await count(45)
 console.log('Edge',browser.version(),await p.innerText('#entry'))
 if(process.env.SNAP)await p.screenshot({path:'work/screen.png'})
 for(let [i,n] of [1337,248,45].entries()){
 await p.locator('#paths button').nth(i).click();await count(n)
 const wait=p.waitForEvent('download');await p.click('#save')
 const d=await wait;const data=fs.readFileSync(await d.path(),'utf8')
 assert.equal(data.split('\r\n').length,n+1);assert(!data.includes('【'))
 console.log('CSV',d.suggestedFilename(),n)
 }
 await p.fill('#find','RESEARCHERS');await count(1)
 await p.click('#after');assert.match(await p.innerText('#where'),/^2 /)
 await p.selectOption('#when','2022');assert.match(await p.innerText('#sample'),/2022/)
 await p.click('#sample summary');assert(await p.isVisible('#sample details article'))
 await p.fill('#find','zzz999');await count(0);assert(await p.isDisabled('#save'))
 await p.click('#tools button');await p.selectOption('#kind','VERB');await p.selectOption('#min','10')
 assert(await p.evaluate(()=>visible.length>0&&visible.every(r=>r.pos==='VERB'&&r.docs>=10)))
 console.log('search, filter, year, navigation, full text OK')
 console.log('all entries',await p.evaluate(()=>{
 let seen=0
 for(let m of [0,1]){
 choose(m)
 visible.forEach((r,i)=>{
 if(m&&r.l)return
 pick(i)
 if(!document.querySelector('#sample mark')||!$('entry').innerText.includes('基本形式')||/undefined|NaN/.test($('entry').innerText))throw Error(r.item)
 seen++
 })
 }
 return seen
 }))
 await p.setViewportSize({width:390,height:844});await p.click('#paths button:last-child')
 assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
 await p.locator('#words button').nth(1).click()
 assert.equal(await p.innerText('#entry h3'),'explore')
 console.log('mobile 390px OK')
 await p.click('#home header button');assert.equal(await p.innerText('#total'),'4774')
 await p.goto(url+'#check');await p.reload()
 let log=await p.innerText('pre');console.log(log);assert(log.includes('页面自测结束'));assert.deepEqual(errors,[])
 console.log('offline, no external requests, no JS errors')
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
