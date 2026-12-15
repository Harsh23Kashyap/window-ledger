import gzip,json,sys
from pathlib import Path
r=Path(sys.argv[1]);original=Path('first-run')
assert gzip.decompress((r/'transitions.jsonl.gz').read_bytes())==gzip.decompress((original/'transitions.jsonl.gz').read_bytes())
a=json.loads((r/'summary.json').read_text());b=json.loads((original/'summary.json').read_text())
assert a['traces']==b['traces'] and a['arms']==b['arms'] and a['scope']==b['scope']
for f in ['terminal.json','independent-validation.json']:assert (r/f).read_bytes()==(original/f).read_bytes()
report={'state':'passed','all_decompressed_transitions_equal':True,'all_scientific_counts_equal':True,'compression_bytes_equal':(r/'transitions.jsonl.gz').read_bytes()==(original/'transitions.jsonl.gz').read_bytes()}
(r/'comparison.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
