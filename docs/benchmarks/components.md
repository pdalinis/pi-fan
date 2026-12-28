# Read caching and excerpt delivery

This experiment separates two features of the [hybrid prototype](../../benchmark/hybrid.js) in a temporary copy of pi-fan. The fixture is immutable. No changes to the installed extension are required.

| Configuration | Reuse matching reads | Automatically deliver selected passages |
|---|---|---|
| Baseline | No | No |
| Cache | Yes | No |
| Excerpts | No | Yes |
| Combined | Yes | Yes |

Each configuration runs once in table order and once in reverse. Each run starts with a new Pi profile and the same [six assignments](../../benchmark/review_plan.json), three parallel slots and local MiniCPM5 15B Q5. The fixed plan bypasses planning. The clock runs from prompt submission through the final answer, including recovery. Trials are sequential. Provider caches stay warm, with no fixed sampling seed.

The read wrapper records all four conditions. A miss executes Pi's read tool. A matching stage, path, offset and limit can reuse a previous result or join a pending read when caching is enabled. Excerpt-only mode records successful results for delivery but still executes every read. The [selector](../../benchmark/selective.js) chooses a passage of at most 2,400 characters per read, suppressing identical passages by path, starting line and text within a batch. Workers get at most 16,000 characters per batch. Only excerpt modes receive instructions about peer evidence. Each final response is graded on the [same twelve facts](hybrid.md#grading-key), separately from citation accuracy and length.

## Trial results

Time is in seconds. Input excludes model cache reads. Total includes them. The reads column counts model requests and the executions column counts calls to Pi's read implementation. The last column counts words by whitespace in the final answer.

| Run | Mode | Seconds | Calls | Input | Output | Cached | Total | Reads | Executions | Excerpts | Checks | Words |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | Baseline | 464.96 | 25 | 36,404 | 12,236 | 41,163 | 89,803 | 16 | 16 | 0 | 12/12 | 220 |
| 2 | Cache | 501.92 | 33 | 32,928 | 13,850 | 77,024 | 123,802 | 12 | 3 | 0 | 12/12 | 299 |
| 3 | Excerpts | 590.99 | 31 | 40,891 | 15,782 | 75,922 | 132,595 | 15 | 15 | 6 | 12/12 | 362 |
| 4 | Combined | 510.11 | 30 | 39,096 | 13,830 | 79,970 | 132,896 | 16 | 8 | 15 | 12/12 | 316 |
| 5 | Combined | 505.73 | 25 | 35,924 | 13,632 | 51,111 | 100,667 | 13 | 6 | 9 | 12/12 | 346 |
| 6 | Excerpts | 458.23 | 26 | 34,345 | 12,266 | 42,037 | 88,648 | 12 | 12 | 7 | 12/12 | 311 |
| 7 | Cache | 580.28 | 30 | 35,339 | 16,016 | 65,044 | 116,399 | 12 | 2 | 0 | 12/12 | 260 |
| 8 | Baseline | 534.94 | 29 | 32,537 | 15,443 | 68,966 | 116,946 | 12 | 12 | 0 | 12/12 | 314 |

## Means across both orders

| Mode | Seconds | Worker stage s | Calls | Tokens | Read requests | Read executions |
|---|---:|---:|---:|---:|---:|---:|
| Baseline | 499.95 | 411.59 | 27 | 103,374.5 | 14 | 14 |
| Cache | 541.10 | 453.87 | 31.5 | 120,100.5 | 12 | 2.5 |
| Excerpts | 524.61 | 438.23 | 28.5 | 110,621.5 | 13.5 | 13.5 |
| Combined | 507.92 | 423.10 | 27.5 | 116,781.5 | 14.5 | 7 |

All 48 workers finished without retries. Every worker requested both files in every run. Cache-only reused 19 of 24 requests, and combined reused 15 of 29. All 34 hits reused completed reads by another worker. No read joined a pending operation. Summed tool activity across all workers in a trial ranged from 195 to 369 milliseconds. File reuse alone offers little opportunity to improve end-to-end time on this fixture.

All eight answers covered the twelve facts, which leaves no headroom on that rubric. Seven exceeded 250 words. Several cited incorrect lines. For example, the first baseline associated the encoding check with unrelated tests, and the second excerpt run put checkPatch at patches.js:48 instead of its definition at line 203. Coverage alone overstates answer quality.

The baseline had the lowest mean time and token usage. Combined sharing took 45.15 seconds longer in the first block and 29.21 seconds less in the reverse block. The mean difference of 7.97 seconds is small compared with the baseline's own 69.98-second spread. Two observations per condition on one fixture cannot establish a consistent ranking. The combined trials were adjacent and the two baselines were first and last. Reverse order helps with linear timing drift but cannot remove cache or sampling effects.

Keep sharing optional. This experiment gives no repeatable speed or quality reason to enable automatic evidence delivery for this workload. The most direct next test would constrain worker output to the assigned question and check citation precision, using the same assignments and no shared evidence.

## Reproduction

Use the repository root with Pi and MiniCPM5 15B Q5 on localhost port 8081. The [raw trace](../../benchmark/components.jsonl) includes fixture source excerpts. The [analyzer](../../benchmark/analyze_components.py) validates mode flags, assignment identity, read counts, excerpt source lines and token totals. Grade the final answers separately using the linked key.

```sh
node --test benchmark/hybrid.test.js benchmark/selective.test.js test/patches.test.js
python3 -B benchmark/components.py > benchmark/components.jsonl
python3 -B benchmark/analyze_components.py
```
