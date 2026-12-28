# Configuration C with Sonnet planning and local workers

The two new Pi runs used LiteLLM claude-sonnet-5 for the parent and local MiniCPM5 15B Q5 for workers. The [runner](../../benchmark/mixed.py) writes a temporary profile, sets the worker default and checks the model on every call. It leaves the normal Pi profile unchanged. Sonnet receives the request during planning and worker evidence during review.

We used the same [project-relative file checks](integrated.md), six workers, three concurrent slots, 32,768-token configured context and 4,096-token output cap. Sharing remained off. Time includes planning through answer delivery and excludes Pi startup. Scores count the [required facts](transfer.md#grading-key) in the final answer. Extra claims and the under-250-word requirement are separate checks.

The other configurations use the earlier [all-local](integrated.md), [local-parent](mixed.md) and [all-Sonnet](sonnet.md) traces. Each cell represents one run per task. Different plans, cache state, infrastructure and provider token accounting limit generalization. Costs use Pi's configured model rates and exclude local hardware and electricity.

## Results

| Task | Seconds | Calls | Tools | Tokens | Estimated API cost | Words | Facts |
|---|---:|---:|---:|---:|---:|---:|---:|
| Documentation | 164.00 | 22 | 20 | 46,601 | $0.0193 | 192 | 12/12 |
| Implementation | 670.74 | 44 | 48 | 111,841 | $0.0381 | 219 | 12/12 |

| Configuration | Time | Calls | Tools | Reported tokens including cache | Estimated API cost | Facts |
|---|---:|---:|---:|---:|---:|---:|
| A · All MiniCPM | 505.63 s | 44 | 41 | 97,783 | $0 | 24/24 |
| B · MiniCPM parent, Sonnet workers | 167.52 s | 60 | 48 | 171,050 | $0.2258 | 24/24 |
| C · Sonnet parent, MiniCPM workers | 834.74 s | 66 | 68 | 158,442 | $0.0574 | 24/24 |
| D · All Sonnet | 65.79 s | 43 | 24 | 105,154 | $0.2236 | 24/24 |

Sonnet made two planning and three review calls. MiniCPM made 41 initial worker calls and 20 follow-up calls. Neither task needed an error retry. Both used parent review. The documentation batch repeated a filename inside the findings. The implementation batch reached 341 words.

## Why the implementation task took longer

The planner asked for quoted source lines. The worker protocol asked workers to omit snippets and line numbers. The original question required file or function references. The first reports already covered the 12 checks. Sonnet requested exact quotes with line numbers from all six workers. The follow-up stage alone took 361.17 seconds and 57,704 tokens. Several workers repeated the brace-parsing answer on follow-up, even when assigned other functions. The follow-up input includes the full request again.

The final answer satisfied the length and coverage checks. One extra detail needs qualification. The parser catches the JSON parsing error and throws its own error, so the original parse exception does not reach the caller. The NUL check in parseProposal applies specifically to newText.

Configuration C reduced estimated API spend by 74% relative to D, but took 12.7 times as long. D was fastest in this sample. A avoided API charges and finished sooner than C. A useful next experiment is to align the planner and worker citation instructions and request follow-ups only for missing facts or explicitly required evidence.

## Reproduction

The [per-task results](../../benchmark/all_models.json) include the model usage and final answers. Run the offline comparison and regression tests from the repository root.

```sh
python3 -B benchmark/analyze_mixed.py --all
python3 -B -m unittest discover -s benchmark
node --test test/patches.test.js benchmark/hybrid.test.js benchmark/selective.test.js
```

To replace the two C traces, use the local model on port 8081 and the configured LiteLLM account. This sends prompts and worker findings to Sonnet and may incur charges. Grade the answers again after resampling.

```sh
python3 -B benchmark/mixed.py --sonnet-parent
python3 -B benchmark/analyze_mixed.py --all > benchmark/all_models.json
```
