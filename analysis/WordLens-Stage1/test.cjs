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
}
