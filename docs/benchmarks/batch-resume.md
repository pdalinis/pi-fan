# Batch resume and incremental processing

We ran GPT-5.4 Nano and Claude Sonnet 5 on 10, 25 and 50 small synthetic shipping records. The question was how many worker calls and how much time Pi-fan can save by remembering completed answers across Pi processes.

## Method

Each command ran in a new Pi RPC process with the same isolated project and profile for its model and group size. Every file contained a previous shipment and a current one. A worker had to return the current tag with leading zeros, unit count and packed status. We compared the entire typed object against a generated key and checked file ordering. Runs used three slots, `--files-only`, a schema and `--retry-model same` unless specified. The original schema allowed null values. There were no automatic retries in the main comparison.

Elapsed time runs from dispatch through the final answer, including attachment checks and SQLite access. It excludes Pi startup and the benchmark's subsequent retrieval of message history. Costs are estimates from provider-reported usage. Each condition ran once per size and model. Totals combine six commands covering 170 assignments. The file sets overlap, so the totals measure work performed, not 170 independent examples.

## First run and edits

| Condition | Calls | Reused | Exact / 170 | Tokens | Seconds | Estimated USD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Ordinary run | 170 | 0 | 170 | 38,681 | 46.634 | 0.05575 |
| First run with resume | 170 | 0 | 170 | 38,879 | 47.628 | 0.05725 |
| No changes | 0 | 170 | 170 | 0 | 0.050 | 0 |
| About 5% changed | 10 | 160 | 170 | 2,343 | 5.038 | 0.00358 |
| 20% changed | 34 | 136 | 169 | 7,994 | 11.385 | 0.01156 |
| About 50% changed | 86 | 84 | 170 | 19,789 | 24.892 | 0.02849 |

The first saved run took 2.1% longer in aggregate. Timing noise and provider variation prevent isolating the cost of persistence from this single comparison. Unchanged batches took 6.7–10.2 milliseconds each after startup. Edits changed tag, quantity and packed status for the first files, rounding half up per batch. The runner checked each reused result against its last observed version. The one error after edits came from a newly generated response.

## Interrupted commands

An instrumented extension copy exited the process immediately after the target SQLite commit. We checked database integrity and the number of committed results before launching a fresh Pi process. Each interruption used a separate checkpoint and the same final set of edited files. All 18 restarts processed exactly the unfinished count.

| Target completed | Saved | Restart calls | Exact / 170 | Restart tokens | Restart seconds | Restart USD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 25% | 44 | 126 | 169 | 28,774 | 35.887 | 0.04197 |
| 50% | 86 | 84 | 168 | 19,235 | 26.123 | 0.02787 |
| 90% | 154 | 16 | 169 | 3,698 | 7.102 | 0.00541 |

This table counts only work after restart. Requests already sent by the interrupted process may be billed, including unfinished requests. No exactly-once provider guarantee is implied. These tests cover process termination after commits, not disk loss. Four incorrect Nano responses containing nulls had already been saved. A valid JSON object can still be factually wrong.

## Other checks

- A six-file series tested refresh, changed models, retry settings, shared text, instructions and schema. All 14 commands selected the expected files. A rename processed one new path. Removing a file removed its row without calling a model. Returning to the original model reused its matching saved answers.
- For the same ten original inputs, one slot took 6.82 seconds with Nano and 7.54 seconds with Sonnet. Three slots took 3.70 and 2.95 seconds respectively without resume. All four returned ten correct results in ten calls each.

## Schema follow-up

We replayed the shipped validator on the 1,550 answers in the original timing, edit, interruption and serial trials. Requiring non-null values for these three known fields rejected all five incorrect objects and accepted all 1,545 correct ones. This works here because the inputs always contain all three values.

We then repeated the final 50-file workload with both models, reversing schema order for Sonnet. Each schema scored 100/100 over the two models. Both used 100 calls with no retries. Nullable fields took 27.88 seconds and 22,873 tokens. Non-null fields took 28.18 seconds and 22,548 tokens. Switching schemas recomputed all answers and repeating each unchanged schema used zero calls. The original errors did not recur, so this run does not demonstrate a general accuracy advantage. Allow nulls where evidence can genuinely be missing.

## Recommendation

Use a named checkpoint for repeated work with self-contained attachments. Keep the same project and Pi profile. Recheck facts before trusting an answer. Use `--refresh` to invalidate a known bad answer or `/fan-clear` to remove a named checkpoint. Persistence stays off without `--resume`. The database holds unencrypted answers, which may include sensitive text. Behavior of remote providers behind a stable model identifier can change without a detectable local configuration change.

## Reproduce

[Archived observations](../../benchmark/resume/) include generated inputs by revision, returned objects, usage and timings. Recompute grades and verify selection counts offline from the repository root.

```sh
python3 -B benchmark/analyze_resume.py
python3 -B -m unittest discover -s benchmark -p test_resume.py
```

Live measurements require Pi and the two configured [benchmark models](../../benchmark/portable_workers.py). These commands incur provider charges and use isolated temporary profiles. The interruption hook runs only inside the temporary extension copy.

```sh
out=$(mktemp -d)
python3 -B benchmark/resume_study.py > "$out/trials.jsonl"
python3 -B benchmark/resume_changes.py > "$out/changes.jsonl"
python3 -B benchmark/resume_study.py --sizes 10 --serial >> "$out/trials.jsonl"
python3 -B benchmark/resume_study.py --sizes 50 --contracts > "$out/contracts.jsonl"
```
