import hashlib,json
from pathlib import Path
r=Path(__file__).resolve().parent
m=json.loads((r/'WEBSITE_RELEASE.json').read_text())
assert set(m)=={str(p.relative_to(r)) for p in (r/'site').rglob('*') if p.is_file()}
for f,h in m.items():assert hashlib.sha256((r/f).read_bytes()).hexdigest()==h,f
s=json.loads((r/'SCIENTIFIC_SEAL.json').read_text())['files']
for f,h in s.items():assert hashlib.sha256((r/f).read_bytes()).hexdigest()==h,f
assert not any(p.suffix.lower() in ['.pdf','.bin'] for p in r.rglob('*') if '.git' not in p.parts)
print(json.dumps({'state':'passed','runtime_files':len(m),'scientific_seals':len(s)}))
