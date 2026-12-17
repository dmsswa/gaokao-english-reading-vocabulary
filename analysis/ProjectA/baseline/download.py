import urllib.request as u,concurrent.futures as cf,pathlib
urls=['https://github.com/nancyide/anc-website/releases/download/datasets-2026-09-25/masc_500k_texts.zip','https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl','https://www.eapfoundation.com/vocab/general/bnccoca/download/xlsx/index.php']
def fetch(url):
 p=pathlib.Path('work')/('list.xlsx' if url==urls[2] else url.split('/')[-1])
 if p.exists() and p.stat().st_size:return
 try:
  data=u.urlopen(url,timeout=55).read()
  print(len(data),flush=True)
  p.write_bytes(data)
 except Exception as e:print(e)
with cf.ThreadPoolExecutor(3) as pool:list(pool.map(fetch,urls))
import hashlib
for f,expected in [('masc_500k_texts.zip','0c3f1fd3314ee5ec09830d6f6b217c19a6899d1cabd22c42264578c3348b2d01'),('list.xlsx','ffa12ecc6109c5ea4ecc1b80d9202c6e39b03feee55edc405b347135768bdcfe'),('en_core_web_sm-3.8.0-py3-none-any.whl','1932429db727d4bff3deed6b34cfc05df17794f4a52eeb26cf8928f7c1a0fb85')]:
 assert hashlib.sha256((pathlib.Path('work')/f).read_bytes()).hexdigest()==expected,f
