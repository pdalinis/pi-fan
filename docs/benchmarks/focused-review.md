# Configuration C with focused follow-ups

Two fresh [Configuration C](sonnet-parent.md) runs used Sonnet for planning and review and local MiniCPM5 15B Q5 for the workers. The six-worker plan, three concurrent slots, file checks, disabled board, 32,768-token context and 4,096-token output cap are unchanged. The [benchmark patch](../../benchmark/focused_review.py) asks the planner to leave citations to the worker protocol and the reviewer to accept a file or function reference. Follow-up tool calls require a reason of missing fact or conflict. The reviewer judges whether the reason applies. Follow-up inputs focus on the assignment and gap.

| Task | Previous time | New time | New calls | New tokens | Estimated API cost | Final words | Facts |
|---|---:|---:|---:|---:|---:|---:|---:|
| Documentation | 164.00 s | 127.15 s | 19 | 37,274 | $0.017852 | 178 | 12/12 |
| Implementation | 670.74 s | 190.84 s | 22 | 45,493 | $0.023900 | 254 | 12/12 |

| Across both tasks | Original C | Revised C |
|---|---:|---:|
| End-to-end seconds | 834.74 | 317.99 |
| Model calls | 66 | 41 |
| Tool calls | 68 | 29 |
| Input excluding cache | 75,759 | 41,245 |
| Cache reads | 56,483 | 30,644 |
| Output | 26,200 | 10,878 |
| Total tokens | 158,442 | 82,767 |
| Workers recalled | 6 | 0 |
| Estimated API cost | $0.057372 | $0.041752 |
| Required facts | 24/24 | 24/24 |
| Under 250 words | 2/2 | 1/2 |

Per-call traces confirm four Sonnet calls and 37 local calls. Both batches required review. The first repeated a filename inline and the second reached 359 words before synthesis. Neither needed retries. The planner still asked for quotes or file and line references in five documentation assignments. The revised reviewer accepted the facts without requiring extra citations. This does not demonstrate that planner instructions alone resolve the conflict. The new implementation answer added an unnecessary opening sentence and exceeded the length limit. Its wording about NUL bytes is imprecise because parseProposal checks newText specifically. Scores count [required facts](transfer.md#grading-key).

Time fell 61.9% and reported tokens fell 47.8%. The original implementation follow-up stage accounts for 361.17 seconds of the 516.75-second difference. Initial worker time also varied. This is one fresh run per task. The [all-Sonnet result](sonnet.md) took 65.79 seconds for both tasks and cost an estimated $0.223559. Revised C cost 81.3% less and took 4.8 times as long. All API costs use configured rates and exclude local compute.

## Same-evidence check

The [replay](../../benchmark/replay_focused.py) uses the original six implementation assignments and initial reports before follow-ups. All workers were eligible. We stopped after the first parent decision. Sonnet returned a 230-word answer covering 12/12 facts with zero follow-up requests, compared with six previously. The [separate replay](../../benchmark/focused_replay.jsonl) took 6.7 seconds and used 3,680 tokens at an estimated $0.012992, excluded from live totals. It supports the change in review behavior on this batch. We have not tested a live case with a genuine contradiction or missing fact.

## Reproduction

Read the [results](../../benchmark/focused_results.json) or run these offline checks from the project root.

```sh
python3 -B benchmark/analyze_focused.py
python3 -B -m unittest discover -s benchmark
node --test test/patches.test.js benchmark/hybrid.test.js benchmark/selective.test.js
```

To regenerate the traces, run the commands below with Pi, local MiniCPM on port 8081 and the configured LiteLLM account. The calls send requests and worker evidence to Sonnet, can incur charges and replace the saved samples. Regrade the new answers manually.

```sh
python3 -B benchmark/mixed.py --sonnet-parent --focused
python3 -B benchmark/replay_focused.py
python3 -B benchmark/analyze_focused.py > benchmark/focused_results.json
```
