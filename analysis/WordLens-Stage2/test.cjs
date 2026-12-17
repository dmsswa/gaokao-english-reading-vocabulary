// Optional logic tests. Small test doubles only, no browser or dependencies.
const fs=require('node:fs'),assert=require('node:assert/strict');
const script=fs.readFileSync('WordLens.html','utf8').split('<script>')[1].split('</script>')[0];
const elements={};
function node(){return {value:'',selectedIndex:0,children:[],childElementCount:0,replaceChildren(...items){this.value=items[0]?.value||'';this.children=items},append(){},showModal(){},scrollIntoView(){}}}
const document={getElementById:id=>elements[id]??=node(),createElement:node};
function Option(t,v){this.value=v}
document.getElementById('unit').value='lemma';
new Function('document','Option','assert','fs',script+'\n('+suite.toString()+')()')(document,Option,assert,fs);
function suite(){
 assert.equal(results.length,4774);
 fs.writeFileSync('WordLens.csv',csv());
 $('next').onclick();assert.equal(page,1);$('prev').onclick();assert.equal(page,0);
 $('query').value='RESULT';$('match').selectedIndex=1;update();
 assert.deepEqual(results.map(r=>r[2]),[11,4]);change(2);change(2);assert.equal(results[0][2],4);
 $('pos').value='NOUN';update();assert.equal(results.length,1);
 openRow(0);assert.equal(subset.length,11);assert.equal($('year').children.length,10);
 $('year').value=$('year').children[1].value;selectYear();
 assert(subset.every(i=>docs[occ[i][0]][0]===+$('year').value));
 $('doc').value=$('doc').children[1].value;context(0);
 assert.equal($('cp').textContent,'1 / 1 页 · 1 次');assert.match($('contexts').innerHTML,/<mark>results?<\/mark>/i);
 $('query').value='wolf';update();openRow(0);assert.deepEqual(active.slice(2,6),[15,1,1,1]);
 $('more').onclick();assert.equal(cp,1);assert.match($('contexts').innerHTML,/<mark>(wolves|wolf)<\/mark>/i);
 $('unit').value='form';positions();update();assert.equal(results.find(r=>r[1]==='NOUN')[2],4);
 $('unit').value='lemma';positions();$('query').value='';$('match').selectedIndex=0;
 const rule=(k,a,b)=>({firstChild:{value:k},lastChild:{},querySelectorAll:()=>[a,b].map(value=>({value,validity:{valid:true}}))});
 $('rules').children=[rule(0,'10',''),rule(3,'','20')];update();
 assert(results.some(r=>r[0]==='result'));assert(!results.some(r=>r[0]==='wolf'));
 console.log('AND',results.length);fs.writeFileSync('example.csv',csv());
 $('logic').selectedIndex=1;update();console.log('OR',results.length);assert(results.some(r=>r[0]==='wolf'));
 $('logic').selectedIndex=0;$('rules').children=[rule(4,'9','10'),rule(5,'69','70'),rule(1,'11','11'),rule(2,'9','9')];update();
 assert(results.some(r=>r[0]==='result'));assert(results.every(r=>r[3]===11&&r[4]===9));
 $('rules').children=[rule(0,'9','4')];update();assert.equal(results.length,0);
 for(const o of occ)assert.equal(Array.from(docs[o[0]][3]).slice(o[1],o[2]).join(''),o[5]);
 console.log('PASS: search, POS, sorting, paging, year, passage, context, form, filters, offsets, CSV generation');
 $('rules').children=[];$('toggle').checked=true;$('pos').value='NOUN';update();
 const noun=t=>results.find(r=>r[0]===t);
 assert.equal(multiple(noun('expert')[7][4]),'3.41×');
 assert.equal(multiple(noun('hand')[7][4]),'0.46×');
 assert.equal(multiple(noun('wolf')[7][5]),'0×');
 assert(explainRef(noun('wolf')).includes('不再更常见'));
 assert.equal(noun('today')[7][4],null);
 for(const k of [6,7]){
  for(const direction of [-1,1]){
   change(k);assert.equal(dir,direction);
   const a=results.map(r=>values(r)[k]);
   assert(a.at(-1)==null&&a[0]!=null);
   for(let i=1;i<a.length;i++)assert(a[i]==null||(a[i-1]!=null&&direction*(a[i]-a[i-1])>=0));
  }
 }
 $('rules').children=[rule(1,'5',''),rule(6,'2','')];update();
 assert.equal(results.length,124);assert(noun('expert')&&!noun('hand'));
 $('rules').children.push(rule(7,'2',''));update();assert.equal(results.length,86);
 fs.writeFileSync('comparison.csv',csv());
 $('logic').selectedIndex=1;$('rules').children=[rule(6,'2',''),rule(1,'5','')];update();
 assert(noun('today')&&noun('wolf')&&noun('hand'));assert(!why(noun('today')).includes('BNC'));
 $('logic').selectedIndex=0;$('rules').children=[rule(7,'0','0')];update();
 assert(noun('wolf')&&!noun('today'));
 $('rules').children=[rule(6,'0','')];$('pos').value='';update();
 assert.equal(results.length,3762);assert(results.every(r=>r[7][3]>0));
 $('rules').children=[];update();
 assert.equal(results.filter(r=>!r[7]).length,533);
 assert.equal(results.filter(r=>r[7]?.[3]===0).length,479);
 for(const [w,p,g] of [['have','VERB','VERB_AUX'],['have','AUX','VERB_AUX'],['that','DET','DET_PRON'],['as','SCONJ','CONJ']]){
   assert.equal(results.find(r=>r[0]===w&&r[1]===p)[7][0],g);
 }
 assert(results.some(r=>r[8]&&r[7][0]==='PRON'));
 $('unit').value='form';positions();update();assert.equal(results.length,6470);assert(!enabled());
 assert(refExport(results[0]).includes('词形不适用'));
 console.log('PASS: BNC and LOO, both sort directions, 124 -> 86, OR, missing, rounded zero, exact zero, merged POS, form exclusion');
}
