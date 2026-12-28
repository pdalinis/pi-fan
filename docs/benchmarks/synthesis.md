# Parent synthesis replay

The experiment compares four ways of presenting six research results. All methods use the same frozen evidence for each case. Only parent processing is measured. The worker cost is shared and excluded. The installed extension is unchanged.

- **Current** runs the extension's review prompt and its normal fallback if the first review returns no text. In replay all workers are ineligible for follow-ups. The parent cannot gather fresh evidence.
- **Concise** uses one model call without a follow-up tool. It asks for six numbered lines, each at most 35 words, grounded in the supplied reports.
- **Direct** formats the original reports under numbered headings and inserts a visible placeholder for each missing report. No model runs.
- **Conditional** uses direct assembly unless a report is absent, indicates an explicit gap or conflict, or contains all six numbered answers. When flagged, it uses the recorded concise result for that same case. This estimates a routing policy without resampling the answer. It cannot reliably detect semantic disagreement. A separate length check tests how often the original under-250-word requirement would force synthesis.

The [replay](../../benchmark/synthesis.py) uses local MiniCPM5 15B Q5 with the parent limit of 4,096 generated tokens per response. Current and concise each run once per case, alternating order in the first four. Timing includes RPC dispatch and replay overhead through the final answer, excluding startup. Direct formatting uses in-process Python timing, excluding Pi delivery. Conditional times combine local decision time with the selected path. Reported tokens include cached input. Sampling is unseeded and model caches stay warm.

## Evidence sets

| Case | Source | Description |
|---|---|---|
| Complete | Budget trial 5 | Six isolated worker reports, originally synthesized successfully |
| Partial | Budget trial 8 | Three completed reports and three workers with partial evidence |
| Overlap | Reporting trial 1 | All six workers answered all six questions |
| Previous failure | Budget trial 2 | Six reports whose original parent exhausted its output limit twice |
| Short | Fresh worker run | Isolated workers asked for one sentence of at most 30 words apiece |

The partial archive lacks the failed workers' final read histories. All model paths receive the available file excerpts from immediately before each retry. Direct output labels the unfinished tasks and omits unreviewed fragments. The original parent answers are never supplied. Factual coverage uses the [twelve checks](hybrid.md#grading-key). A correct fact counts once even if several reports repeat it. Citation quality, duplication, unsupported details and compliance with the length constraint are separate considerations.

## Replay results

Each entry lists seconds, reported tokens, final words and facts covered out of twelve. Direct and conditional paths are reconstructed by the [assembly benchmark](../../benchmark/assemble.py). A failed response scores zero facts and does not satisfy the word limit.

| Reports | Current | Concise | Direct words and facts | Conditional route |
|---|---|---|---|---|
| Complete | 63.33 s · 4,965 · 283 · 12 | 126.05 s · 6,569 · 190 · 12 | 953 · 12 | Direct |
| Partial | 164.55 s · 10,554 · 169 · 6 | 74.94 s · 5,229 · 128 · 6 | 615 · 6 | Concise |
| Overlap | 61.66 s · 6,628 · 227 · 12 | 147.89 s · 8,829 · failed · 0 | 1,672 · 12 | Concise |
| Previous failure | 46.23 s · 4,757 · 349 · 12 | 87.51 s · 5,722 · 165 · 12 | 1,095 · 12 | Direct |
| Short | 49.52 s · 3,448 · 303 · 11 | 129.84 s · 5,662 · failed · 0 | 370 · 11 | Direct |

Only six of twelve facts were supported in the partial set. Direct output flagged all three missing workers. Current review reached the output limit once, then recovered and named the three missing answers. Concise output made an unsupported claim about the stale test changing a file and did not specify the exact change. The overlapping reports include six versions of the same investigation with inconsistent line references and different explanations of read verification. Raw concatenation preserves correct facts alongside those problems. The concise pass hit its 4,096-token limit and produced no answer on this case. The conditional simulation inherits that failure.

The earlier empty parent response did not recur with the frozen reports. Differences in sampling and follow-up eligibility prevent attributing the earlier failure to report content alone. There are citation errors even in otherwise complete answers. For example the current overlap answer placed checkPatch at lines 99–101, while it begins at line 203.

## Fresh worker run

Six workers took 711.51 seconds and reported 137,256 tokens including one recovery. Their reports contained 31, 81, 63, 29, 42 and 91 words. Only one met the 30-word target. With headings the answer reached 370 words. Both the direct and current answers mentioned a read requirement without saying that the saved read hash must match the current file hash. Both cited lines 216–217 of a 214-line file. The concise call hit the generation limit without producing an answer.

## Across the five sets

Time, calls and tokens are averages per parent attempt including failures. Coverage is a manual count across all five sets. The partial evidence leaves six of the 60 checks unsupported. A returned answer can still have gaps or inaccurate citations.

| Method | Mean time | Mean calls | Mean tokens | Facts | Returned | Under 250 words |
|---|---:|---:|---:|---:|---:|---:|
| Current | 77.06 s | 1.2 | 6,070 | 53/60 | 5/5 | 2/5 |
| Concise | 113.25 s | 1.0 | 6,402 | 30/60 | 3/5 | 3/5 |
| Direct | <1 ms | 0 | 0 | 53/60 | 5/5 | 0/5 |
| Conditional estimate | 44.57 s | 0.4 | 2,812 | 41/60 | 4/5 | 1/5 |

Keep current review as the default. The conditional estimate saves 42% of parent time and 54% of parent tokens, but all three cases that skipped the model exceeded the word budget. Enforcing that budget would route all five cases to the model, eliminating the savings. A future direct path should validate length, completeness and references before skipping review. These five sets cover one question with one sample per model path and set. They cannot establish an end-to-end speedup or a general failure rate.

## Reproduction

From the repository root, use the saved traces for offline analysis.

```sh
python3 -B benchmark/analyze_synthesis.py
python3 -B -m unittest discover -s benchmark -p test_synthesis.py
node --test test/patches.test.js
```

To regenerate the traces with the local model, run the following in order. This replaces the saved results. Regrade the answers manually using the linked key after resampling.

```sh
python3 -B benchmark/short_reports.py > benchmark/short_reports.jsonl
python3 -B benchmark/synthesis.py > benchmark/synthesis.jsonl
python3 -B benchmark/assemble.py > benchmark/assembly.jsonl
python3 -B benchmark/analyze_synthesis.py
```
