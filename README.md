# PruneWarden

Selected measurements and analysis scripts for **PruneWarden: Overwrite-Aware Byte-Range Provenance for Shared-File Forensics on Linux**.

These files support independent recalculation of the principal attribution and timing comparisons. The experiments concern which writers supplied bytes to a read. They do not establish which inputs influenced a later decision.

## Recalculate

Run from the repository root with Python 3.10 or later. No network access, privileges or kernel instrumentation is needed.

~~~sh
python3 scripts/reproduce.py --output results
~~~

The script checks the CSV checksums, recomputes the tables and tests key counts. It writes seven CSV files under the specified output directory. For an optional visualization of the E2 and E3 comparisons, install Matplotlib 3.7 or later and run the following command.

~~~sh
python3 scripts/plot.py --output results
~~~

The `binary_comparison.csv` output reproduces the paired changes and bootstrap intervals in Table 11. The `file_comparison.csv` output gives the medians and ranges across boot medians for Supplementary Table S1. Both use the main guest kernel. The three series ran on independent boots.

## What to check

| Experiment | Evidence and unit | Check |
| --- | --- | --- |
| E1 | Session counts grouped by truth and candidate sets | Recalculate precision, recall and the difference between online attribution and offline replay on the same reads. |
| E2 | Counts at each live extent count and table capacity | Locate the first overflow and measure precision loss. |
| E3 | One record per downstream read | Count extra suppliers and deduplicate writer–consumer edges within each handoff. |
| E4 | Paired worker durations, export controls and queue measurements | Recompute median paired changes, resample whole boots for the microbenchmarks and compare immediate and delayed collection. |
| E5 | Component line counts and kernel preflight counts | Check the kernel totals and the tested eBPF coverage. |

Across 225 downstream reads per configuration, WF-reset returned 330 extra pairs and each range backend returned 30. Under contention, the eBPF backend and replay returned 741,890 and 66 extra pairs on the same 247,486 reads. See the [data dictionary](DATA.md) for denominators and file boundaries.

## Scope

This release includes derived measurements from controlled workloads. Session and boot numbers are local ordinals. The files omit file contents, process and machine identifiers, absolute timestamps, original event logs and the kernel implementations. The supplied masks allow rescoring the recorded predictions. Deriving ground truth from the original bytes, rerunning the kernel workloads and replaying raw events require inputs outside this release. The selection and diagnostic files document additional controls. The dataset does not cover every supplementary test.

[MIT license](LICENSE)
