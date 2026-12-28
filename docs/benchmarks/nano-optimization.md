# Nano worker optimization experiments

These local experiments follow the [first four-model comparison](nano-matrix.md). They keep live planning, six worker assignments, live synthesis, sharing off and the same prices. A uses GPT-5.4 Nano throughout. C uses Claude Sonnet 5 for planning, recovery decisions and synthesis with Nano workers. The runs exercise research against a small copy of pi-fan. They do not measure patch generation.

## Two-task comparison

Totals cover the documentation and implementation questions from the [existing grading key](transfer.md#grading-key). Every row uses three parallel slots. The v0.4.0 rows are the earlier first pass. The other rows are new runs. Costs use the supplied Nano prices and the configured Sonnet prices. Model calls include all phases. Tool calls exclude automatic reads, reported separately.

| Pair | Variant | Facts /24 | Seconds | Tokens | Model calls | Tool calls | Automatic reads | USD |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| A | v0.4.0 | 24 | 167.53 | 749,586 | 90 | 338 | 0 | 0.14904 |
| A | Scoped | 24 | 66.83 | 113,133 | 44 | 42 | 0 | 0.04065 |
| A | Preloaded | 24 | 41.28 | 69,047 | 25 | 8 | 13 | 0.02344 |
| A | Brief review | 23 | 28.72 | 42,068 | 16 | 0 | 12 | 0.01450 |
| C | v0.4.0 | 24 | 103.58 | 320,276 | 55 | 136 | 0 | 0.12386 |
| C | Scoped | 24 | 81.10 | 127,686 | 52 | 52 | 0 | 0.10185 |
| C | Preloaded | 24 | 84.86 | 119,789 | 40 | 26 | 12 | 0.10889 |
| C | Brief review | 24 | 44.63 | 57,548 | 20 | 3 | 13 | 0.05952 |

- [Scoped](../../benchmark/nano_opt.py) asks for self-contained assignments with source paths. Each worker initially sees its own assignment. After two tool turns in an attempt the next model request has no tools. Each turn can include multiple tool calls. Retries and follow-ups get a new allowance.
- Preloading adds complete small files named by the planner, read through Pi's enabled read tool. With evidence available, the initial worker response has no tools. Other attempts keep the scoped behavior. This prototype only recognizes four specific fixture files and may read the same file for several workers. It cannot be applied to arbitrary untrusted paths. It also changes the reporting prompt, so the table cannot isolate file loading alone.
- [Brief review](../../benchmark/nano_review.py) adds instructions to recall a worker only for a requested missing fact or a material contradiction. A's implementation answer described the rationale check correctly in words but inverted its example condition. It also confused deep equality with identity. We withheld the rationale point. The score excludes incidental claims outside the rubric.

The all-Nano v0.4.0 documentation run was unusually costly. Replacing it with the diagnostic repeat gives 125.50 seconds, 345,913 tokens and $0.08446 for the same two tasks. Even against that baseline, scoped preloading covered all requested facts with 67% less time and 80% fewer tokens. A single observation per cell is insufficient to predict typical savings.

## Three-task comparison

We added the [patch review questions](hybrid.md#grading-key) to test a different task. All three sets are from the same repository. The six-slot comparison uses the same brief review. The [plain-language variant](../../benchmark/nano_plain.py) changes worker and parent prompts to emphasize exceptions and discourage code snippets.

| Pair | Review | Slots | Facts /36 | Seconds | Tokens | Calls | USD | Answers under 250 words |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| A | Brief | 3 | 34 | 45.89 | 71,970 | 24 | 0.02437 | 3/3 |
| A | Brief | 6 | 36 | 82.85 | 149,917 | 48 | 0.05633 | 3/3 |
| A | Plain | 3 | 36 | 89.74 | 113,421 | 35 | 0.04207 | 2/3 |
| C | Brief | 3 | 36 | 64.06 | 82,271 | 29 | 0.08891 | 3/3 |
| C | Brief | 6 | 36 | 50.52 | 67,919 | 24 | 0.07860 | 2/3 |
| C | Plain | 3 | 36 | 63.58 | 76,297 | 26 | 0.08897 | 3/3 |

On the patch review with three slots A missed that a second creation proposal conflicts with the first. C identified the second-match test but conflated the error messages for missing and ambiguous text. Some answers omitted the identical-edit exception when describing overlap detection. The rubric awards points for detecting the second occurrence and intersecting ranges. Full coverage does not guarantee every incidental claim is correct.

Increasing concurrency changed follow-up counts as well as queue times. No fixed plans or deterministic generation were used. The six-slot Sonnet-led run was faster, while the all-Nano run spent extra calls on follow-ups. Do not infer a general concurrency effect from these single runs.

## Repeated validation

We fixed [six new questions and their scoring key](../../benchmark/nano_validation.py) before running the plain-language variant twice per parent in A, C, C, A order. Each run used three slots and the same repository. Totals include both repetitions.

| Parent | Facts by run | Seconds | Tokens | Model calls | Tool calls | Automatic reads | USD |
|---|---|---:|---:|---:|---:|---:|---:|
| Nano | 11/12, 11/12 | 50.37 | 76,612 | 21 | 14 | 18 | 0.02464 |
| Sonnet | 12/12, 12/12 | 46.18 | 85,625 | 22 | 7 | 16 | 0.06721 |

All four [answers](../../benchmark/nano_opt_validation.jsonl) fit the word limit. Both Nano answers named Git and the `--check` flag but omitted the `apply` subcommand. Both earned the separate point for explaining when the patch is applied. Both Sonnet answers identified `apply` in the argument list and included `--check`. Sonnet cost 2.7 times as much and saved about two seconds per run. The same omission twice accounts for the whole score difference.

## Recommendation

For research where the planner can name small, trusted files, try scoped preloading with Nano and keep the ordinary review. The shorter review saved time at the expense of two requested details across three tasks. When exact commands and exceptions matter, Sonnet review is worth testing on a wider set of repositories. The plain-language prompt alone did not reliably prevent code snippets. Keep three slots for now given the variability in follow-ups.

Across the 30 new runs all 180 workers finished. Estimated model spend was $0.746. The timer includes planning through final synthesis and excludes startup. No production defaults changed.

## Reproduction

Run `python3 -B benchmark/analyze_nano_opt.py` from the repository root to check worker completion, totals and estimated costs offline. Fact scores were graded manually. The analyzer groups the recorded answers by protocol, parent and concurrency.

Live runs require the local Pi setup in the [model comparison](nano-matrix.md). Scripts resume existing JSONL files. Use a fresh working copy without the six output files to collect new measurements.

```bash
python3 -B benchmark/nano_opt.py
python3 -B benchmark/nano_review.py
PYTHONPATH=benchmark python3 -B - <<'PY'
from nano_review import execute
execute("holdout", [("brief", "patch_review", key) for key in "AC"])
execute("parallel", [("brief", case, key) for case, keys in
    (("patch_review", "CA"), ("usage", "AC"), ("proposals", "CA")) for key in keys], parallel=6)
PY
python3 -B benchmark/nano_plain.py
python3 -B benchmark/nano_validation.py
```
