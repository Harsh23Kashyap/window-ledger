"""Write the protocol's deterministic cohorts before running any controller."""
import gzip
import hashlib
import itertools
import json
from pathlib import Path


def traces():
    for span, capacity in itertools.product((4, 8), (3, 7)):
        priorities = (-1, 0, 1, span - 1, span, 2 * span - 1, 2 * span, 4 * span + 1)
        for word in itertools.product(range(9), repeat=4):
            events = [{'tenant': 0, 'op': 'pop' if s == 8 else 'push',
                       **({} if s == 8 else {'priority': priorities[s]})} for s in word]
            events += [{'tenant': 0, 'op': 'pop'} for _ in range(capacity + 1)]
            yield {'id': f'exhaustive-{span}-{capacity}-' + ''.join(map(str, word)),
                   'cohort': 'exhaustive', 'span': span, 'capacity': capacity,
                   'tenants': 1, 'input_events': 4, 'events': events}
    for span, capacity, tenants, workload, seed in itertools.product(
            (4, 8, 16), (7, 15, 31), (1, 2), ('monotone', 'bursty', 'boundary', 'late'), range(8)):
        def h(event, field):
            key = f'rolling-window-v1|{span}|{capacity}|{tenants}|{workload}|{seed}|{event}|{field}'
            return int.from_bytes(hashlib.sha256(key.encode()).digest()[:8], 'big')
        cursor = [0] * tenants
        events = []
        for i in range(128):
            tenant = h(i, 'tenant') % tenants
            event = {'tenant': tenant, 'op': 'pop'}
            if h(i, 'kind') % 4:
                cursor[tenant] += h(i, 'step') % 3
                c = cursor[tenant]
                offset = h(i, 'offset')
                if workload == 'monotone': priority = c
                elif workload == 'bursty': priority = c + offset % (8 * span)
                elif workload == 'late': priority = max(0, c - offset % (4 * span))
                else:
                    offsets = (-1, 0, 1, span - 1, span, 2 * span - 1, 2 * span, 4 * span + 1)
                    priority = (c // span) * span + offsets[offset % 8]
                event.update(op='push', priority=priority)
            events.append(event)
        for tenant in range(tenants):
            events += [{'tenant': tenant, 'op': 'pop'} for _ in range(capacity + 1)]
        yield {'id': f'long-{span}-{capacity}-{tenants}-{workload}-{seed}', 'cohort': 'long',
               'span': span, 'capacity': capacity, 'tenants': tenants,
               'workload': workload, 'seed': seed, 'input_events': 128, 'events': events}


if __name__ == '__main__':
    target = Path('inputs.jsonl.gz')
    if target.exists(): raise SystemExit('Refusing to replace frozen inputs')
    count = 0
    with target.open('wb') as raw:
        with gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as out:
            for trace in traces():
                out.write((json.dumps(trace, sort_keys=True, separators=(',', ':')) + '\n').encode())
                count += 1
    assert count == 26820, count
    Path('INPUT_FREEZE.json').write_text(json.dumps({
        'traces': count, 'sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
        'bytes': target.stat().st_size, 'outputs_exist': False,
        'protocol_commit': '08e9f31'}, indent=2) + '\n')
    print(count, target.stat().st_size)
