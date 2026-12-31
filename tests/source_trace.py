"""Exercise trace feature through the real built site in offline Chromium."""
import csv
import os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect

root=Path(__file__).resolve().parents[1]
url=(root/'site/index.html').as_uri()
with (root/'data/core/v05/target_manifest.csv').open(encoding='utf-8-sig',newline='') as f:
    names={int(r['passage_id']):r['filename'] for r in csv.DictReader(f)}

def make_file(name,text):
    return dict(name=name,mimeType='text/plain',buffer=text.encode('utf8') if isinstance(text,str) else text)

def select_word(page,word):
    page.locator('#reset').click()
    if page.locator('#advanced').get_attribute('open') is None:page.locator('#advanced summary').click()
    page.locator('#query').fill(word)
    page.locator('#match').select_option(label='完全匹配')
    page.locator('#pos').select_option('NOUN')
    expect(page.locator('#list tr[data-i]')).to_have_count(1)
    page.locator('#list tr[data-i]').click()

def check(browser,mobile):
    page=browser.new_page(offline=True, accept_downloads=True,
        viewport={'width':390 if mobile else 1360,'height':844 if mobile else 900},
        is_mobile=mobile,has_touch=mobile)
    page.set_default_timeout(12000)
    errors=[];http=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    page.on('request',lambda req:http.append(req.url) if req.url.startswith('http') else None)
    page.goto(url,timeout=60000)
    expect(page.locator('#total')).to_have_text('4774')
    assert page.evaluate('Object.keys(sourceMeta).length')==118
    assert page.evaluate('new Set(Object.values(sourceMeta).map(x=>x[0])).size')==118
    select_word(page,'researcher')
    sections=page.locator('#contexts section')
    assert sections.count()>1
    ids=list(map(int,sections.evaluate_all('nodes=>nodes.map(x=>x.dataset.sourceId)')))
    first,second=ids[:2]
    expect(sections.nth(0).locator('code')).to_have_text(names[first])
    expect(sections.nth(0)).to_contain_text('原项目卷号')
    assert sections.nth(0).locator('a').get_attribute('href').startswith('https://www.baidu.com/s?wd=')
    assert sections.nth(0).locator('a').get_attribute('rel')=='noopener noreferrer'
    expect(sections.nth(0)).to_contain_text('未关联本地原文')
    assert page.locator('#contexts mark').count()==0
    # Two matching UTF-8 texts, one unrecognized filename, one invalid UTF-8.
    third=ids[2] if len(ids)>2 else next(x for x in names if x not in [first,second])
    synthetic='INTERNAL_TRACE_ONLY researchers RESEARCHER researcherish <img src=x onerror=alert(1)>'
    visible=page.evaluate('(id)=>[...new Set(subset.filter(i=>occ[i][0]===id).map(i=>occ[i][1].toLowerCase()))]',first)
    target=visible[0]
    synthetic=f'INTERNAL_TRACE_ONLY {target.upper()} {target} {target}ish <img src=x onerror=alert(1)>'
    page.locator('#trace-file-input').set_input_files([
        make_file(names[first],synthetic),
        make_file(names[second],f'另一个文本 {target}'),
        make_file('not-a-manifest.txt','ignore'),
        make_file(names[third],b'\xff\xff')])
    expect(page.locator('#trace-status')).to_contain_text('已关联 2/118')
    expect(page.locator('#trace-status')).to_contain_text('无效文本 1')
    sections.nth(0).locator('summary').click()
    expect(sections.nth(0).locator('article')).to_have_text(synthetic)
    assert sections.nth(0).locator('mark').count()==2
    assert sections.nth(0).locator('article img').count()==0
    assert not http and not errors
    # Duplicate names are not accepted or allowed to take over existing data.
    page.locator('#trace-file-input').set_input_files([make_file(names[third],'different'),make_file(names[third],'other')])
    expect(page.locator('#trace-status')).to_contain_text('重名冲突 1')
    expect(page.locator('#trace-status')).to_contain_text('已关联 2/118')
    # Year and article filter remain functional; local text not included in CSV.
    page.locator('#doc').select_option(str(first))
    expect(sections).to_have_count(1)
    expect(sections.nth(0).locator('code')).to_have_text(names[first])
    page.locator('#detail header button').click()
    with page.expect_download() as d:page.locator('#export').click()
    path=d.value.path()
    exported=path.read_text('utf-8-sig')
    assert 'INTERNAL_TRACE_ONLY' not in exported and '<img' not in exported
    select_word(page,'researcher')
    expect(page.locator('#trace-status')).to_contain_text('已关联 2/118')
    page.locator('#trace-clear').click()
    expect(page.locator('#trace-status')).to_have_text('已清空本地原文。')
    assert page.locator('.trace-local').count()==0
    assert not page.evaluate('localSources.size')
    private=os.environ.get('TRACE_PRIVATE_DIR')
    if private:
        p=Path(private)
        assert all((p/name).is_file() for name in names.values())
        # Real folder import; original text is never printed or copied into public outputs.
        page.locator('#trace-folder-input').set_input_files(str(p))
        expect(page.locator('#trace-status')).to_contain_text('已关联 118/118')
        assert page.evaluate('localSources.size')==118
        sections.nth(0).locator('summary').click()
        doc=sections.nth(0).locator('article')
        expect(doc).not_to_be_empty()
        assert doc.locator('mark').count()>=1
        assert page.evaluate('document.querySelector("#contexts article").textContent===localSources.get(Number(document.querySelector("#contexts section").dataset.sourceId))')
    assert not http and not errors,(http,errors)
    if mobile:assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    page.reload(wait_until='load')
    assert page.evaluate('localSources.size')==0
    page.close()
    print('PASS trace', 'touch' if mobile else 'desktop', 'with private source folder' if private else 'synthetic sources')

if __name__=='__main__':
    with sync_playwright() as pw:
        options={'args':['--no-sandbox']}
        if os.getenv('TRACE_BROWSER_EXECUTABLE'):options['executable_path']=os.environ['TRACE_BROWSER_EXECUTABLE']
        browser=pw.chromium.launch(**options)
        try:
            for mobile in (False,True):check(browser,mobile)
        finally:browser.close()
