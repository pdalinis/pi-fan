# Hybrid read sharing on pi-fan

The [research prototype](../../benchmark/hybrid.js) combines automatic peer evidence with a batch-local read cache. Only the benchmark's temporary extension copy uses it. The fixture is immutable and all workers use the same local provider. This cache does not handle live file changes or patch authorship.

Each peer gets up to 16,000 characters of successful reads on existing requests. The cache matches stage, path, offset and limit. A duplicate request joins an in-progress read or gets a copy of its completed result. Failed calls are evicted. A cache hit still counts as a model-requested read. An underlying execution means a call to Pi's read tool, which may itself use operating system caches.

Both trials use local MiniCPM5 15B Q5 for planning, six research workers, and synthesis, with three parallel slots. The same prompt asks for six answers in one stage. The planner generates the assignments independently. The fixture includes index.js, patches.js, package.json, README.md, test/patches.test.js and test/test_package.py. Timing includes planning through the final answer, excluding startup and grading. Reported token totals include cached input. Provider caches were left warm.

## Grading key

One point per supported fact in the final answer, excluding recovery diagnostics. The two checks in each row are independent.

| Question | First check | Second check |
|---|---|---|
| Path handling | Rejects parent traversal components | Checks for symlinks along the path |
| Replacement conflicts | Looks for a second occurrence of oldText | Compares intersecting replacement ranges |
| Stale preview | Checks content hash | Checks executable flag |
| Text input | Rejects invalid UTF-8 | Rejects embedded NUL |
| Read and creation | Worker read hash must match the current file | Creation conflicts with an existing file or another creation proposal |
| Stale test | Writes user content to the proposed new path | Other file retains the original first marker |

## Results

| Measure | Baseline | Hybrid |
|---|---:|---:|
| Checks covered | 12/12 | 12/12 |
| End to end | 428.13 s | 510.11 s |
| Worker stage | 283.03 s | 456.84 s |
| Model calls | 28 | 19 |
| Read requests | 12 | 10 |
| Underlying read executions | 12 | 2 |
| Uncached input | 33,166 | 45,414 |
| Output | 13,020 | 12,991 |
| Cached input | 41,174 | 19,665 |
| Total reported tokens | 87,360 | 78,070 |
| All tool time summed across workers | 240 ms | 104 ms |

Baseline ran first. Both runs finished all six assignments without retries. Both answers exceeded 250 words by whitespace count (288 and 259). The baseline gave incorrect line numbers for checkPatch and snapshot. Both correctly described their behavior.

All six baseline workers read patches.js and test/patches.test.js. In the hybrid trial, worker 1 populated the cache. Eight later requests reused completed peer results. No request joined a pending read. Each queued worker received both complete files at startup (15,577 characters each, verified against the source). Worker 5 skipped both reads. Workers 4 and 6 requested both files again despite receiving them.

The hybrid trial saved nine model calls and 9,290 reported tokens but took 81.98 seconds longer. Cached input dropped by 21,509 tokens while uncached input increased by 12,248. Worker output grew from 8,911 to 11,560 tokens. Shorter synthesis offset much of this growth in overall output. File tools already accounted for less than a second of summed worker time. This pair cannot isolate the effect of model variability, provider caching or evidence delivery on latency.

Keep the prototype experimental. For a latency-focused follow-up, compare small assignment-specific excerpts with the full-file approach using fixed assignments, multiple runs and reversed order. Avoid assuming a reduction in reported tokens translates to lower inference time.

## Reproduce

From the repository root with Pi installed and MiniCPM5 15B Q5 served locally on port 8081, run the following commands. The [trace](../../benchmark/hybrid.jsonl) contains fixture source text.

```sh
node --test benchmark/hybrid.test.js test/patches.test.js
python3 -B benchmark/hybrid.py > benchmark/hybrid.jsonl
python3 benchmark/analyze_hybrid.py
```

The [runner](../../benchmark/hybrid.py) also accepts explicit trial order, for example `hybrid baseline`. Grade the numbered final answers against the key above.
