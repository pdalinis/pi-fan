# Direct assembly with separate file citations

Two fresh local MiniCPM5 15B Q5 runs used the same six patch questions, three concurrent workers, isolated assignments and no board. Each worker received the original subquestion and its primary source path. Compared with the [previous structured experiment](structured.md), we removed instructions to number the answer, give line numbers and search for extra test coverage. The second run also asked workers to omit code snippets, repeated function names and quoted errors while keeping necessary literal values and exceptions.

The [validator](../../benchmark/analyze_aligned.py) checks the common JSON schema, expected paths, distinct nonempty findings, gap flags, common inline citation patterns and the overall word count. It keeps both findings, normalizes whitespace and adds punctuation, numbering and file references. Each accepted finding is checked against its corresponding output line. Fifteen words per finding is a prompt target. The hard limit is fewer than 250 whitespace-delimited words for the whole direct answer. The original parent review was replayed on each set of reports with follow-ups disabled.

## Results

| Worker prompt | Worker seconds | Worker calls | Worker tokens | Direct words | Review words | Review seconds | Review tokens | Selected |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Aligned | 165.41 | 26 | 66,166 | 260 | 254 | 32.40 | 2,617 | Review |
| Aligned with plain language request | 189.97 | 26 | 70,132 | 235 | 240 | 29.40 | 2,442 | Direct |

Each parent review used one call. Each validation took under 1 ms. All twelve reports had the required structure and separate source paths. The first review exceeded the word limit itself. In the second run, direct assembly reduced estimated time from 219.37 to 189.97 seconds (13.4%) and tokens from 72,574 to 70,132 (3.4%). The first run including review still finished within eight seconds of the second run without review.

Across the two runs, routing saved 29.4 seconds out of 417.18 (7.0%), one of 54 calls and 2,442 of 141,357 tokens (1.7%) compared with always reviewing. These are sums of measured stages with cached input included, excluding planning and delivery. There was one sample per prompt, so differences between worker runs may reflect sampling or cache state. The previous structured run required 51 tool calls versus 35 and 37 here. Narrowing the research tasks also changes the amount of work.

## Quality

All four answers covered the [12 rubric facts](hybrid.md#grading-key), including the two facts about the stale preview. Both direct answers preserved the identical-edit exception that the earlier sentence trimmer could lose. The second worker set still included snippets and error text. Both the direct answer and the parent repeated an extra claim about a later stale-read failure without mentioning the intervening rewrite on [line 45](../../test/patches.test.js#L45). Both described the second search as starting after start+1, although [line 153](../../patches.js#L153) includes that position. In the first set, 640 characters is the maximum excerpt length, and the stored hash uses Map.get. Coverage alone does not guarantee precision.

Keep this experimental. Direct routing worked on one of two samples. A useful next test is to repeat the plain prompt on other independent questions and track both unsupported details and word-limit compliance after fallback.

## Reproduction

Inspect [saved answers and metrics](../../benchmark/aligned_results.json) or rerun the offline checks from the repository root.

```sh
python3 -B benchmark/analyze_aligned.py
python3 -B -m unittest discover -s benchmark
node --test test/patches.test.js benchmark/hybrid.test.js benchmark/selective.test.js
```

To replace the saved samples with a local model on port 8081, run these commands in order and grade the new answers manually.

```sh
python3 -B benchmark/aligned.py > benchmark/aligned_reports.jsonl
python3 -B benchmark/aligned.py review > benchmark/aligned_review.jsonl
python3 -B benchmark/aligned.py plain > benchmark/plain_reports.jsonl
python3 -B benchmark/aligned.py plain review > benchmark/plain_review.jsonl
python3 -B benchmark/analyze_aligned.py > benchmark/aligned_results.json
```
