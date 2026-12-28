# Worker report length and source references

Six independent workers run in three slots on local MiniCPM5 15B Q5. Each fresh Pi profile uses the same [assignments](../../benchmark/review_plan.json), six-file immutable fixture, parent question and review prompt as the [component comparison](components.md). The benchmark skips planning and times from prompt submission through the final answer. All changes apply only to temporary extension copies. No evidence sharing or read cache is enabled.

The [runner](../../benchmark/reports.py) compares the existing prompt, a brief prompt asking workers to stay on their assigned question within 150 words, and a structured prompt adding an answer, evidence bullets with precise line ranges and verbatim fragments, and gaps. Both limits are instructions. No response is truncated by the harness. Runs proceed in that order and then in reverse with warm provider caches.

The [twelve factual checks](hybrid.md#grading-key) cover the final answer. Separately, ten source lines identify evidence in the assigned worker reports. They are patches.js lines 9 and 16 (path validation), 153 and 162 (conflicts), 209 (preview properties), 28 (text checks), 148 and 144 (read hash and creation), and test/patches.test.js lines 37 and 40 (stale test mutation and other target). Each line earns at most one point when covered by an explicit file and numeric reference of up to 60 lines in that worker's first report. This measures how often a reader can reach evidence directly. It does not establish that every citation is accurate. Symbol-only references and bare line numbers do not earn points. Word counts use whitespace.

## Results

Times are seconds. The words column totals the six first reports. Short counts reports of 150 words or fewer. All six final answers covered the twelve requested facts.

| Run | Prompt | Time | Worker stage | Calls | Total tokens | Words | Short | Source lines | Final words |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | Baseline | 512.70 | 431.73 | 30 | 109,251 | 1,639 | 0 | 6/10 | 317 |
| 2 | Brief | 386.58 | 324.77 | 30 | 100,909 | 975 | 2 | 4/10 | 280 |
| 3 | Structured | 620.94 | 562.81 | 36 | 139,818 | 1,169 | 2 | 8/10 | 255 |
| 4 | Structured | 711.90 | 529.36 | 36 | 146,585 | 1,069 | 2 | 7/10 | 227 |
| 5 | Brief | 460.99 | 389.44 | 36 | 135,086 | 1,317 | 0 | 4/10 | 253 |
| 6 | Baseline | 454.04 | 378.11 | 31 | 119,638 | 1,368 | 0 | 5/10 | 242 |

### Means by prompt

Total tokens include cached input. Synthesis input includes cached context across all synthesis calls. The final column is time outside the worker stage, primarily synthesis.

| Prompt | Time | Calls | Total tokens | Uncached input | Cached input | Output | Synthesis input | Synthesis output | Outside stage |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Baseline | 483.37 | 30.5 | 114,444.5 | 37,350 | 63,898.5 | 13,196 | 4,745.5 | 2,091.5 | 78.45 |
| Brief | 423.79 | 33 | 117,997.5 | 30,705 | 74,741.5 | 12,551 | 3,803.5 | 1,836.5 | 66.68 |
| Structured | 666.42 | 36 | 143,201.5 | 33,885 | 90,646 | 18,670.5 | 5,124 | 3,424 | 120.33 |

## Interpretation

All 12 baseline reports contained numbered responses to all six questions. Five of 12 brief reports still did that, including one that appended other answers after its assignment. None of the 12 structured reports contained that six-answer list. Only two brief and four structured reports met the requested worker length. The 150-word prompt was a soft target. Across all modes, two of six final answers stayed under the separate 250-word limit.

The brief prompt reduced average report volume by 24% and average synthesis input by 20%. It was 126.12 seconds faster in the first round and 6.95 seconds slower in the second. The mean speed improvement of 12% came with more calls, 3% more total tokens and fewer of the ten target lines covered. The first brief answer also cited the wrong traversal test. The second conflated the missing-text error with the multiple-match error even though it identified the second-occurrence check.

Structured reporting provided the most direct source-line coverage but had the longest time in both rounds. Worker 5 hit its output limit and retried in run 3. In run 4 synthesis used 4,096 output tokens and then another 1,154 in a second call. That answer cited patches.js lines 224–229 for checkPatch even though the file ends at 214. The baseline also gave conflicting or inaccurate line numbers. Fact coverage should not be read as perfect accuracy.

Keep these prompts experimental. This is one six-question task with two observations per condition. The next candidate is to give workers just their assigned question plus necessary shared context, retaining the complete prompt for synthesis. Test whether removing the other five questions avoids duplicate answers more reliably than a length instruction.

## Reproduction

Use the repository root with Pi and the local model on port 8081. The [raw results](../../benchmark/reports.jsonl) include worker reports and parent responses. The [analyzer](../../benchmark/analyze_reports.py) validates the assignments and usage totals. Inspect the reports manually for repeated questions and grade final facts separately.

```sh
python3 -B benchmark/reports.py > benchmark/reports.jsonl
python3 -B benchmark/analyze_reports.py
```
