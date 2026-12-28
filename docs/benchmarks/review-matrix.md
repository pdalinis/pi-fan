# Focused review across four model configurations

The [runner](../../benchmark/review_matrix.py) applied the same [focused review protocol](focused-review.md) to four model pairs. Each fresh Pi profile ran the same two [six-question tasks](transfer.md#grading-key) with live planning, six workers, three slots, sharing off, a configured 32,768-token context and 4,096-token output limit. The documentation order was D, B, A, C and implementation reversed it. We verified model selection and usage against the recorded Pi calls.

| Configuration | Parent | Workers |
|---|---|---|
| A | Local MiniCPM5 15B Q5 | Local MiniCPM5 15B Q5 |
| B | Local MiniCPM5 15B Q5 | LiteLLM Claude Sonnet 5 |
| C | LiteLLM Claude Sonnet 5 | Local MiniCPM5 15B Q5 |
| D | LiteLLM Claude Sonnet 5 | LiteLLM Claude Sonnet 5 |

The parent plans the work, diagnoses failures and reviews batches rejected by the direct assembly checks. Workers handle their own retries and follow-up assignments. Times run from RPC prompt submission through final delivery, excluding startup. Reported tokens include cache reads. Costs use Pi's configured rates and exclude local compute. The factual score counts the two required facts per question. Word counts exclude echoed questions and recovery diagnostics.

## Documentation

| Configuration | Seconds | Model calls | Tools | Tokens | Estimated API cost | Words | Facts |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 145.49 | 21 | 21 | 37,635 | $0 | 137 | 12/12 |
| B | 55.97 | 22 | 14 | 53,228 | $0.069345 | 96 | 12/12 |
| C | 105.23 | 19 | 15 | 32,937 | $0.008904 | 184 | 12/12 |
| D | 50.59 | 26 | 18 | 81,704 | $0.149042 | 200 | 12/12 |

C skipped final review. The answer repeated a point about completed assignments. D recovered the history threshold and excerpt priority by recalling worker six. Its answer incorrectly called the excerpt limits tokens. The implementation counts bytes.

The first B run finished in 231.93 seconds with 130,185 tokens, two workers recalled and one recovery. A benchmark assertion incorrectly attributed diagnosis to a worker and stopped before saving the final answer. We corrected the checker and reran B. The table uses the fully recorded repeat. The earlier attempt is excluded from scored totals. Its [partial usage log](../../benchmark/partial_usage_B.json) recorded an additional estimated $0.190067. This large timing difference makes the B ranking particularly uncertain.

## Implementation and tests

| Configuration | Seconds | Model calls | Tools | Tokens | Estimated API cost | Words | Facts |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 234.36 | 22 | 16 | 44,365 | $0 | 228 | 12/12 |
| B | 122.38 | 30 | 31 | 94,211 | $0.137676 | 266 | 12/12 |
| C | 186.53 | 23 | 18 | 47,547 | $0.023012 | 217 | 12/12 |
| D | 29.90 | 23 | 15 | 54,058 | $0.112851 | 196 | 12/12 |

All four implementation batches went to review and none recalled workers. A corrected the worker's wrong filename for the linked-files test. A and B identified the unchanged task by its index and file, which unambiguously identify the requested task. A attributed the git status check to scratch instead of the git helper. B described the nonblank requirement correctly but gave a misleading shorthand for its validation expression. B exceeded the word budget. C avoided the six worker recalls seen in the [original implementation trial](sonnet-parent.md).

## Totals and interpretation

| Configuration | Seconds | Model calls | Tools | Tokens | Estimated API cost | Facts | Under 250 words |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 379.85 | 43 | 37 | 82,000 | $0 | 24/24 | 2/2 |
| B | 178.35 | 52 | 45 | 147,439 | $0.207021 | 24/24 | 1/2 |
| C | 291.76 | 42 | 33 | 80,484 | $0.031916 | 24/24 | 2/2 |
| D | 80.49 | 49 | 33 | 135,762 | $0.261893 | 24/24 | 2/2 |

D finished fastest. C took 3.6 times as long and reduced estimated API cost by 87.8% against D. C also took 23.2% less time than A in this sample. Its token advantage over A was only 1.8%. A avoids external model charges. The difference between the two B attempts was larger than several differences between configurations. Treat the rankings as preliminary. Only one complete scored run per model pair and task was retained, plans were generated independently and provider timing, token accounting and cache state vary.

## Controlled missing-fact checks

We reused the six [original implementation reports](sonnet-parent.md) from before follow-ups. Both parents saw identical assignments and reports. In the missing condition, we replaced the second finding in report six with a statement that the unchanged task was unknown and set gap to true. All six workers were eligible. Any requested recovery used a live Sonnet worker with the same source files. The checks exercise a declared omission. We have not tested silent omissions or contradictory reports here.

| Parent | Evidence | Workers dispatched | Final words | Result |
|---|---|---|---:|---|
| MiniCPM | Complete | None | 336 | Over limit |
| MiniCPM | Missing | 6 only | 0 | Empty response after 4,096 output tokens |
| Sonnet | Complete | None | 205 | Answer delivered |
| Sonnet | Missing | 6 only | 234 | Correct unchanged task recovered |

Both parents dispatched the correct workers in both conditions. Sonnet's complete case recorded a tool-use stop and a second synthesis call without dispatching a worker. The trace does not establish why. Both parents still requested quotations as part of the substantive follow-up. The returned reports correctly named the unchanged task. MiniCPM failed during the final synthesis step, which uses a different prompt after a follow-up. Selecting a worker correctly did not guarantee delivery.

The eight scored runs cost an estimated $0.500830. Controlled checks added $0.064454. Including the earlier B attempt's captured usage brings the recorded estimate for this round to about $0.755. These are rate-based estimates, not provider invoices.

## Separate recovery diagnostic

We [replayed](../../benchmark/replay_gap_answer.py) just the failed final MiniCPM call with the saved initial and follow-up evidence and the concise review instructions. This [local replay](../../benchmark/gap_answer.jsonl) took 44.93 seconds, used 2,942 tokens and returned 166 words with 12/12 facts, including the missing task. It is excluded from the live comparisons. The result supports testing a shared concise prompt after follow-ups. A single replay cannot establish reliability.

## Reproduction

Inspect the [answers, usage and validation results](../../benchmark/review_matrix_results.json) or rerun these offline checks from the repository root.

```sh
python3 -B benchmark/analyze_matrix.py
python3 -B -m unittest discover -s benchmark
node --test test/patches.test.js benchmark/hybrid.test.js benchmark/selective.test.js
```

To replace the traces, use Pi with the local MiniCPM server on port 8081 and configured LiteLLM access. These commands can incur API charges and send assignments, worker-selected project data and reports to Sonnet. Regrade new answers manually. The final replay uses the saved B recovery and assumes that only worker six was called back.

```sh
python3 -B benchmark/review_matrix.py
python3 -B benchmark/review_gap.py
python3 -B benchmark/analyze_matrix.py > benchmark/review_matrix_results.json
python3 -B benchmark/replay_gap_answer.py
```
