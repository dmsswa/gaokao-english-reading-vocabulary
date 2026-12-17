"""Exercise the published local file and a fresh build without networking."""
import csv
import json
import os
from pathlib import Path
import sys
import tempfile

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import build


def check_demo(page, tmp):
    page.goto((ROOT / "demo.html").as_uri())
    el = page.locator
    expect(el("#total")).to_have_text("58")
    el("#next").click()
    expect(el("#page")).to_have_text("2 / 3")
    el("#pos").select_option("NOUN")
    el("#band").select_option("2")
    el("#cefr").select_option("B1")
    el("#theme").select_option(label="校园水域")
    expect(el("#total")).to_have_text("2")
    el("#add").click()
    el("#rules input").first.fill("3")
    expect(el("#total")).to_have_text("1")
    el("#signal").select_option("both")
    el("#toggle").check()
    expect(el("#list td").first).to_have_text("pond")
    el("#list tr").click()
    expect(el("#multi")).to_contain_text("7 次 · 6 篇 · 3 年")
    expect(el("#contexts section > article mark").first).to_have_text("pond")
    el("#more").click()
    expect(el("#contexts section > article mark")).to_have_count(2)
    el("#year").select_option("2024")
    el("#doc").select_option("5")
    expect(el("#contexts section > article mark")).to_have_text("ponds")
    el("#contexts summary").click()
    expect(el("#contexts details article")).to_contain_text("wheels")
    page.keyboard.press("Escape")
    with page.expect_download() as dl:
        el("#export").click()
    path = tmp / "out.csv"
    dl.value.save_as(path)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        row, = reader
        assert len(set(reader.fieldnames)) == len(reader.fieldnames)
        assert None not in row and None not in row.values()
        assert row["单词"] == "pond" and row["出现次数"] == "7"
        assert row["词表等级"] == "B1" and row["词族头词及等级"] == "pond@2K"
        assert row["Coreinventory1"] == "校园水域" and "【pond】" in row["原文例句"]
        assert row["突出候选"] == "1" and float(row["去一年最低倍数"]) > 1
    el("#reset").click()
    el("#unit").select_option("form")
    el("#query").fill("ponds")
    expect(el("#list tr")).to_have_count(1)
    expect(el("#list td").nth(2)).to_have_text("2")
    el("#query").fill("zzz")
    expect(el("#export")).to_be_disabled()


def check_replacement(page, tmp):
    original = json.loads((build.DEMO / "corpus.json").read_text("utf-8-sig"))
    original["target"] = original["target"][:1]
    original["reference"] = original["reference"][:2]
    original["name"] = "</script><b>sample</b>"
    original["target"][0]["title"] = "<i>Diary</i>"
    (tmp / "corpus.json").write_text(json.dumps(original), encoding="utf-8")
    path = tmp / "other.html"
    path.write_bytes(build.render(build.analyze(tmp)).encode())
    page.goto(path.as_uri())
    page.fill("#query", "blue")
    page.click("#list tr")
    expect(page.locator("#multi")).to_contain_text("参考 1/2 篇（50.0%）")
    expect(page.locator("#contexts i")).to_have_count(0)
    expect(page.locator("#contexts section > article mark")).to_have_text("blue")


if __name__ == "__main__":
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        browser = pw.chromium.launch(channel=os.getenv("EVE_BROWSER"))
        print("Browser", browser.version)
        page = browser.new_page(offline=True, accept_downloads=True)
        page.set_default_timeout(5000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("request", lambda r: errors.append(r.url) if r.url.startswith("http") else None)
        check_demo(page, Path(tmp))
        check_replacement(page, Path(tmp))
        browser.close()
        assert not errors, errors
        print("PASS offline demo, combined filters, highlighting, CSV and replacement data")
