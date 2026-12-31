"""Offline acceptance for the actual public v0.5, separate from the six-text demo."""
import os,csv,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright,expect

root=Path(__file__).resolve().parents[1]
url=os.environ.get("PUBLIC_URL",(root/'site/index.html').as_uri())


def check(browser, mobile, tmp):
    page=browser.new_page(offline=url.startswith('file:'),accept_downloads=True,
                          viewport=dict(width=390 if mobile else 1360,height=844 if mobile else 900),
                          is_mobile=mobile,has_touch=mobile)
    errors=[]
    page.on("pageerror",lambda error: errors.append(str(error)))
    page.on("request",lambda req: errors.append(req.url) if url.startswith('file:') and req.url.startswith('http') else None)
    page.set_default_timeout(6500)
    if browser.browser_type.name=="webkit" and url.startswith("file:"):
        page.set_content((root/"site/index.html").read_text("utf8"))
    else:
        page.goto(url,timeout=90000)
    el=page.locator
    def count(n):expect(el('#total')).to_have_text(str(n))
    def sel(key,val):el('#'+key).select_option(val)
    def topic(field, name):
        return str(page.evaluate("([f,n])=>topics.findIndex(x=>x[0]===f&&x[1]===n)",[field,name]))
    def export(n):
        with page.expect_download() as ev:
            el('#export').click()
        path=Path(tmp)/'saved.csv'
        ev.value.save_as(path)
        with path.open(encoding='utf-8-sig',newline='') as f:
            rows=list(csv.DictReader(f))
        assert len(rows)==n and all(None not in x and None not in x.values() for x in rows)
        assert not {'原文例句','例句来源','原文窗口'} & rows[0].keys()
        for row in rows:
            notice=row['CEFR-J 来源与使用条件']
            assert 'CEFR-J Wordlist 1.6' in notice and 'Yukio Tono' in notice
            assert 'https://www.cefr-j.org/data/CEFRJ_wordlist_ver1.6.zip' in notice
            assert 'CEFR-J 项目不为本工具背书，不监督或推荐本工具' in notice
            assert '不得出售包含该数据的数据集' in notice and '商业应用须登记' in notice
            assert row['数据许可'].endswith('/DATA_LICENSES.md')
        return rows
    count(4774)
    el('#advanced summary').click()
    el('#metric-toggle').click()
    expect(el('main p.note').filter(has_text='CEFR-J Wordlist 1.6')).to_contain_text('CEFR-J 项目不为本工具背书，不监督或推荐本工具')
    expect(el('main a[href="https://www.cefr-j.org/data/CEFRJ_wordlist_ver1.6.zip"]')).to_have_count(1)
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    for order in ("descending","ascending"):
        el("#heads button").nth(2).click()
        expect(el("#heads th").nth(2)).to_have_attribute("aria-sort",order)
        values=[int(x) for x in el("#list td:nth-child(3)").all_text_contents()]
        assert values==sorted(values,reverse=order=="descending")
    el("#next").click()
    expect(el("#prev")).to_be_enabled()
    el("#reset").click()
    sel('theme','yes');count(834)
    sel('theme',topic('Coreinventory1','Education'));count(69)
    sel('theme',topic('Threshold','Education'));count(40)
    el('#reset').click();sel('band','none');count(849)
    el('#reset').click();sel('cefr','none');count(1897)
    el('#reset').click();sel('signal','prior');count(286)
    el('#reset').click()
    for name,val in [('band','2'),('cefr','B1'),('theme',topic('Coreinventory1','Work and jobs')),('signal','both'),('pos','NOUN')]:
        sel(name,val)
    el('#query').fill('researcher');count(1)
    el('#add').click();el('#rules input').first.fill('26');count(0)
    el('#rules input').first.fill('25');count(1)
    el('#rules button').click()
    if mobile:el('#list tr td').first.tap()
    else:el('#list tr').click()
    expect(el('#multi')).to_contain_text('research · 2K')
    expect(el('#multi')).to_contain_text('Work and jobs')
    sel('year','2022')
    expect(el('#contexts')).to_contain_text('2022')
    assert el('#contexts mark').count()==0
    el('#detail header button').click()
    r=export(1)[0]
    assert r['单词']=='researcher' and r['出现次数']=='25' and r['CEFR-J']=='B1'
    sel('unit','form');count(2)
    el('#reset').click();sel('unit','form');count(6470)
    el('#reset').click()
    if not mobile:export(4774)
    assert not errors,errors
    print('PASS',browser.browser_type.name,browser.version,'touch' if mobile else 'desktop',url.split(':')[0])
    browser.close()


if __name__=="__main__":
    with sync_playwright() as p,tempfile.TemporaryDirectory() as tmp:
        for mobile in (False,True):
            check(p.chromium.launch(channel=os.getenv('EVE_BROWSER')),mobile,tmp)
        if os.getenv('CHECK_WEBKIT'):
            check(p.webkit.launch(proxy={'server':os.environ['TEST_PROXY']} if os.getenv('TEST_PROXY') else None),True,tmp)


