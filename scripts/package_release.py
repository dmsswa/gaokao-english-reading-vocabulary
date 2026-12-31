"""Package an exact, clean public Git commit; never import private inputs."""
from pathlib import Path
from hashlib import sha256
import subprocess, sys, zipfile

root = Path(__file__).resolve().parents[1]
out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=True)
ref = sys.argv[2] if len(sys.argv) > 2 else 'HEAD'
commit = subprocess.check_output(['git','rev-parse',ref],cwd=root,text=True).strip()
def blob(path):
    return subprocess.check_output(['git','show',commit+':'+path],cwd=root)

html = blob('site/index.html')
notice_paths = ('DATA_LICENSES.md','THIRD_PARTY_NOTICES.md')
notices = {p:blob(p) for p in notice_paths}
html_name = out/'gaokao-vocabulary.html'
research = out/'research.zip'
sqlite = out/'public.sqlite.zip'
html_name.write_bytes(html)
subprocess.run(['git','archive','--format=zip','-o',str(research),commit],cwd=root,check=True)
sqlite.write_bytes(blob('database/sqlite/public.sqlite.zip'))
with zipfile.ZipFile(sqlite) as z:
    assert z.namelist() == ['public.sqlite']
    original_sha = sha256(z.read('public.sqlite')).hexdigest()
with zipfile.ZipFile(sqlite,'a',compression=zipfile.ZIP_DEFLATED) as z:
    for p,content in notices.items():
        z.writestr(p,content)
with zipfile.ZipFile(sqlite) as z:
    assert set(z.namelist()) == {'public.sqlite',*notice_paths}
    assert z.testzip() is None and sha256(z.read('public.sqlite')).hexdigest() == original_sha
    assert all(z.read(p)==content for p,content in notices.items())
with zipfile.ZipFile(research) as z:
    assert z.testzip() is None
    assert z.read('site/index.html') == html and all(z.read(p)==v for p,v in notices.items())
    assert z.read('database/sqlite/public.sqlite.zip') == blob('database/sqlite/public.sqlite.zip')
for file in (html_name,research,sqlite):
    print(f'{sha256(file.read_bytes()).hexdigest()}  {file.name}')
print('PASS exact commit and release asset contents; unchanged SQLite:', original_sha)
