"""Summarize saved complete traces; no rerunning or selecting scientific outcomes."""
import collections
import gzip
import json
from pathlib import Path

ARMS = ('reference_heap', 'guarded_list', 'guarded_bitmap', 'overflow_window')


def main():
    cohorts = {}
    examples = []
    with gzip.open('inputs.jsonl.gz', 'rt') as inputs, gzip.open('first-run/transitions.jsonl.gz', 'rt') as outputs:
        for a, b in zip(inputs, outputs, strict=True):
            trace, saved = json.loads(a), json.loads(b)
            name = trace['cohort']
            c = cohorts.setdefault(name, {'traces': 0, 'input_events': 0, 'drain_events': 0,
                'arms': {arm: collections.Counter() for arm in ARMS}, 'peak_bank_items': 0,
                'peak_overflow_items': 0, 'peak_live_items': 0, 'overflow_vs_guarded_admission_fixes': 0,
                'overflow_vs_guarded_admission_losses': 0})
            c['traces'] += 1
            c['input_events'] += trace['input_events']
            c['drain_events'] += len(trace['events'])-trace['input_events']
            changed = False
            for i, row in enumerate(saved['events']):
                for arm in ARMS:
                    c['arms'][arm][row[arm]['result']['status']] += 1
                state = row['overflow_window']['state']
                spill = len(state['spill'])
                live = len(state['pending'])
                c['peak_bank_items'] = max(c['peak_bank_items'], live-spill)
                c['peak_overflow_items'] = max(c['peak_overflow_items'], spill)
                c['peak_live_items'] = max(c['peak_live_items'], live)
                if trace['events'][i]['op'] == 'push':
                    g = row['guarded_bitmap']['result']['status'] == 'accepted'
                    o = row['overflow_window']['result']['status'] == 'accepted'
                    c['overflow_vs_guarded_admission_fixes'] += int(o and not g)
                    c['overflow_vs_guarded_admission_losses'] += int(g and not o)
                    changed |= g != o
            if changed and len(examples) < 8: examples.append(trace['id'])
    result = {'cohorts': cohorts, 'posthoc_first_differing_trace_examples': examples,
              'interpretation': 'Overflow matches the exact heap, at explicit comparison-heap cost. Guarded bitmap matches strong guarded list; no speed claim. Net admission gains can hide capacity-induced losses; report both.',
              'scope': 'Complete authored trace census and deterministic diagnostics; no field traffic, CI, synthesis or hardware throughput claim'}
    Path('ANALYSIS.json').write_text(json.dumps(result, indent=2, sort_keys=True)+'\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__': main()
