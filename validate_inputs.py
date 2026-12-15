"""Independently reconstruct each frozen trace from the protocol, without imports."""
import gzip
import hashlib
import json
from pathlib import Path


def audit():
    counts = {'exhaustive': 0, 'long': 0}
    seen = set()
    with gzip.open('inputs.jsonl.gz', 'rt') as source:
        for line in source:
            t = json.loads(line)
            name = t['id']
            assert name not in seen
            seen.add(name)
            p, n, nt = t['span'], t['capacity'], t['tenants']
            expected = []
            if t['cohort'] == 'exhaustive':
                assert p in (4, 8) and n in (3, 7) and nt == 1
                prefix = f'exhaustive-{p}-{n}-'
                assert name.startswith(prefix)
                word = name[len(prefix):]
                assert len(word) == 4 and all(c in '012345678' for c in word)
                values = [-1, 0, 1, p-1, p, 2*p-1, 2*p, 4*p+1]
                for c in word:
                    expected.append({'op': 'pop', 'tenant': 0} if c == '8' else
                                    {'op': 'push', 'tenant': 0, 'priority': values[int(c)]})
                assert t['input_events'] == 4
            else:
                assert t['cohort'] == 'long'
                assert p in (4, 8, 16) and n in (7, 15, 31) and nt in (1, 2)
                w, seed = t['workload'], t['seed']
                assert w in ('monotone', 'bursty', 'boundary', 'late') and seed in range(8)
                assert name == f'long-{p}-{n}-{nt}-{w}-{seed}' and t['input_events'] == 128
                clocks = {tenant: 0 for tenant in range(nt)}
                for i in range(128):
                    def sample(field):
                        text = '|'.join(map(str, ['rolling-window-v1', p, n, nt, w, seed, i, field]))
                        return int(hashlib.sha256(text.encode('utf-8')).hexdigest()[:16], 16)
                    tenant = sample('tenant') % nt
                    e = {'op': 'pop', 'tenant': tenant}
                    if sample('kind') % 4 != 0:
                        clocks[tenant] += sample('step') % 3
                        c, z = clocks[tenant], sample('offset')
                        if w == 'monotone': d = c
                        elif w == 'bursty': d = c + z % (8*p)
                        elif w == 'late': d = max(0, c-z % (4*p))
                        else: d = c-c % p + [-1, 0, 1, p-1, p, 2*p-1, 2*p, 4*p+1][z % 8]
                        e = {'op': 'push', 'tenant': tenant, 'priority': d}
                    expected.append(e)
            for tenant in range(nt):
                expected.extend({'op': 'pop', 'tenant': tenant} for _ in range(n+1))
            assert t['events'] == expected, name
            counts[t['cohort']] += 1
    assert counts == {'exhaustive': 26244, 'long': 576}
    # Membership and unique cardinality establish complete exhaustive coverage.
    result = {'state': 'passed', 'cohorts': counts, 'unique_traces': len(seen),
              'independent_reconstruction': True, 'generator_imported': False,
              'sha256': hashlib.sha256(Path('inputs.jsonl.gz').read_bytes()).hexdigest()}
    Path('INPUT_VALIDATION.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__': audit()
