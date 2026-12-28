# Worker generation limits

The [runner](../../benchmark/budgets.py) uses the [isolated worker context](isolation.md) with the 150-word guidance, the same six assignments on pi-fan patch handling and three parallel slots. MiniCPM5 15B Q5 runs locally. The harness sets a maximum output token count on every worker generation, including tool turns, retries and follow-ups. The limit resets each turn. Parent review and synthesis retain the model's 4,096-token setting. The test uses a temporary extension copy and leaves the installed extension alone.

Each cap runs twice in ascending then descending order, with fresh Pi profiles and warm provider caches. As before, sampling is unseeded. The fixed plan bypasses planning. Timing covers RPC submission through the final answer. Total tokens include cached input and all recovery calls. The [analyzer](../../benchmark/analyze_budgets.py) checks outbound worker payloads, generated counts, assignments, usage totals and the absence of the original multi-question request from worker inputs.

The [twelve factual checks](hybrid.md#grading-key) apply to the final response, excluding recovery diagnostics. The [ten citation checks](reports.md) measure assigned source lines covered in initial reports. Missing reports earn no line credit. A partial worker can still supply excerpts to the parent. A worker response counts as truncated when the model reports a length stop.

## Results

Trials appear in execution order. Time and stage time are seconds. The stage column includes worker recovery. Calls and tokens cover all models. Worker stops and parent stops count individual length-limited responses, so a worker can appear twice. Done counts workers that returned a complete report. Facts are scored from the final answer only.

| Trial | Cap | Time | Stage | Calls | Tokens | Worker stops | Retries | Done | Parent stops | Facts |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 512 | 538.31 | 346.86 | 54 | 184,295 | 10 | 5 | 2 | 0 | 4/12 |
| 2 | 1,024 | 595.82 | 320.02 | 35 | 109,985 | 1 | 1 | 6 | 2 | 0/12 |
| 3 | 2,048 | 429.02 | 289.06 | 31 | 108,938 | 0 | 0 | 6 | 1 | 8/12 |
| 4 | 4,096 | 469.22 | 277.81 | 33 | 113,644 | 0 | 0 | 6 | 1 | 12/12 |
| 5 | 4,096 | 375.90 | 246.60 | 29 | 85,388 | 0 | 0 | 6 | 0 | 12/12 |
| 6 | 2,048 | 362.97 | 260.91 | 29 | 92,002 | 0 | 0 | 6 | 0 | 12/12 |
| 7 | 1,024 | 462.96 | 271.16 | 30 | 98,891 | 0 | 0 | 6 | 1 | 12/12 |
| 8 | 512 | 341.15 | 294.91 | 41 | 118,317 | 8 | 3 | 3 | 0 | 6/12 |

### Two-run comparisons

| Cap | Mean seconds | Mean worker stage s | Mean calls | Mean tokens | Worker stops | Worker retries | Workers done | Lines covered | Parent facts |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 512 | 439.73 | 320.88 | 47.5 | 151,306 | 18 | 8 | 5/12 | 3/20 | 10/24 |
| 1,024 | 529.39 | 295.59 | 32.5 | 104,438 | 1 | 1 | 12/12 | 11/20 | 12/24 |
| 2,048 | 396.00 | 274.99 | 30 | 100,470 | 0 | 0 | 12/12 | 8/20 | 20/24 |
| 4,096 | 422.56 | 262.20 | 31 | 99,516 | 0 | 0 | 12/12 | 14/20 | 24/24 |

The outbound limits matched the configured caps for all 269 worker requests. Each reported output count was within its cap. No worker generated more than 1,451 tokens per call in either of the two higher-cap conditions. The difference in elapsed time between these settings cannot be credited to stopping generation sooner. The 4,096 condition had the shorter worker stage, while 2,048 spent less time in synthesis.

### Failure analysis

- At 512, seven worker assignments ended partial. Run 1 covered questions 1 and 3. Run 8 covered 2, 3 and 4. Guesses explicitly flagged as unverified received no credit. Repeated generations and cached context pushed total token usage above every other setting.
- At 1,024, one worker recovered on retry. In run 2 both parent synthesis calls hit 4,096 tokens and produced no final answer. Its zero reflects the failed run, not a score on the completed worker reports. Run 7 recovered with a second synthesis call.
- At 2,048, run 3 ended partway through answer 4 after providing both text checks. Questions 5 and 6 received no credit. The extension reported six workers finished and returned truncated text without a warning. Run 6 covered all twelve facts.
- At 4,096, run 4 recovered after a length-limited synthesis call. Run 5 completed in a single synthesis call. Both covered the twelve facts, although line references were sometimes wrong. Run 5 also overstated the path guard by implying it rejected ordinary whitespace.

In the research path, `reviewFindings` can return nonempty text on a length stop. The caller requests another answer when the first one is empty. The worker length check in `ask` does not cover parent synthesis. Record parent completion status separately and test an explicit incomplete-answer warning or a bounded recovery before lowering worker limits. For now retain the existing model limit. These are two observations per condition on one model and one fixed plan, with parent failures and sampling variation.

## Reproduction

Run from the repository root with Pi and the local model on port 8081. The [trace](../../benchmark/budgets.jsonl) includes worker inputs, model limits, stop reasons and final messages. Grade factual coverage separately using the rubric above.

```sh
python3 -B benchmark/budgets.py > benchmark/budgets.jsonl
python3 -B benchmark/analyze_budgets.py
```
