# Worker context isolation

The [runner](../../benchmark/isolation.py) tests whether workers need to see the entire six-question request. The parent always receives that request. Each worker gets its unchanged [assignment](../../benchmark/review_plan.json) and one of two request fields. The full version includes all questions, scheduling instructions and final answer requirements. The short version is “Research pi-fan patch handling in patches.js and test/patches.test.js. No edits.” This isolates the effect of removing the wider request as a whole. It does not separate the effects of the question list, scheduling language and final format.

Each request version runs with the standard worker system prompt and with the [brief guidance](../../benchmark/reports.py) asking workers to stay on task, cite lines and limit reports to 150 words. The same guidance is used in both brief conditions. The length target is advisory. All runs use local MiniCPM5 15B Q5, six independent workers in three slots, no evidence sharing, fresh Pi profiles and the previous six-file fixture. Each condition runs twice in reverse order across rounds. Provider caches stay warm and sampling is unseeded.

The harness uses temporary extension copies. It skips planning and times RPC submission through the final response, including retries and synthesis. The [analyzer](../../benchmark/analyze_isolation.py) checks the parent question and every initial worker payload against the intended request and assignment. It also checks isolated attempts for leakage of the complete request. Total tokens include cached input.

The [previous reporting study](reports.md) defines ten target lines across the six worker reports. Count each line once if its assigned worker explicitly cites the file and a numeric range of up to 60 lines covering it. This measures direct evidence coverage, not precision of every citation. For duplication, count first reports containing all six numbered list entries and inspect their content for false matches. The [twelve factual checks](hybrid.md#grading-key) grade the parent answer separately. Word counts use whitespace.

## Results

Runs appear in order. Time is in seconds, and words are summed across the six first reports. The all-six column counts workers who answered the full question list. The analyzer requires six numbered entries plus topics matching questions 1 and 3. Manual inspection excluded two six-part lists about a single assignment in run 7. Lines are the ten source anchors in the worker reports, while facts are the twelve checks on the parent answer.

| Run | Worker context | Guidance | Time | Calls | Tokens | Words | All six | Lines | Facts |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | Full | Standard | 551.47 | 31 | 109,801 | 1,482 | 6 | 6 | 11 |
| 2 | Isolated | Standard | 944.12 | 45 | 265,403 | 3,168 | 0 | 9 | 12 |
| 3 | Full | Brief | 409.48 | 33 | 120,850 | 1,202 | 1 | 6 | 12 |
| 4 | Isolated | Brief | 259.96 | 29 | 83,484 | 1,095 | 0 | 4 | 11 |
| 5 | Isolated | Brief | 511.13 | 33 | 141,028 | 993 | 0 | 5 | 12 |
| 6 | Full | Brief | 462.16 | 33 | 129,316 | 1,123 | 2 | 5 | 12 |
| 7 | Isolated | Standard | 767.51 | 40 | 193,172 | 3,221 | 0 | 9 | 12 |
| 8 | Full | Standard | 422.73 | 29 | 103,989 | 1,499 | 6 | 8 | 12 |

### Two-run means

| Configuration | Seconds | Worker stage s | Calls | Reported tokens | Worker output tokens | Synthesis input tokens | Reads |
|---|---:|---:|---:|---:|---:|---:|---:|
| Full | 487.10 | 408.23 | 30 | 106,895 | 12,430.5 | 4,548 | 13.5 |
| Isolated | 855.82 | 752.16 | 42.5 | 229,287.5 | 25,079.5 | 8,171.5 | 20 |
| Full + brief | 435.82 | 327.80 | 33 | 125,083 | 9,663.5 | 3,757 | 14 |
| Isolated + brief | 385.55 | 309.94 | 31 | 112,256 | 9,427.5 | 3,449.5 | 13 |

## Interpretation

All 48 workers finished. The only retry was in run 1 after a worker hit the output limit. None of the 24 isolated reports answered all six questions. Isolation alone more than doubled worker report volume versus baseline. It also removed the original request's 250-word final answer instruction from worker view. Workers used the extra room for detail about a single question. With brief guidance, 3 of 12 isolated and 2 of 12 full-context reports stayed within 150 words.

The combined condition averaged 21% faster than baseline but used 5% more reported tokens. It beat baseline by 291.51 seconds in round one and lost by 88.40 seconds in round two. It also had the lowest direct source-line coverage. Only run 4 met the 250-word parent target. The two observations per condition on one fixture do not establish a reliable latency win.

Run 1 described ownership instead of the worker-read hash check. Run 4 correctly described the second file remaining untouched but did not specify the assertion that it retained the original first marker, so it lost that point. Other answers covered all twelve facts. Citation errors remain outside the fact rubric, including a reference to line 216 of the 214-line patches.js in run 4. The last baseline correctly stated that the marker remained but then used ambiguous language about whether the replacement applied. The stale preview blocks all edits.

Keep isolation experimental. For this workload it consistently prevented duplicated answers, but it needs output guidance and further testing across tasks to justify changing the default. Replaying this fixed plan also cannot establish whether a planner would preserve all necessary user constraints when preparing self-contained assignments.

## Reproduction

From the repository root with Pi and MiniCPM5 15B Q5 on port 8081, run the commands below. The [raw trace](../../benchmark/isolation.jsonl) contains the worker inputs and reports. Final fact grading and interpretation of the numbered lists are manual.

```sh
python3 -B benchmark/isolation.py > benchmark/isolation.jsonl
python3 -B benchmark/analyze_isolation.py
```
