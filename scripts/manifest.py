"""Regenerate the package manifest from staged Git blobs, without local inputs."""
import hashlib
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parents[1]
files = subprocess.check_output(['git','ls-files','--stage','-z'],cwd=root)
rows = ['path\tbytes\tsha256']
with subprocess.Popen(['git','cat-file','--batch'],cwd=root,stdin=subprocess.PIPE,
                      stdout=subprocess.PIPE) as git:
    for record in files.decode().strip('\0').split('\0'):
        meta, name = record.split('\t',1)
        mode, oid, stage = meta.split()
        if stage!='0' or mode not in ('100644','100755'):
            raise ValueError(name)
        if name=='MANIFEST.tsv':
            rows.append('MANIFEST.tsv\t-\t-')
            continue
        git.stdin.write((oid+'\n').encode())
        git.stdin.flush()
        _, kind, size = git.stdout.readline().split()
        data = git.stdout.read(int(size))
        assert kind==b'blob' and len(data)==int(size) and git.stdout.read(1)==b'\n'
        rows.append(f'{name}\t{len(data)}\t{hashlib.sha256(data).hexdigest()}')
    git.stdin.close()
(root/'MANIFEST.tsv').write_bytes(('\n'.join(rows)+'\n').encode())
