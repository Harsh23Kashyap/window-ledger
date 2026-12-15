# Rolling-window admission study — prospective protocol

Status: frozen before controller implementation or scored outputs. Paper source: Nirav Atre, Hugo Sadok and Justine Sherry, BBQ, NSDI2024, author PDF SHA256 de54e366f6b07e37b345f115aacfbe4832ed598b386b855819efbaa0e0a2f0f4. Upstream artifact pinned at 64e92440f71286d399ea284bfd1e8db47286af56.

## Question and contribution

Can an executable two-window controller preserve earliest-deadline order while making its admission restrictions explicit, and can a shared-capacity overflow heap remove range rejections without altering accepted-event order? This implements and tests an admission layer around the cFFS-derived rolling-window idea already described in BBQ Appendix D. It does not invent that idea, prove a hardware speedup, reproduce FPGA synthesis or establish a new general scheduler advantage.

## Functional contract

Each trace contains serial enqueue(priority) or dequeue operations. Sequence position is a globally unique item ID; ordering is ascending (absolute integer priority, enqueue sequence). Negative priorities are invalid. All arms have the same total live-item capacity N; full admission is rejected before any state mutation. Enqueue sequence is assigned from input position even when rejected. Dequeue from empty returns null. Each call is atomic: no simulation of BBQ pipeline stages, flow re-enqueue latency, or its non-FIFO consecutive operations. Equal-priority FIFO is a chosen software API contract. There is no wall-clock eligibility gate: a priority is an ordering key, not a promise to wait until that time.

Four primary arms:

1. **Reference heap:** unbounded nonnegative integer priority range, at most N live items.
2. **Guarded list control:** stores absolute keys in an ordinary list, applying exactly the rolling-window policy below. It is the strong bounded control, not deliberately broken modulo code.
3. **Guarded bitmap window:** two banks of P FIFO priority buckets, occupancy bitmaps and an absolute base. The policy must match arm2; absolute priorities retained for independent verification.
4. **Overflow window:** two banks plus a min-heap for items outside the currently representable interval. All items, including overflow, count toward the same N. On dequeue choose the minimum key among bank head and overflow head. Overflow is explicit extra structure/comparison work, not a memory-free or hardware-fast improvement. Out-of-window items can remain in the heap; no promotion optimization is necessary for this registered version.

Window policy: initial base=0. Normalize before each operation: when primary is empty and secondary nonempty, advance base by P and swap physical-bank roles; never repurpose an occupied bank. If both banks are empty, a nonnegative enqueue at priority d>=base may reset base to floor(d/P)*P. Base never decreases in guarded arms. Reject d<base as late, and d>=base+2P as far_future; accept the rest if capacity permits. For overflow arm, apply these rules to bank placement but put late/far_future keys in its heap rather than rejecting them. Bank-only normalization does not discard overflow items. Reference and overflow admit all nonnegative events until shared capacity is full; they must agree on every admission and dequeue.

Only these four arms enter comparative tables. A modulo-only illustration may later be shown as hypothetical explanatory content, never substituted for the strong control or mixed into registered outcomes.

## Frozen cohorts and generation

**Exhaustive boundary cohort:** P in {4,8}, N in {3,7}. For each configuration enumerate every length4 word over nine symbols in fixed order: enqueue -1,0,1,P-1,P,2P-1,2P,4P+1; dequeue. Thus 9^4*4 =26244 traces. No sampling. After each word, append exactly N+1 dequeues for all arms to verify draining, including one empty completion. Differences due to admission are reported as such, not falsely called ordering errors.

**Long diagnostic cohort:** P in {4,8,16}, N in {7,15,31}, tenant count in {1,2}, workload in {monotone,bursty,boundary,late}, seed in {0,...,7}; total576 traces. Each has128 input events then N+1 dequeues per tenant. Capacity N is per tenant and identical in every arm; queues are isolated. Deterministic input generator: SHA256 of UTF8 `rolling-window-v1|P|N|tenants|workload|seed|event|field`; unsigned big-endian first8digestbytes. Tenant=h(tenant)%tenants. Enqueue iff h(kind)%4 !=0, otherwise dequeue. Each tenant has virtual cursor initially0; on enqueue cursor += h(step)%3. Priority: monotone=cursor; bursty=cursor + (h(offset)%(8*P)); boundary=(cursor//P)*P + offsets[h(offset)%8] for offsets[-1,0,1,P-1,P,2*P-1,2*P,4*P+1]; late=max(0,cursor-(h(offset)%(4*P))). ID is input event position, including drain positions. Fixed generator version and actual generated input SHA must be saved before first scoring.

No cohort is field traffic. Boundary traces repeat related states and long traces share generated families; no population confidence interval, p-value or generalization claim. No posthoc tuning of arms or generator. Implementation corrections must preserve first failures and be prospectively documented before any replacement run.

## Measurements and comparisons

For each trace/arm save input digest, accepted count, invalid/full/late/far_future rejections separately, dequeued identities/keys, residual count, base advances, peak live bank/overflow occupancy and exact state/invariant audit status. Report trace-level and event-level denominators explicitly. No CPU runtime as hardware throughput.

Primary correctness gates: every admitted item is present exactly once until removed; every dequeue is the minimum among that arm's currently admitted pending keys; no rejected item enters state; no item crosses tenants; logical bank mapping matches absolute interval; bitmaps match nonempty buckets; no occupied physical bank is reused; final drain leaves no live items. Guarded bitmap must agree exactly with guarded list, including admission reasons/base. Overflow must agree exactly with reference on admission/dequeue despite different physical storage. Missing/failed traces prevent completion.

Primary substantive comparison: reference-versus-guarded admission loss and resulting workload coverage, plus overflow's range-rejection recovery and explicit peak overflow use. A tie on functional correctness is expected as a design requirement, not evidence of novel superiority. Rejected-event count does not count as lower scheduling error.

Independent checker must not import controller or runner. It reconstructs expected per-arm policy using absolute list states, checks every saved transition and verifies independently regenerated cohort input digests/counts. Fresh repeat must preserve exact scientific outputs; CI should repeat feasible CPU checks. Preserve first failure logs, environment, source/protocol/implementation commit hashes and terminal receipt.

## Source and reproduction boundaries

Native figures1–19 and tables1–4 inspected; complete extracted text read. Selected upstream files inspected, not a complete RTL audit. Generator configuration/port surface and steering implementation distinguish the software API from hardware. Pinned generator requires partition count to be a power of bitmap width; no arbitrary configuration support claimed. Original Modelsim/Quartus/Synopsys reproduction has not run. Local Verilator availability does not establish compatibility. Full public artifact absence is not proven merely by a keyword scan: Appendix D's nonimplementation statement is historical source evidence.

## Application and release

An interactive deadline-window desk will replay saved per-event states with named physical banks, absolute ranges, reference comparison, admission reason, overflow use and export. User-edited hypothetical schedules must be labeled separately from registered results. Findings first, concise explanations, detailed method/source available on demand, reduced-motion fallback and usable keyboard/phone controls. Native interaction/export/fault/responsive QA and artifact/committed/hosted byte proof required before published_verified. Original294 exclusion retained. No Gmail or outreach.
