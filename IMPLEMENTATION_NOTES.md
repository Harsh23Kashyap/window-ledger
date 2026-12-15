# Prospective implementation clarification

No controller outcomes exist. Invalid or full enqueue requests return before normalization, preserving the protocol's no-state-mutation admission-failure requirement. Otherwise normalization happens before the operation. A range rejection may follow normalization (the rejected item itself is never inserted); the invariant relevant to no-mutation applies to invalid/full, as explicitly stated in the functional contract. Independent checking will enforce the same ordering of these policy decisions.

Physical bank swaps occur only when the primary is empty and secondary nonempty. An empty two-bank reset changes the absolute base without reallocating an occupied bank. Overflow keys are stored separately and always compete using absolute keys, even if older than the current bank base. Their capacity counts with bank items. No promotion optimization is implemented or claimed.

The serial software FIFO tie contract is stronger than raw BBQ pipeline tie behavior and is not claimed for upstream RTL.
