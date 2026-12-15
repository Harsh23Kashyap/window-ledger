"""Project all sealed input/results into verified compressed replay shards."""
import gzip
import hashlib
import itertools
import json
from pathlib import Path


def encode(x): return json.dumps(x, sort_keys=True, separators=(',', ':')).encode()
def sha(x): return hashlib.sha256(x).hexdigest()

def main():
    seal = json.loads(Path('SCIENTIFIC_SEAL.json').read_text())['files']
    assert all(sha(Path(f).read_bytes()) == h for f, h in seal.items())
    target = Path('site/data'); target.mkdir(parents=True, exist_ok=True)
    index = []; batch = []; shards = {}; default = None
    def flush():
        if not batch: return
        name = f'traces-{len(shards):03d}.json.gz'
        body = gzip.compress(encode(batch), mtime=0)
        (target/name).write_bytes(body); shards[name] = sha(body)
        for item in index[-len(batch):]: item['shard'] = name
        batch.clear()
    with gzip.open('inputs.jsonl.gz','rt') as ins, gzip.open('first-run/transitions.jsonl.gz','rt') as outs:
        for a,b in itertools.zip_longest(ins,outs):
            assert a is not None and b is not None
            trace, result = json.loads(a), json.loads(b); assert trace['id'] == result['id']
            gains = []; losses = []
            for i,event in enumerate(result['events']):
                if trace['events'][i]['op'] != 'push': continue
                g = event['guarded_bitmap']['result']['status'] == 'accepted'
                o = event['overflow_window']['result']['status'] == 'accepted'
                if o and not g: gains.append(i)
                if g and not o: losses.append(i)
            entry = {k:trace[k] for k in ('id','cohort','span','capacity','tenants','input_events')}
            entry.update(gains=len(gains),losses=len(losses),steps=len(trace['events']))
            record = {'input':trace,'saved':result}; entry['sha256'] = sha(encode(record))
            index.append(entry);batch.append(record)
            if default is None and trace['cohort']=='long' and losses:
                default={'id':trace['id'],'step':losses[0],'selection':'Posthoc first long trace with a guarded-only admission; explanatory, not representative'}
            if len(batch) >= (8 if trace['cohort']=='long' else 128): flush()
    flush(); assert len(index)==26820 and default
    doc = {'traces':index,'shards':shards,'default':default,'analysis':json.loads(Path('ANALYSIS.json').read_text()),
           'source_hashes':{'inputs.jsonl.gz':sha(Path('inputs.jsonl.gz').read_bytes()),'transitions.jsonl.gz':sha(Path('first-run/transitions.jsonl.gz').read_bytes())}}
    body=encode(doc); (target/'index.json').write_bytes(body)
    compressed=gzip.compress(body,mtime=0); (target/'index.json.gz').write_bytes(compressed)
    Path('SITE_DATA.json').write_text(json.dumps({'traces':len(index),'shards':len(shards),'index_sha256':sha(body),'index_gzip_sha256':sha(compressed),'default':default},indent=2)+'\n')
    print(len(index),len(shards),default)

if __name__=='__main__':main()
