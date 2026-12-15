"""Run the frozen traces once and retain complete transition evidence."""
import collections
import gzip
import hashlib
import json
import platform
import subprocess
import sys
from pathlib import Path
from controller import Queue

ARMS = ('reference_heap', 'guarded_list', 'guarded_bitmap', 'overflow_window')


def main():
    target = Path(sys.argv[1] if len(sys.argv) > 1 else 'first-run')
    target.mkdir(exist_ok=False)
    freeze = json.loads(Path('INPUT_FREEZE.json').read_text())
    assert hashlib.sha256(Path('inputs.jsonl.gz').read_bytes()).hexdigest() == freeze['sha256']
    metadata = {'head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
                'python': sys.version, 'platform': platform.platform(), 'input_sha256': freeze['sha256']}
    (target / 'started.json').write_text(json.dumps(metadata, indent=2) + '\n')
    counts = {arm: collections.Counter() for arm in ARMS}
    trace_count = 0
    with gzip.open('inputs.jsonl.gz', 'rt') as source, (target / 'transitions.jsonl.gz').open('wb') as raw:
        with gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as out:
            for line in source:
                trace = json.loads(line)
                queues = {arm: [Queue(trace['span'], trace['capacity'], arm)
                                for _ in range(trace['tenants'])] for arm in ARMS}
                records = []
                for sequence, event in enumerate(trace['events']):
                    arms = {}
                    for arm in ARMS:
                        queue = queues[arm][event['tenant']]
                        result = queue.step(event, sequence)
                        queue.audit()
                        counts[arm][result['status']] += 1
                        arms[arm] = {'result': result, 'state': queue.snapshot()}
                    records.append(arms)
                assert all(not q.pending() for qs in queues.values() for q in qs)
                out.write((json.dumps({'id': trace['id'], 'events': records}, sort_keys=True,
                                      separators=(',', ':')) + '\n').encode())
                trace_count += 1
    assert trace_count == freeze['traces']
    summary = {'traces': trace_count, 'arms': counts,
               'transitions_sha256': hashlib.sha256((target / 'transitions.jsonl.gz').read_bytes()).hexdigest(),
               'scope': 'Authored serial functional traces; hardware performance not measured'}
    (target / 'summary.json').write_text(json.dumps(summary, indent=2, sort_keys=True) + '\n')
    (target / 'terminal.json').write_text(json.dumps({'state': 'complete', 'traces': trace_count}, indent=2) + '\n')
    print('Terminal complete:', trace_count)


if __name__ == '__main__': main()
