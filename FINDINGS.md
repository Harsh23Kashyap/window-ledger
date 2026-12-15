# Rolling-window admission: a larger range still needs a capacity policy

The serial overflow-window implementation exactly matches an unbounded-priority reference heap with the same live-item capacity on all 26,820 authored traces. The guarded bitmap window exactly matches the strong guarded-list control. These are functional correctness checks, not a faster scheduling algorithm or hardware-throughput result.

## What was measured

The protocol and 26,820 deterministic inputs were committed before controller scoring. There are 26,244 exhaustive length 4 boundary traces and 576 longer 128-event diagnostics. Including registered drain requests, the checker validated 352,296 events across four arms: 1,409,184 arm transitions. An independent absolute-list checker imports neither controller nor runner. A second independent input reconstruction checks each input against the written cohort specification.

| Cohort | Guarded accepted | Overflow/reference accepted | Overflow-only admissions | Guarded-only admissions |
|---|---:|---:|---:|---:|
| Exhaustive boundaries |51,766|76,846|26,472|1,392|
| Longer diagnostics |19,471|32,423|16,929|3,977|
| Combined |71,237|109,269|43,401|5,369|

Net admission difference is 38,032 events. Positive counts are not independent sampled trials; no population confidence interval or field-traffic claim is made. Full-capacity rejections increase from 5,401 guarded to 27,339 overflow/reference, while late/far-future range rejections disappear. Invalid negative priorities are rejected 11,909 times by every arm. All 109,269 overflow/reference accepted items and 71,237 guarded accepted items are removed exactly once; all final queues drain.

## The useful limitation

Admitting a distant event now can occupy capacity that a later nearby event would have used. Consequently, overflow does not dominate the guarded queue event by event: 5,369 later enqueue opportunities are lost even though total admissions rise. Comparing only aggregate accepted counts conceals this cost. The overflow variant peaks at 30 spill-heap entries within a 31-entry per-tenant capacity; the extra heap is substantial, not free. No wall-clock deadline or service-value outcome was modeled, so more admissions do not establish better latency, fairness or utility.

## Relation to the source

BBQ Appendix D already describes a two-window cFFS-derived controller. This project provides an explicit functional admission contract, software implementation, exhaustive bounded diagnostics and replay evidence for that idea and an ordinary overflow-heap extension. It claims neither invention of rolling windows nor a defect in BBQ. Earliest-deadline MIN ordering and FIFO ties are software choices; raw BBQ pipeline tie behavior is different. Current artifact inspection is scoped, not a complete RTL audit. No Modelsim/Quartus/Synopsys synthesis, FPGA deployment or line-rate reproduction ran.

## Reproduction and next step

The complete first transition stream is preserved before analysis. Fresh-repeat verification is recorded separately in REPRODUCTION.json when terminal. An interactive admission desk and public repository/hosting remain to be built and verified. No outreach has been sent.
