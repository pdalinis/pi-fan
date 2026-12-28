# Worker JSON and shorter parent review

These are two separate experiments with local MiniCPM5 15B Q5. Worker report generation tests formatting on supplied evidence. Parent review tests the fallback on previously recorded worker reports. Neither changes the installed extension.

## Review when direct assembly fails

We selected the three most recent structured cases where the parent exceeded the 249-word maximum. The [new prompt](../../benchmark/fallback.py) requests six numbered answers of roughly 20 words apiece, preserving conditions and exceptions, without process commentary. We changed only the review system prompt in a temporary replay. The parent could see the original worker output, including malformed JSON. Follow-ups stayed disabled. Each baseline is the saved review from the earlier experiment, so timing can vary with sampling and cache state.

| Evidence | Prior words | New words | Prior time | New time | Prior tokens | New tokens |
|---|---:|---:|---:|---:|---:|---:|
| [Malformed proposal report](transfer.md) | 276 | 236 | 45.02 s | 26.20 s | 3,040 | 2,345 |
| [Aligned assignments](aligned.md) | 254 | 237 | 32.40 s | 15.90 s | 2,617 | 2,007 |
| [Original structured reports](structured.md) | 337 | 263 | 107.23 s | 36.94 s | 5,199 | 2,940 |
| Total | 867 | 736 | 184.65 s | 79.04 s | 10,856 | 7,292 |

Across these selected failures, review time fell 57.2% and reported tokens fell 32.8%. Both versions needed one call per case. The shorter prompt met the length requirement twice. Each answer still covered all 12 checks from the [proposal](transfer.md#grading-key) or [patch](hybrid.md#grading-key) rubric, including the overlap comparison against prior ranges. The aligned answer described comparing ranges without giving the exact inequality. The structured answer repeated incorrect references for the property comparison and read hash storage. The brief prompt is a soft target and does not guarantee length or citation accuracy. These measurements exclude worker time.

## Worker report generation

The [paired test](../../benchmark/schema_reports.py) uses the same six proposal assignments as the previous transfer test and a seventh formatting challenge asking for the exact JavaScript regex literal. Both modes get identical selected source excerpts and plain reporting instructions. Calls run serially against the local chat completions endpoint, with temperature zero, seed 41, a 4,096-token cap and alternating order. Only the schema arm requests a strict JSON schema with four required fields. Timing includes generation and local HTTP overhead. This isolates final reporting and excludes file discovery, tool calls and Pi execution. It does not establish that a provider supports the same schema alongside worker tools.

| Measure | Prompt only | Strict schema |
|---|---:|---:|
| Parseable JSON | 7/7 | 7/7 |
| Passed report validation | 5/7 | 7/7 |
| Required facts in six standard reports | 12/12 | 11/12 |
| Standard batch route | Review | Direct, 178 words |
| Six standard calls | 93.59 s | 90.14 s |
| Six standard calls, tokens | 5,567 | 5,418 |
| Exact regex after JSON decoding | Yes | Yes |
| Regex challenge | 52.81 s | 11.94 s |
| Seven calls, total time | 146.40 s | 102.08 s |
| Seven calls, total tokens | 7,682 | 6,106 |

Both modes escaped the regex correctly. The earlier invalid escape did not recur in this isolated test. Prompt-only reports for object extraction and task ownership omitted the required gap flag. The schema reports passed validation but described the rationale as a nonempty string without specifying the trim check. A whitespace-only string is nonempty and still fails. Under the nonblank-string grading rule that costs one point. Coverage is manually graded on the raw findings before any parent review. No parent ran on these new reports.

The schema saved 3.7% of time and 2.7% of tokens on the six standard calls. The single regex challenge explains most of the larger seven-call difference. Each pair was sampled once and the second call can benefit from prompt caching. Keep the schema experimental until tested with live worker tools and repeated questions. The shorter fallback also needs an independent length check.

## Reproduction

Inspect the [metrics](../../benchmark/fallback_results.json), [worker responses](../../benchmark/schema_reports.jsonl) and [parent replays](../../benchmark/fallback.jsonl). From the project root, run the offline checks below.

```sh
python3 -B benchmark/analyze_fallback.py
python3 -B -m unittest discover -s benchmark
node --test test/patches.test.js benchmark/hybrid.test.js benchmark/selective.test.js
```

These commands replace the saved samples using the local model on port 8081. Regrade facts and citations manually after resampling.

```sh
python3 -B benchmark/fallback.py > benchmark/fallback.jsonl
python3 -B benchmark/schema_reports.py > benchmark/schema_reports.jsonl
python3 -B benchmark/analyze_fallback.py > benchmark/fallback_results.json
```
