# Testing selective Sonnet answers outside pi-fan

## Design

We kept the [previous selection rule](../../benchmark/nano_direct.py) fixed and used one public source file from each of four repositories. The [runner](../../benchmark/nano_external.py) checks the SHA-256 of the rule and each file. It gives the models a temporary copy of the file under a short name. The [24 questions and paired grading criteria](../../benchmark/nano_external.py) were written before the runs. Only the questions go to the models. These repositories were new to this benchmark. They might be in model training data.

| Project | File in trial | Topics |
|---|---|---|
| [p-limit v6.2.0](https://github.com/sindresorhus/p-limit/blob/v6.2.0/index.js) | limit.js | Dispatch, validation, queue clearing, rejection |
| [p-retry v6.2.1](https://github.com/sindresorhus/p-retry/blob/v6.2.1/index.js) | retry.js | Abort paths, retry counts, callbacks, cleanup |
| [MarkupSafe 3.0.2](https://github.com/pallets/markupsafe/blob/3.0.2/src/markupsafe/__init__.py) | markup.py | Escaping, formatting, version lookup |
| [google/shlex e7afc7f](https://github.com/google/shlex/blob/e7afc7fbc51079733e9468cdfd1efcd7d196cd1d/shlex.go) | shlex.go | Tokenization, quotes, partial results and errors |

Each project got both the brief and plain prompts from the [optimization experiment](nano-optimization.md). We reversed project order for the second prompt. Nano planned, ran six workers in three slots with sharing off, and synthesized each draft. Each question earned up to two points under manual grading. Repeating the same questions under two prompts gives 96 possible points across 48 answers. These measurements are paired and correlated.

For each draft with at least one trigger, Sonnet received the original questions, selected numbers and source file in one independent call. The [reviewer](../../benchmark/nano_external_review.py) omitted the draft. We replaced selected answers in full. Times add the observed Nano run and Sonnet request durations, excluding Pi startup and fixture preparation. Costs use the [earlier rates](nano-matrix.md). The timing comparison is a replay, with each Nano draft shared between conditions.

## Results

The original 116/120 to 119/120 gain on pi-fan did not repeat. All 48 workers finished. Each draft had the same score before and after replacement.

| Project | Brief /12 | Plain /12 | Questions selected in brief | Questions selected in plain |
|---|---:|---:|---|---|
| p-limit | 12 | 10 | 1, 5 | 1, 5 |
| p-retry | 11 | 11 | 2, 3 | 2, 3 |
| MarkupSafe | 12 | 12 | None | 6 |
| shlex | 12 | 12 | 1 | 1 |

| Policy | Facts /96 | Seconds | Tokens | Calls | Estimated USD | Under 250 words |
|---|---:|---:|---:|---:|---:|---:|
| Nano | 92 | 219.40 | 307,255 | 134 | 0.11435 | 6/8 |
| Nano plus selective Sonnet | 92 | 230.81 | 335,290 | 141 | 0.17649 | 8/8 |

All 11 selected answers already covered both facts. The seven Sonnet calls increased estimated cost by 54%, time by 5% and reported tokens by 9%. Shorter replacements brought two answers under the word limit. The trigger matched the word “Unknown” in a correct Go error string and “unresolved” in a Python answer saying no unresolved items remained. Operators in correct JavaScript expressions accounted for the other selections.

### Grading notes

- In p-limit plain, question 3 explained how dispatch is deferred but missed the stated reason of preserving asynchronous context. Question 6 identified that queued resolvers are no longer dequeued but left the fate of the promises unresolved. We withheld one point each. The pending-promise inference assumes standard queue clearing semantics. The dependency implementation was outside the fixture.
- In p-retry question 4, brief said rejecting stops execution before the callback. Plain identified the callback but explicitly left the final rejection value open. We withheld one point per draft. The first rejection sets the promise outcome and the function continues. A minimal Node reproduction with the same branch confirmed both effects.
- The other answers covered their two checks. This scoring excludes incidental claims. In particular, one Sonnet shlex replacement overgeneralized the unknown-token error to any other type, overlooking normal words. Treating that as a failed check would lower the selective score by one.
- A separate [diagnostic](../../benchmark/nano_external_diagnostic.json) sent p-retry question 4 directly to Sonnet after grading the Nano answers. Sonnet also said the callback is skipped. This single post hoc call is excluded from the comparison.

The sample has only four missed points, all in JavaScript. It offers little evidence about harder tasks, unfamiliar languages generally or multi-file repository navigation. Keep the rule experimental. A future comparison could check disputed behavior with small executable examples.

## Reproduction

With the local Pi and LiteLLM setup described in the earlier comparison, run from the repository root. The first two commands resume the [recorded drafts](../../benchmark/nano_external.jsonl) and [independent replies](../../benchmark/nano_external_review.jsonl). Use a fresh copy without these two output files for a new trial. The last command verifies routing, usage and costs offline. Fact scores are manual.

```bash
python3 -B benchmark/nano_external.py
python3 -B benchmark/nano_external_review.py
python3 -B benchmark/analyze_nano_external.py
```
