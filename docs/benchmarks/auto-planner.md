# Auto sharing planner pilot

Can the orchestrator recognize when two workers could use a shared board? This pilot checks the plan before workers run. It measures neither answer quality nor the time, cost or tokens saved by sharing.

## Method

The [20 prompts and expected decisions](../../benchmark/auto_planner.py) were fixed before running either model. Ten favor sharing because workers are likely to repeat searches or need matching interfaces. Ten favor isolation, including unrelated lookups, independent reviews and three ordered dependencies. The labels are engineering judgments. Some prompts explicitly describe the overlap or independence. This small, deliberately balanced set does not estimate how frequently sharing helps in normal use.

Each model saw each prompt once in the same order. Pi 1.10.0 loaded a temporary copy of the working tree extension with a fresh profile, two workers, two parallel slots and `/fan-sharing auto`. The harness stops after planning and any ordinary assignment-count correction. It records no worker responses or project contents. The models ran concurrently on separate backends. Timings cover the Pi command through the planning result, excluding Pi startup. Tokens are provider-reported totals, including cache reads where reported.

- **Decision accuracy** counts an explicit boolean matching the expected label. A missing or malformed value is a miss even if the fallback is correct. The proposed threshold is 18 of 20 per model.
- **Board matches** also account for stage eligibility. With two workers, only a positive decision and two assignments in the same stage would create a board. This is inferred from the plan.
- **Ordered dependencies** require two different stages. Keeping the board off alone cannot guarantee correct staging.

## Reproduction

Run from the repository root with Pi installed. The local script expects MiniCPM5 15B Q5 on port 8081. The Sonnet script uses the configured Pi LiteLLM profile and incurs provider usage. Each command writes sanitized JSON lines to standard output.

```sh
python3 -B benchmark/auto_planner.py local > local.jsonl
python3 -B benchmark/auto_planner.py sonnet > sonnet.jsonl
python3 -B benchmark/analyze_auto_planner.py local.jsonl sonnet.jsonl
```

## Results

| Planner and raw data | Decision accuracy | Board matches | Ordered dependencies staged | Calls | Total tokens | Median seconds |
|---|---:|---:|---:|---:|---:|---:|
| [MiniCPM5 15B Q5](../../benchmark/auto_local.jsonl) | 17/20 (85%) | 17/20 | 2/3 | 20 | 44,545 | 35.09 |
| [Sonnet 5 via LiteLLM](../../benchmark/auto_sonnet.jsonl) | 15/20 (75%) | 16/20 | 1/3 | 20 | 29,605 | 5.50 |

All 40 plans returned a boolean in one call. Neither model reached 90%. They disagreed on eight prompts.

- MiniCPM left sharing off for CLI implementation and tests (`flags`), tracing cache keys (`cache`) and matching retry documentation to implementation (`docs`). A detailed plan could already settle the interface in the first and third cases. Worker runs would establish whether sharing adds value.
- Sonnet turned sharing on for unrelated lookups (`separate`, `readme`) and all three ordered dependencies. Only `serial-review` separated the workers into stages, preventing board creation. Sonnet missed the ordering in `serial-design` and both models missed it in `serial-repro`. MiniCPM got the sharing decision right on that last prompt despite the ordering error.

Keep Auto opt-in. For the next experiment, ask the planner to schedule required dependencies first and enable sharing only when same-stage workers could use a specific discovery that the initial assignments cannot already convey. Check the revised prompt on fresh examples before drawing release conclusions. A comparison with Always and Never still needs full worker runs.

## Follow-up experiment

The revised prompt asks the planner to choose stages first and gives examples of common evidence, interface coordination and unrelated lookups. The models repeated the original 20 prompts and then ran 10 previously unseen prompts, five per expected decision. We fixed the new cases before either run. Each prompt ran once per model. Only the revised wording ran on the new set, so that set checks the accuracy target without measuring a change from baseline.

### Original cases

| Model and prompt | Correct | Board matches | Dependencies separated | Calls | Tokens | Total seconds | Median seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| MiniCPM original | 17/20 | 17/20 | 2/3 | 20 | 44,545 | 697.87 | 35.09 |
| [MiniCPM revised](../../benchmark/auto_local_revised.jsonl) | 17/20 | 17/20 | 3/3 | 21 | 53,920 | 920.97 | 24.44 |
| Sonnet original | 15/20 | 16/20 | 1/3 | 20 | 29,605 | 105.28 | 5.50 |
| [Sonnet revised](../../benchmark/auto_sonnet_revised.jsonl) | 15/20 | 16/20 | 1/3 | 20 | 28,645 | 92.57 | 4.63 |

MiniCPM corrected `flags` and `docs`, still missed `cache`, and newly missed `schema` and `serial-repro`. Separating the stages prevented sharing on `serial-repro` but also prevented the requested parallel work on `metrics`. The `flags` plan needed an assignment-count retry, taking 152.54 seconds across two calls. MiniCPM used 21% more tokens and 32% more total planning time across the set. Its median fell, so the long cases matter for interpreting speed. Sonnet made the same five errors as before. Single observations cannot isolate the effect of wording from run-to-run variation.

