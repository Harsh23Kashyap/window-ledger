# Window Ledger

A replayable rolling-window admission study related to BBQ (NSDI 2024) by Nirav Atre, Hugo Sadok and Justine Sherry. The paper already describes the cFFS-derived rolling-window idea; this project implements a serial admission contract and examines its capacity tradeoffs.

The four-arm study covers 26,820 authored traces. An independent checker validates 1,409,184 arm transitions. Guarded bitmap matches a strong guarded-list control; overflow matches the same-capacity exact heap. Overflow admits 43,401 events the guarded queue refuses, but loses 5,369 admissions because earlier accepted events occupy capacity. The net difference is 38,032. No field-traffic, hardware throughput, latency, fairness or universal advantage is claimed.

The website replays every saved input and all four result streams, with physical queue views, tenant selection, searchable traces, personal notes and exact evidence export. The first selected capacity-loss example is explicitly posthoc. Notes remain local.

## Reproduce

Python standard library and a current Node.js are sufficient. Run `python verify_release.py`, `python validate_inputs.py`, `python check_site_data.py`, `node --check site/app.js`, then `python run_study.py ci-fresh`, `python independent_check.py ci-fresh` and `python compare_fresh.py ci-fresh`. Existing run directories cannot be overwritten.

Four scientific files match a complete fresh local repeat byte for byte. CI additionally compares every decompressed transition and all scientific counts; compression-container bytes may depend on the environment. Fifteen scientific files are protected by SCIENTIFIC_SEAL.json.

The author-hosted paper was read completely, including its 19 figures and four tables. Selected upstream interfaces and test sections were reviewed at revision64e92440f71286d399ea284bfd1e8db47286af56; no complete RTL audit or FPGA/ASIC synthesis reproduction is claimed. Source PDFs, private identity checks and local QA files are excluded. See FINDINGS.md and PROTOCOL.md.
