import zipfile
from pathlib import Path

root = Path(__file__).resolve().parent.parent
dest = root / 'deliverables'
dest.mkdir(exist_ok=True)
archive = dest / 'laborwiki-prototype.zip'
allowed = ['laborwiki', 'data', 'wiki', 'web', 'notebooks', 'scripts', 'tests', 'docs']
with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
    for folder in allowed:
        for p in (root / folder).rglob('*'):
            if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ('.pyc',):
                z.write(p, p.relative_to(root))
    for name in ['README.md', 'requirements.txt', 'server.py']:
        z.write(root / name, name)
print(archive, archive.stat().st_size, 'bytes; excludes models/runtime/user conversations')
