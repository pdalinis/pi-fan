# Live planning, reporting and review

Each trial ran the Pi command through delivery in a fresh temporary profile on local MiniCPM5 15B Q5. The timer starts after worker settings and includes planning, file investigation, recovery, assembly and any parent review. It excludes Pi startup and manual grading. The planner generated fresh assignments each time. Both prompts requested six workers in one stage with three concurrent slots. Sharing stayed off because the questions were independent. The [two sets and 24 checks](transfer.md#grading-key) are unchanged. Each pair used the same question and model. The documentation baseline ran first and the implementation baseline ran second within their pairs. Caches stayed warm.

The baseline runs the working tree extension with trace instrumentation. The combined experiment changes a temporary copy only. It requests self-contained assignments in question order. Each worker sees its assignment in isolation and can call file tools until its first successful read turn. The next call removes tools and requests a strict four-field JSON report. Reports must have both findings, a source the worker opened and no declared gap. Direct assembly also checks order, repeated findings, inline references and the overall word limit. Rejected batches go to the [shorter review prompt](fallback.md). The validator cannot prove the findings are correct.

A separate follow-up variant requests relative paths, rejects absolute, home-relative and parent-directory tool arguments and waits for the worker to read the fixture files named in its assignment before requesting schema output. It recognizes the six fixture filenames literally. This experiment uses a symlink-free copy and read-only tools. These checks are specific to the benchmark and do not provide general filesystem isolation.

## Initial comparison

| Task | Version | Seconds | Model calls | Tool calls | Reads | Reported tokens | Words | Facts |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Documentation | Baseline | 277.00 | 24 | 31 | 12 | 60,519 | 204 | 12/12 |
| Documentation | Combined | 176.09 | 24 | 23 | 8 | 40,718 | 123 | 10/12 |
| Implementation | Baseline | 1,171.90 | 60 | 85 | 35 | 246,752 | 263 | 12/12 |
| Implementation | Combined | 320.31 | 23 | 26 | 9 | 63,577 | 292 | 10/12 |

Tokens include cached input. Counts exclude the echoed request and recovery diagnostics from the word total. These are single samples. Timing differences include fresh plans, different evidence and model variability. The baseline implementation answer gives the correct bracket check in code, but “immediately outside” is misleading. Brackets anywhere outside the selected substring disqualify it. It also gives imprecise line references. Scores count required facts and do not measure those extra details.

| Task and mode | Planner calls | Initial worker calls | Follow-up calls | Retry calls | Parent review calls | Initial worker seconds | Follow-up seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| Documentation baseline | 1 | 22 | 0 | 0 | 1 | 197.32 | 0 |
| Documentation combined | 1 | 22 | 0 | 0 | 1 | 112.02 | 0 |
| Implementation baseline | 1 | 28 | 26 | 3 | 2 | 404.89 | 567.85 |
| Implementation combined | 1 | 21 | 0 | 0 | 1 | 239.61 | 0 |

The baseline implementation parent asked all six workers for follow-ups. One exceeded the 4,096-token generation limit and recovered on retry. Follow-ups and retry accounted for 127,986 tokens and nearly half the run time. No other initial run needed recovery. Avoid extrapolating a typical speedup from that baseline.

All 12 initial combined workers returned parseable structured reports. Both batches required parent review.

- The documentation worker assigned the context question opened Homebrew's README instead of the project copy. It set the gap flag and the parent acknowledged the unresolved question. Both the estimated 80% threshold and emphasis on recent excerpts were missing.
- The implementation worker assigned the linked-files test read patches.js and index.js, cited the unopened test file and declared no gap. The parent lacked the two owner paths and the unchanged task. A repeated filename in an earlier report triggered review first. Even without that check, the raw batch would have reached 433 words.

## Follow-up with project-relative paths and named file checks

| Task | Seconds | Model calls | Tool calls | Reads | Reported tokens | Words | Facts |
|---|---:|---:|---:|---:|---:|---:|---:|
| Documentation | 162.24 | 20 | 21 | 12 | 42,038 | 139 | 12/12 |
| Implementation | 343.39 | 24 | 20 | 7 | 55,745 | 280 | 12/12 |

Both trials used one planning call, six schema calls within the initial worker calls, one review call and no retries or follow-ups. Initial workers took 118.41 seconds and 18 calls on documentation, 271.71 seconds and 22 calls on implementation. No path rejection was needed in either run. The documentation worker read the project README. The linked-files worker read patches.js first, retained its tools, then opened test/patches.test.js before schema reporting. Both previously missed pairs of facts appeared in the final answers.

Both batches still went to review. The documentation reports reached 259 words. The implementation reports included an inline filename. The implementation answer exceeded the limit and suggested that scratch returns the temporary path. In fact mkdtempSync returns that path and scratch returns the callback result. The exact source of the claim matters even though the two requested checks cover location and cleanup only.

| Totals over two tasks | Baseline | Initial combined | Revised combined |
|---|---:|---:|---:|
| Seconds | 1,448.90 | 496.40 | 505.63 |
| Model calls | 84 | 47 | 44 |
| Tool calls | 116 | 49 | 41 |
| Input excluding cache | 107,757 | 56,758 | 51,114 |
| Cached input | 160,251 | 34,725 | 32,902 |
| Output | 39,263 | 12,812 | 13,767 |
| Total tokens | 307,271 | 104,295 | 97,783 |
| Required facts | 24/24 | 20/24 | 24/24 |
| Answers under 250 words | 1/2 | 1/2 | 1/2 |

The revised runs took 65.1% less time and used 68.2% fewer reported tokens in this sample. On documentation alone, where neither side needed follow-ups, elapsed time fell 41.4% and tokens fell 30.5%. No live batch bypassed parent review. The experiment does not isolate individual changes, and the revised runs were designed after observing the first two failures. Keep the changes in the benchmark until fresh tasks and repeated trials establish reliability. In particular, the hardcoded fixture file list does not generalize to arbitrary projects.

## Reproduction

See the [per-run metrics and answers](../../benchmark/integrated_results.json). Reconcile the six recorded traces and run tests from the repository root.

```sh
python3 -B benchmark/analyze_integrated.py
python3 -B -m unittest discover -s benchmark
node --test test/patches.test.js benchmark/hybrid.test.js benchmark/selective.test.js
```

To replace all six traces, run the commands below with Pi and the local model on port 8081. Use an isolated environment because the original Pi file tools can follow absolute paths outside the temporary working copy. The runner also accepts individual cases such as usage/bounded. Regrade the answers manually after resampling.

```sh
python3 -B benchmark/integrated.py
python3 -B benchmark/analyze_integrated.py > benchmark/integrated_results.json
```
