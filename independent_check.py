"""Absolute-list policy checker; deliberately imports no controller or runner."""
import gzip
import hashlib
import itertools
import json
import sys
from pathlib import Path

ARMS = ('reference_heap', 'guarded_list', 'guarded_bitmap', 'overflow_window')


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else 'first-run')
    assert json.loads((root / 'terminal.json').read_text())['state'] == 'complete'
    freeze = json.loads(Path('INPUT_FREEZE.json').read_text())
    assert hashlib.sha256(Path('inputs.jsonl.gz').read_bytes()).hexdigest() == freeze['sha256']
    checked = 0
    event_count = 0
    with gzip.open('inputs.jsonl.gz', 'rt') as inputs, gzip.open(root / 'transitions.jsonl.gz', 'rt') as outputs:
        for a, b in itertools.zip_longest(inputs, outputs):
            assert a is not None and b is not None
            trace, observed = json.loads(a), json.loads(b)
            assert trace['id'] == observed['id']
            assert len(trace['events']) == len(observed['events'])
            span, capacity = trace['span'], trace['capacity']
            models = {arm: [{'base': 0, 'primary': 0, 'pending': [], 'spill_ids': set(), 'advances': 0}
                            for _ in range(trace['tenants'])] for arm in ARMS}
            for seq, (event, saved) in enumerate(zip(trace['events'], observed['events'])):
                for arm in ARMS:
                    m = models[arm][event['tenant']]
                    before = list(m['pending'])
                    enqueue = event['op'] == 'push'
                    invalid = enqueue and event['priority'] < 0
                    full = enqueue and len(before) == capacity
                    if invalid or full:
                        expected = {'status': 'invalid' if invalid else 'full'}
                    else:
                        bank = [k for k in before if k[1] not in m['spill_ids']]
                        if arm != 'reference_heap':
                            lower = [k for k in bank if k[0] < m['base'] + span]
                            upper = [k for k in bank if k[0] >= m['base'] + span]
                            if not lower and upper:
                                m['base'] += span
                                m['primary'] ^= 1
                                m['advances'] += 1
                        if enqueue:
                            d = event['priority']
                            if arm != 'reference_heap' and not bank and d >= m['base']:
                                m['base'] = d // span * span
                            reason = None
                            if arm != 'reference_heap':
                                if d < m['base']: reason = 'late'
                                elif d >= m['base'] + 2 * span: reason = 'far_future'
                            if reason and arm in ('guarded_list', 'guarded_bitmap'):
                                expected = {'status': reason}
                            else:
                                m['pending'].append([d, seq])
                                if reason: m['spill_ids'].add(seq)
                                expected = {'status': 'accepted'}
                        else:
                            key = min(before) if before else None
                            if key is not None:
                                m['pending'].remove(key)
                                m['spill_ids'].discard(key[1])
                            expected = {'status': 'removed' if key is not None else 'empty', 'key': key}
                    got = saved[arm]
                    assert got['result'] == expected, (trace['id'], seq, arm, got['result'], expected)
                    state = got['state']
                    assert state['pending'] == sorted(m['pending']), (trace['id'], seq, arm, 'pending')
                    assert state['base'] == m['base'] and state['advances'] == m['advances']
                    if arm in ('guarded_bitmap', 'overflow_window'):
                        assert state['primary_bank'] == m['primary']
                        banks = [[[] for _ in range(span)] for _ in range(2)]
                        spill = []
                        for key in m['pending']:
                            if key[1] in m['spill_ids']: spill.append(key)
                            else:
                                relative = (key[0] - m['base']) // span
                                assert relative in (0, 1)
                                slot = (key[0] - m['base']) % span
                                banks[m['primary'] ^ relative][slot].append(key)
                        assert state['banks'] == banks
                        bits = [sum(2 ** i for i, bucket in enumerate(bank) if bucket) for bank in banks]
                        assert state['bitmaps'] == bits and state['spill'] == sorted(spill)
                assert saved['guarded_list']['result'] == saved['guarded_bitmap']['result']
                assert saved['reference_heap']['result'] == saved['overflow_window']['result']
                # Untouched tenants stay in separate independent model instances.
                event_count += 1
            assert all(not m['pending'] for tenant_models in models.values() for m in tenant_models)
            checked += 1
    assert checked == freeze['traces']
    receipt = {'state': 'passed', 'traces': checked, 'events': event_count, 'arms': len(ARMS),
               'arm_transitions': event_count * len(ARMS), 'controller_imported': False,
               'scope': 'Every saved event checked against independent absolute-list policy; generator independent reconstruction pending'}
    (root / 'independent-validation.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(receipt))


if __name__ == '__main__': main()
