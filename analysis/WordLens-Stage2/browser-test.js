// Runs only when explicitly launched with #check. No network, no automatic download.
if(typeof location!=='undefined'&&location.hash==='#check'){
 const report=document.createElement('pre');
 report.style.cssText='background:white;padding:14px;white-space:pre-wrap';
 document.body.prepend(report);
 const checkUI=(ok,name)=>{if(!ok)throw Error(name);report.textContent+='通过 · '+name+'\n'};
 const input=(el,v)=>{el.value=v;el.dispatchEvent(new Event('input',{bubbles:true}))};
 const addMin=(i,v)=>{$('add').click();const row=$('rules').lastElementChild;input(row.querySelector('select'),i);input(row.querySelector('input'),v)};
 try{
  $('reset').click();checkUI($('total').textContent==='4774','初始词元');
  input($('pos'),'NOUN');$('toggle').click();addMin(1,5);addMin(6,2);
  checkUI($('total').textContent==='124','文章覆盖与倍数');
  addMin(7,2);checkUI($('total').textContent==='86'&&csv().split('\r\n').length===87,'去一年最低倍数与 CSV 行数');
  $('heads').querySelectorAll('button')[7].click();checkUI($('heads').children[7].ariaSort==='descending'||$('heads').children[7].getAttribute('aria-sort')==='descending','按最低倍数排序');
  $('logic').selectedIndex=1;$('logic').dispatchEvent(new Event('input',{bubbles:true}));
  checkUI(+$('total').textContent>124,'任一条件');
  $('reset').click();input($('query'),'wolf');input($('pos'),'NOUN');
  $('list').querySelector('tr').click();checkUI($('detail').open&&$('refinfo').textContent.includes('0×'),'名词 wolf 详情');
  $('more').click();checkUI($('cp').textContent.includes('2 / 3')&&/^(wolf|wolves)$/i.test($('contexts').querySelector('mark').textContent),'原文翻页与高亮');
  $('detail').close();input($('unit'),'form');checkUI($('list').querySelector('tr').children[2].textContent==='4','词形模式');
  $('reset').click();report.textContent+='页面自测结束。请另行点击导出，确认浏览器已保存文件。';
 }catch(err){report.textContent+='失败 · '+err.message}
 window.scrollTo(0,0)
}
