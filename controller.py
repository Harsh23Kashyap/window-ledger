"""Serial functional controllers. No hardware timing model is implied."""
from collections import deque
import heapq


class Queue:
    def __init__(self, span, capacity, kind):
        self.span = span
        self.capacity = capacity
        self.kind = kind
        self.base = 0
        self.primary = 0
        self.banks = [[deque() for _ in range(span)] for _ in range(2)]
        self.bits = [0, 0]
        self.items = []
        self.spill = []
        self.advances = 0

    def pending(self):
        if self.kind in ('reference_heap', 'guarded_list'):
            return sorted(self.items)
        return sorted([v for bank in self.banks for bucket in bank for v in bucket] + self.spill)

    def occupied(self, relative):
        if self.kind == 'guarded_list':
            lo = self.base + relative * self.span
            return any(lo <= key[0] < lo + self.span for key in self.items)
        return bool(self.bits[self.primary ^ relative])

    def normalize(self):
        if not self.occupied(0) and self.occupied(1):
            self.base += self.span
            self.primary ^= 1
            self.advances += 1

    def bank_push(self, key):
        relative, slot = divmod(key[0] - self.base, self.span)
        assert relative in (0, 1)
        bank = self.primary ^ relative
        self.banks[bank][slot].append(key)
        self.bits[bank] |= 1 << slot

    def bank_head(self):
        if not self.bits[self.primary]: return None
        bits = self.bits[self.primary]
        slot = (bits & -bits).bit_length() - 1
        return self.banks[self.primary][slot][0]

    def bank_pop(self):
        bits = self.bits[self.primary]
        slot = (bits & -bits).bit_length() - 1
        bucket = self.banks[self.primary][slot]
        key = bucket.popleft()
        if not bucket: self.bits[self.primary] &= ~(1 << slot)
        return key

    def step(self, event, sequence):
        op = event['op']
        # Admission failures do not mutate state, including normalization.
        if op == 'push':
            priority = event['priority']
            if priority < 0: return {'status': 'invalid'}
            if len(self.pending()) == self.capacity: return {'status': 'full'}
        if self.kind != 'reference_heap': self.normalize()
        if op == 'push':
            key = (priority, sequence)
            if self.kind == 'reference_heap':
                heapq.heappush(self.items, key)
            else:
                if not self.occupied(0) and not self.occupied(1) and priority >= self.base:
                    self.base = (priority // self.span) * self.span
                reason = 'late' if priority < self.base else (
                    'far_future' if priority >= self.base + 2 * self.span else None)
                if reason and self.kind != 'overflow_window': return {'status': reason}
                if self.kind == 'guarded_list': self.items.append(key)
                elif reason: heapq.heappush(self.spill, key)
                else: self.bank_push(key)
            return {'status': 'accepted'}
        if self.kind == 'reference_heap':
            key = heapq.heappop(self.items) if self.items else None
        elif self.kind == 'guarded_list':
            key = min(self.items) if self.items else None
            if key is not None: self.items.remove(key)
        else:
            head = self.bank_head()
            if self.spill and (head is None or self.spill[0] < head): key = heapq.heappop(self.spill)
            else: key = self.bank_pop() if head is not None else None
        return {'status': 'removed' if key is not None else 'empty', 'key': key}

    def snapshot(self):
        state = {'pending': self.pending(), 'base': self.base, 'advances': self.advances}
        if self.kind in ('guarded_bitmap', 'overflow_window'):
            state.update(primary_bank=self.primary, bitmaps=self.bits.copy(),
                         banks=[[list(bucket) for bucket in bank] for bank in self.banks],
                         spill=sorted(self.spill))
        return state

    def audit(self):
        pending = self.pending()
        assert len(pending) <= self.capacity
        assert len({key[1] for key in pending}) == len(pending)
        if self.kind in ('guarded_bitmap', 'overflow_window'):
            for bank in range(2):
                expected = sum(1 << i for i, bucket in enumerate(self.banks[bank]) if bucket)
                assert self.bits[bank] == expected
                relative = bank ^ self.primary
                for slot, bucket in enumerate(self.banks[bank]):
                    assert all(k[0] == self.base + relative * self.span + slot for k in bucket)
                    assert list(bucket) == sorted(bucket)
        elif self.kind == 'guarded_list':
            assert all(self.base <= k[0] < self.base + 2 * self.span for k in pending)