### Fresh cases with the revised prompt

| Model | Correct | Board matches | Dependencies separated | Calls | Tokens | Total seconds | Median seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| MiniCPM | 7/10 | 7/10 | 2/2 | 10 | 29,507 | 551.92 | 52.86 |
| Sonnet | 7/10 | 8/10 | 1/2 | 10 | 14,712 | 50.95 | 4.81 |

MiniCPM missed the common rounding policy, export format and queue payload. Sonnet enabled sharing on unrelated license and runtime checks and on both ordered requests. Stage separation prevented a board for the checkout review.

Both models fell short of 90% on each set. Keep the original wording and leave Auto opt-in. The next test could ask for a specific finding that peers could exchange and check whether identifying one reduces unnecessary sharing. Measure actual worker outcomes before changing the default.

To reproduce the follow-up, use the same environment as the pilot. The harness applies the revised wording to a temporary extension copy. Running the analyzer without arguments checks all saved result files.

```sh
python3 -B benchmark/auto_planner.py local both --revised > local-revised.jsonl
python3 -B benchmark/auto_planner.py sonnet both --revised > sonnet-revised.jsonl
python3 -B benchmark/analyze_auto_planner.py local-revised.jsonl sonnet-revised.jsonl
```

## Structured coordination experiment

This experiment replaces the boolean in a temporary two-worker planner with three fields. The planner classifies the relationship, identifies workers by their positions in the task list and names the finding to exchange. The original extension stays unchanged. The [benchmark code](../../benchmark/auto_planner.py) applies this variant after loading the extension and before Pi starts. Both models ran the same 30 cases once. The second set of ten was already used in the wording experiment, so it is a repeat set here.

The [decision function](../../benchmark/auto_coordination.js) checks three possibilities.

- **Independent** requires an empty worker list and an empty finding. The board stays off.
- **Handoff** requires a producer, a distinct consumer and a nonempty finding. The board stays off. Stage order is checked separately.
- **Exchange** requires both worker numbers exactly once and a nonempty finding. The board can open only when the workers share a stage.

A nonempty finding passes the string check even if it is vague. The experiment does not establish that a worker would actually post or use that finding.

### Scoring

**Valid and correct** uses the same on/off labels as the earlier experiments. Missing or inconsistent fields count as misses and leave sharing off. **Board matches** includes that fallback and stage eligibility. **Relationship matches** scores the three-way label alone, including whether an ordered task was identified as a handoff. **Inferred pair** is an additional offline check devised after observing invalid worker lists. It ignores those lists and uses a board when the label is exchange, the finding is nonempty and both assignments share a stage. This is only meaningful for two workers. It uses the same responses and adds no model calls.

```sh
python3 -B benchmark/auto_planner.py local both --structured > local-structured.jsonl
python3 -B benchmark/auto_planner.py sonnet both --structured > sonnet-structured.jsonl
python3 -B benchmark/analyze_auto_planner.py local-structured.jsonl sonnet-structured.jsonl
node --test benchmark/auto_coordination.test.js
```

### Results across the 30 cases

| Model and planner | Valid and correct | Board matches | Dependencies separated | Calls | Total tokens | Total seconds |
|---|---:|---:|---:|---:|---:|---:|
| MiniCPM revised boolean | 24/30 | 24/30 | 5/5 | 31 | 83,427 | 1,472.89 |
| [MiniCPM structured](../../benchmark/auto_local_structured.jsonl) | 12/30 | 17/30 | 5/5 | 30 | 71,029 | 1,065.21 |
| Sonnet revised boolean | 22/30 | 24/30 | 2/5 | 30 | 43,357 | 143.52 |
| [Sonnet structured](../../benchmark/auto_sonnet_structured.jsonl) | 4/30 | 19/30 | 4/5 | 31 | 49,399 | 155.08 |

The comparison uses the previous wording experiment because it covered all 30 cases. On the original 20 cases alone, the shipped boolean prompt would have matched the expected board state 17 times for MiniCPM and 16 times for Sonnet. Structured coordination scored 12 and 13 respectively. The two 10-case repeats scored 5 and 6.

| Structured planner | Invalid decisions | Relationship matches | Inferred pair matches | Expected boards enabled | Unexpected boards enabled |
|---|---:|---:|---:|---:|---:|
| MiniCPM | 10 | 17/30 | 17/30 | 2/15 | 0/15 |
| Sonnet | 26 | 23/30 | 23/30 | 4/15 | 0/15 |

MiniCPM listed both workers on ten independent decisions. The Sonnet configuration returned the pair [1, 1] on 26 cases. The traces do not establish whether this repetition came from the model or the serving stack. Sonnet needed one assignment-count retry on the CLI implementation and tests case. Allowing implicit worker identities in the offline replay recovered four expected Sonnet boards, leaving seven missed opportunities. Neither model reached the 27/30 threshold.

Keep the boolean planner and leave Auto opt-in. The structured version suppressed every unexpected board but missed most of the desired boards. The next useful measurement is whether the board improves worker outcomes on the cases labeled for sharing. These runs ended before dispatch, so elapsed time and token totals cover planning only.
