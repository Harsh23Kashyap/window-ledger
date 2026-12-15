"""Compare every public replay body to sealed first-run inputs and outcomes."""
import gzip
import hashlib
import json
from pathlib import Path

def digest(x):return hashlib.sha256(x).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()

def main():
 seal=json.loads(Path('SCIENTIFIC_SEAL.json').read_text())['files']
 assert all(digest(Path(f).read_bytes())==h for f,h in seal.items())
 doc=json.loads(Path('site/data/index.json').read_bytes());meta=json.loads(Path('SITE_DATA.json').read_text())
 assert digest(Path('site/data/index.json').read_bytes())==meta['index_sha256']
 assert f'content="{meta["index_gzip_sha256"]}"' in Path('site/index.html').read_text()
 assert set(p.name for p in Path('site/data').glob('traces-*.gz'))==set(doc['shards'])
 assert digest(Path('site/data/index.json.gz').read_bytes())==meta['index_gzip_sha256']
 assert gzip.decompress(Path('site/data/index.json.gz').read_bytes())==Path('site/data/index.json').read_bytes()
 public={}
 for name,h in doc['shards'].items():
  body=Path('site/data',name).read_bytes();assert digest(body)==h
  for record in json.loads(gzip.decompress(body)):
   name=record['input']['id'];assert name not in public;public[name]=record
 entries={x['id']:x for x in doc['traces']};assert len(entries)==len(public)==26820
 count=0
 with gzip.open('inputs.jsonl.gz','rt') as inputs,gzip.open('first-run/transitions.jsonl.gz','rt') as results:
  for a,b in zip(inputs,results,strict=True):
   trace, saved=json.loads(a),json.loads(b);name=trace['id'];record=public[name]
   assert record=={'input':trace,'saved':saved}
   assert digest(canonical(record))==entries[name]['sha256']
   count+=1
 assert doc['analysis']==json.loads(Path('ANALYSIS.json').read_text())
 assert count==26820
 print(f'All {count} complete input/result bodies equal sealed evidence; {len(doc["shards"])} shards verified')

if __name__=='__main__':main()
