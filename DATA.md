# Data dictionary

Each CSV has a header. Counts are integers. Durations ending in _ns are nanoseconds. Blank fields denote unavailable or inapplicable values. Zero is a measured value. All identifiers describe synthetic tasks, controlled test cases or within-study ordinals.

## Attribution

WF-ever and WF-reset are whole-file controls. The latter clears history after a successful, exclusive truncation to zero. T1, T2 and T3 denote eBPF, a loadable module and a native kernel patch. T1 uses 16 slots unless a suffix indicates capacity. Truth and candidate sets are decimal bit masks with one bit per principal within a session. For example, truth 3 and prediction 7 give two correct pairs and one extra. A zero mask can describe a successful read of a hole.

* **reads.csv** contains frequencies of joint masks per backend, accepted session and scenario. G4 is the four-process contention workload. All other scenarios constitute the scripted workload, including the directed race S10. A blank truth indicates no delivery. The reading order is discarded. Sessions from different backends have separate schedules. Each replay prediction is paired with its own online prediction. Replay is absent for whole-file controls.
* **handoffs.csv** contains downstream reads for report append, artifact revision, fixed pages and SQLite. The read and consumer ordinals restart in each backend, workload and block. For graph counts, union truth masks and candidate masks separately per consumer within that block before counting extra bits. Helper reads are excluded.
* **contention_selection.csv** reports qualified sessions and the sensitivity check including attempts that missed the required overlap. The two cohorts overlap.
* **rule_checks.csv** gives the number of schedules with at least one omission per rule and write outcome in the finite reset model. Counts are per implementation. These are model results, separate from kernel read counts.

For each scored read the true, extra and missed counts are the bit counts of the intersection, candidate-only bits and truth-only bits. Multiply by the frequency before pooling. Precision and recall use the reported and true pair totals as respective denominators.

## Capacity

* **capacity.csv** contains pooled counts. A knee row tests a fixed number of live extents (truth) with mixed read widths. Nodes count represented ranges. Overflow, order and window are read diagnostics and need not be disjoint. First_spill records the first overflow point if applicable. Hotspot and budget rows are separate controls.
* **sparse.csv** reports sparse extent count k, block count, median write latency, block bootstrap limits and attribution counts. The timing intervals here are summaries.
* **memory.csv** gives fixed slots or node limit, map and slab byte counts and node stride. The limits refer to one file. Preallocated map memory and live tree nodes have different accounting boundaries.

## Timing and delivery

* **timing.csv** contains selected common-kernel blocks. Match arms on suite, workload, boot and pair. The six micro workloads are sequential 4 KiB and 1 MiB writes, 512-byte overwrites with one or four workers, cached 4 KiB reads and cold-start 4 KiB reads. The applications are compilation and a Python test suite. Native is the unmonitored control, wf is WF-ever and oplog is the offset logger. Audit and Tetragon measure different events. Session time spans controller setup through exit when instrumented. Change is the median of paired worker time ratios minus one, in percent. Micro intervals resample ten boots with replacement 10,000 times, keeping both paired blocks per boot. CSV group order matters for the seeded random stream. Application ranges span eight boot medians and are descriptive.
* **application_selection.csv** reports attempted application blocks, including warm-ups and rejected attempts. Slot denotes the planned boot position, repetition its acquisition attempt and max_busy the maximum monitored background fraction. Arm columns are fractional changes against Native. Only rows marked selected contribute to the application headline results.
* **export.csv** contains matched fixed-policy physical-host times for Native, full eBPF export and state maintenance alone. Bootstrap the 20 paired blocks per workload. This experiment is separate from the common guest.
* **retention.csv** covers the two binary handoff series on the main Linux 6.18.54 guest (kernel SHA-256 prefix 23c8c84b2de7). The ordinary series uses adaptive notifications. The notify series uses read-triggered notifications and adds an adaptive offset control at 16,384 overwrites. Config identifies the full stream, read-only stream, offset log, short log or adaptive notification control. Live drains during execution and batch defers draining. Offered and lost count records, answers count retained read answers, and healthy is a binary session check. Count incomplete runs when evaluating delivery. Window time covers the handoff workload and session time includes orchestration. For Table 11, compare reads with short within the same series, write count, boot and block. For the extra control, compare offset with adaptive in the notify series. Report the median paired percentage change over 16 pairs. For 95% intervals the script resamples eight whole boots 10,000 times and takes the 251st and 9,750th sorted medians. The seed prefix r17 preserves the original analysis convention.
* **file_export.csv** contains the independent file consumer series on the same kernel for Supplementary Table S1. Each of eight boots provides two blocks per overwrite count. Every session has one fill and 64 reads. The records column counts exported operations. Trace, gzip (level 6) and answer sizes are in bytes. Elapsed time runs from initial fill through the last verified answer. Session time includes setup and exit. The bracketed range spans eight within-boot medians. Match by boot, block and write count within this file only.

## Deployment

* **size.csv** contains source line counts by component. Sum adapter, shared engine, shared headers and patch additions for the kernel total. User code is separate.
* **portability.csv** gives attempted and accepted Tier 1 sessions, directed witnesses, hot reads, sequential checks, event pairs, supplier errors and verifier program counts per kernel. Counts describe the tested workloads only.
