# Selective evidence in a six-worker review

The experiment replays the [six assignments](../../benchmark/review_plan.json) from the earlier hybrid baseline. The same local MiniCPM5 15B Q5 model runs six workers in three slots and produces the final answer. Planning is bypassed in every condition. Timings start at RPC prompt submission and end after synthesis. The [original twelve checks](hybrid.md#grading-key) grade only the final response. This experiment uses temporary extension copies and the immutable six-file pi-fan fixture.

- Baseline workers have independent read tools.
- Full sharing reuses matching reads and sends peers up to 16,000 characters of read results per worker per batch.
- Selective sharing uses that same cache. A [lexical selector](../../benchmark/selective.js) matches words in the assignment to JavaScript functions and test blocks, giving more weight to headings. It skips unrelated paths when files are named explicitly. Each eligible read contributes at most one contiguous passage of up to 2,400 characters. It uses no model call.

In both sharing modes a worker may request the file again. A cache hit saves a tool execution but still consumes a model turn if the model requests it separately. Timing includes any retries and follow-ups. Reported token totals include cached input. The provider cache remains warm across runs.

## Results

Runs appear in execution order. After the first selective run, I added a fourth condition that suppresses repeated delivery of the same path, starting line and text to a worker within a batch. Different read ranges can cover the same function.

| Mode | Facts | Total s | Worker stage s | Calls | Input | Output | Cached | Total tokens | Characters delivered |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Baseline | 12/12 | 508.58 | 429.52 | 30 | 34,958 | 13,701 | 68,990 | 117,649 | 0 |
| Selective | 12/12 | 454.14 | 343.79 | 22 | 40,472 | 11,770 | 33,933 | 86,175 | 14,570 |
| Full | 12/12 | 722.40 | 650.06 | 25 | 55,396 | 19,059 | 44,894 | 119,349 | 74,418 |
| Selective with duplicate suppression | 12/12 | 414.45 | 366.98 | 24 | 33,360 | 11,236 | 44,429 | 89,025 | 5,637 |

| Mode | Read requests by worker 1–6 | Total requests | Pi read executions | Completed cache hits | Delivered passages |
|---|---|---:|---:|---:|---:|
| Baseline | 2, 2, 3, 2, 2, 9 | 20 | 20 | 0 | 0 |
| Selective | 2, 2, 2, 4, 2, 2 | 14 | 7 | 7 | 16 |
| Full | 2, 3, 2, 2, 2, 2 | 13 | 5 | 8 | 13 |
| Selective with duplicate suppression | 2, 2, 2, 2, 2, 2 | 12 | 2 | 10 | 5 |

## Interpretation

All workers requested both files in every run. The baseline's sixth worker alone accounted for seven of its eight extra reads beyond that minimum. Full sharing incurred an output-limit retry on question 5. No read joined an in-progress operation.

The selective run used the fewest reported tokens, but uncached input rose 16% versus baseline. Different read ranges delivered seven identical repeats (6,629 characters) out of 16 passages. The fourth run used 24% fewer reported tokens and took 19% less wall time than baseline. Most token savings were cached input. No overlapping ranges were requested in this fourth run, so the suppression rule was exercised by the automated test only. Its worker stage was 23 seconds slower than plain selective sharing. Shorter synthesis explains the overall lead over that run.

The twelve checks measure coverage. Every final answer exceeded the requested 250 words (327, 285, 277 and 307 words respectively, using whitespace counts). Several line references were inaccurate, including the baseline's combineProposals line range and the selective run's checkPatch location. The fourth answer contradicted itself about the path needing to be a string. It still identified both required path checks, rejecting parent traversal and symlink components.

Keep this as an experiment. One run per condition, different read ranges, warm caches and variable generation lengths prevent attribution of the timing differences to the selector. A useful control is a cache-only trial with the same fixed assignments and no injected text. Repeat in reversed order before considering default changes.

## Reproduction

Run with Pi installed and MiniCPM5 15B Q5 available on localhost port 8081. The [trace](../../benchmark/selective.jsonl) contains fixture code. The analyzer verifies assignment identity, usage totals and line alignment for selected snippets. Grade the final answers separately against the linked rubric.

```sh
node --test benchmark/hybrid.test.js benchmark/selective.test.js test/patches.test.js
python3 -B benchmark/selective.py > benchmark/selective.jsonl
python3 benchmark/analyze_hybrid.py benchmark/selective.jsonl
```

The runner accepts a custom trial order, for example `python3 -B benchmark/selective.py unique full selective baseline`.
