# GPT-5.4 Nano and Sonnet 5 in pi-fan

The [runner](../../benchmark/nano_matrix.py) uses the same six-question documentation and implementation tasks and [24 factual checks](transfer.md#grading-key) as the earlier [MiniCPM comparison](review-matrix.md). Each task has a live plan, six workers, three parallel slots, board off, a 32,768-token configured context and a 4,096-token output limit. The parent plans and synthesizes. Workers perform research and any follow-ups. The projects are temporary copies of files from v0.4.0. The documentation order is A, B, C, D and the implementation order is reversed. Each cell is one run per task. No provider cache flush or fixed seed was used.

The two workflows answer different questions. The focused experiment uses the previous benchmark's file restrictions, structured reports and focused review. The release runs use pi-fan 0.4.0's normal research workflow with measurement hooks. Both include planning and the final answer. Timing excludes Pi startup. Trials ran sequentially. These small research tasks do not test code generation or patch correctness.

We used the configured LiteLLM endpoint and model IDs `gpt-5.4-nano` and `claude-sonnet-5`. Both used the OpenAI-compatible chat completions interface. Nano was registered only in isolated benchmark profiles. Estimates use the supplied Nano rates of $0.20 per million uncached input tokens, $0.02 for cached input and $1.25 for output. Sonnet uses profile rates of $2, $0.20 and $10 respectively, plus $2.50 for cache writes. Totals include cache reads. Estimated cost is based on reported usage and may differ from actual charges.

## Focused experiment

| Parent | Workers | Facts | Seconds | Model calls | Tools | Tokens | Estimated USD |
|---|---|---:|---:|---:|---:|---:|---:|
| A · Nano | Nano | 24/24 | 41.83 | 40 | 33 | 73,420 | 0.02562 |
| B · Nano | Sonnet | 22/24 | 58.72 | 41 | 33 | 124,134 | 0.21727 |
| C · Sonnet | Nano | 24/24 | 57.76 | 38 | 23 | 68,696 | 0.06232 |
| D · Sonnet | Sonnet | 24/24 | 62.32 | 47 | 31 | 117,808 | 0.22570 |

A answered both tasks within the 250-word limit. B missed the history threshold and excerpt priority. C incorrectly implied that sharing can only be enabled with Auto and used a misleading nested field name in the proposal answer. D added an unsupported provider compatibility condition and wrote 334 words for the implementation task. The scores count requested facts and exclude these additional issues. All four pairs invoked synthesis on both tasks.

In the historical focused comparison MiniCPM alone took 379.85 seconds, used 82,000 tokens and covered 24/24 facts. Nano alone was about 9.1 times faster and used 10.5% fewer tokens. Local compute was unpriced. The earlier all-Sonnet reference took 80.49 seconds versus 62.32 here. These are separate runs on different dates and the README and source fixture have changed. The historical comparison is directional.

## Released workflow

| Parent | Workers | Facts | Seconds | Model calls | Tools | Tokens | Estimated USD |
|---|---|---:|---:|---:|---:|---:|---:|
| A · Nano | Nano | 24/24 | 167.53 | 90 | 338 | 749,586 | 0.14904 |
| B · Nano | Sonnet | 22/24 | 78.67 | 44 | 26 | 139,262 | 0.20399 |
| C · Sonnet | Nano | 24/24 | 103.58 | 55 | 136 | 320,276 | 0.12386 |
| D · Sonnet | Sonnet | 24/24 | 73.51 | 54 | 37 | 153,040 | 0.23089 |

| Pair | Docs seconds | Implementation seconds | Docs tokens | Implementation tokens | Words per answer |
|---|---:|---:|---:|---:|---|
| A | 126.78 | 40.75 | 671,022 | 78,564 | 208, 220 |
| B | 52.43 | 26.24 | 93,745 | 45,517 | 225, 256 |
| C | 57.68 | 45.90 | 253,386 | 66,890 | 145, 236 |
| D | 40.43 | 33.08 | 96,034 | 57,006 | 193, 248 |

All implementation answers covered the required facts. A described the linked-task test as strict identity even though it asserts deep equality. B exceeded the implementation word limit. In the documentation answer B quoted both correct history facts but then labeled the answer unresolved and offered a conflicting interpretation. I withheld both points for that unresolved answer. Counting mentions alone would give B 24/24.

C saved 46% of D's estimated cost and took 41% longer. A spent 282 tool calls on documentation alone, including overlapping searches and reads. The scoped focused experiment greatly reduced A's tool use. It changed several aspects of the workflow together, so this experiment does not isolate their individual effects.

### Evidence

The [focused trials](../../benchmark/nano_focused.jsonl) and [release trials](../../benchmark/nano_release.jsonl) contain the answers and per-model token breakdowns. From the working tree, run `python3 -B benchmark/analyze_nano_matrix.py` to check totals and prices. These are local benchmark artifacts. The live runner also depends on local experiment scripts from the earlier matrix. Results are a single pass over two read-only tasks and do not support broad model rankings.

### Sensitivity to the all-Nano documentation run

I repeated only A's release documentation case after seeing its high tool count. The [repeat](../../benchmark/nano_repeat.jsonl) covered 12/12 facts in 84.75 seconds, with 159 tools, 45 model calls, 267,349 reported tokens and an estimated $0.05608. Two recovery sequences included one aborted call and one error, so provider usage may be incomplete. All six workers completed. Substituting this observation for the first documentation run would put A at 125.50 seconds and $0.08446 across both tasks. That would change the cost ranking. The main table preserves the first run.
