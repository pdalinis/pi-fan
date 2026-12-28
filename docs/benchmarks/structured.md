# Structured worker reports

One fresh local MiniCPM5 15B Q5 run used the [fixed plan](../../benchmark/review_plan.json), three concurrent workers, isolated questions and no board. Each worker was asked for a JSON object with one source path, two findings of at most 15 words each and a gap flag. Reporting instructions overrode the plan's requests for line numbers and numbering, but workers still saw those requests. The original question asks for six numbered answers with file or function references in fewer than 250 words.

The six workers took 521.58 seconds, 33 model calls and 140,920 reported tokens including cache reads. All returned valid JSON with matching source paths and no declared gaps. Their findings totaled 54, 30, 32, 30, 73 and 42 words respectively. Only two workers met both field limits. The previous [plain report run](synthesis.md) took 711.51 seconds, 34 calls and 137,256 tokens. Single runs cannot isolate the effect of the prompt on worker speed.

## Comparison on identical reports

We replayed these reports once through the existing parent with follow-ups disabled. Offline policies reused that response whenever validation failed. The validator checks the schema, expected source paths, nonempty distinct fields, gap flag and length. It cannot verify claims. The final limit includes numbering and paths. Each candidate was manually graded against the [12 checks](hybrid.md#grading-key).

| Method | Candidate words | Facts | Decision | Added model calls | Added tokens |
|---|---:|---:|---|---:|---:|
| Current review | 337 | 12/12 | Return review | 1 | 5,199 |
| Direct, 15 words per field | 273 | 12/12 | Review | 1 | 5,199 |
| Direct, 30 words per worker | 273 | 12/12 | Review | 1 | 5,199 |
| Direct, whole answer limit | 273 | 12/12 | Review | 1 | 5,199 |
| First sentence of each field | 258 | 12/12 | Review | 1 | 5,199 |
| First sentence plus removal of selected line references | 243 | 12/12 | Return compact answer | 0 | 0 |

The parent took 107.23 seconds and exceeded the word limit itself. The limit gates direct assembly only. The last two policies were exploratory, developed after seeing worker output. Compact formatting took under 1 ms locally. Adding the measured stages gives an estimated 521.58 versus 628.81 seconds, 33 versus 34 calls and 140,920 versus 146,119 tokens. Skipping review saved 17.1% of estimated elapsed time and 3.6% of reported tokens. These totals exclude planning and delivery and do not measure a separate end-to-end run.

## Accuracy and limits

The parent repeated incorrect references for the property comparison (line 209, cited as 212–213) and read hash storage (line 42, cited as 26–28). It also attributed ambiguity and overlap detection to lines 144–149 instead of 152–166. The compact answer removed those incorrect references. File paths were preserved. Coverage does not measure readability or every claim.

A synthetic negative control showed why this formatter should stay experimental. Given “Overlapping edits fail. Identical edits are skipped.” it removed the exception and passed validation. Keep review as the default. The next test should align the assignment with the report format, keep citations separate from findings and preserve every finding intact when applying the final word limit.

## Reproduction

From the repository root, inspect the [saved decisions and outputs](../../benchmark/structured_results.jsonl) or rerun the offline checks.

```sh
python3 -B benchmark/analyze_structured.py
python3 -B -m unittest discover -s benchmark
node --test test/patches.test.js benchmark/hybrid.test.js benchmark/selective.test.js
```

To replace the traces with new samples, start the local model on port 8081 and run these commands in order. Regrade the resulting answers manually.

```sh
python3 -B benchmark/structured_reports.py > benchmark/structured_reports.jsonl
python3 -B benchmark/structured_reports.py review > benchmark/structured_review.jsonl
python3 -B benchmark/analyze_structured.py > benchmark/structured_results.jsonl
```
