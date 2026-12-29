# When does a second worker help?

We tested two models in Pi's batch mode on public Python and JavaScript distributions. The target was to finish within two percentage points of Sonnet's exact accuracy or better at half its estimated cost or less. Time through the last required batch is reported separately.

## Inputs and scoring

- Python functions come from the top-level CPython 3.14.7 standard library. Workers count explicit returns, raises and directly constructed exception classes. A Python syntax tree supplies the key.
- Documentation tasks count interactive examples, those with expected output and those with continuation prompts. Python's doctest parser supplies the key.
- Public npm manifests installed with Pi 1.10.0 supply Node requirements, top-level types paths and production dependency counts. A JSON parser supplies the key.
- A separate check uses claims about twelve npm README excerpts and traces three calls each to twelve standard library functions. We wrote the claims and keys by hand. Trace keys come from a fixed list of local calls. No model-generated code is executed.

Each file has three fields. All must match exactly, including types and array order. A missing response scores zero. We sorted unique inputs within each family by SHA-256 and assigned groups of twelve. Splits hold out individual inputs. They can share modules, packages and question templates. These tasks have reproducible answers and favor deterministic tools when a suitable parser is available.

We used GPT-5.4 Nano and Claude Sonnet 5 through the configured Pi providers. Each Pi command used three slots, read-only attached files, a schema, no tool calls and no worker board unless stated otherwise. The harness supplies plain labels, assignment text, schema and file contents. References and answer keys stay outside the worker prompt. The [saved runs](../../benchmark/adaptive/results/) record source identifiers and hashes, so offline scoring needs no source installation.

## Format reminder

Sonnet frequently returned prose on the code and doctest assignments, despite a system instruction to return JSON. We appended “Return only one JSON object matching the requested schema.” after the attachment in the worker message. The published v0.8.0 prompt served as control. The first 36 files motivated the change. We confirmed it with four new groups of twelve, rotating execution order. Every file used one call per condition.

| Split | Model | Invalid before → after | Exact before → after | Seconds before → after | Tokens before → after |
| --- | --- | ---: | ---: | ---: | ---: |
| Pilot, 36 | Nano | 0 → 0 | 33 → 33 | 31.57 → 27.01 | 33,657 → 34,529 |
| Pilot, 36 | Sonnet | 25 → 0 | 11 → 27 | 14.47 → 13.51 | 32,074 → 32,094 |
| Confirmation, 48 | Nano | 0 → 0 | 44 → 45 | 30.40 → 31.92 | 43,581 → 44,442 |
| Confirmation, 48 | Sonnet | 34 → 0 | 13 → 40 | 21.57 → 19.02 | 43,119 → 43,766 |

This finding concerns the tested providers and prompts. A correct format still allows factual errors. We retained the reminder only for `--files-only` with `--schema`. The remaining experiments use it throughout.

## Six policies on 72 new inputs

The [selection rules](../../benchmark/adaptive/policies.py) see only the file content, question, response, schema and applicable cost estimates. Complexity ranks text size, line count, indentation and repeated prompts. The consistency checks compare simple patterns with reported counts and source literals. They are specific to the three extraction tasks and can be wrong. Review sends flagged assignments for independent re-extraction without showing the original answer. It replaces that answer even if the second response has problems. A false escalation means the first answer was already correct.

| Policy | Exact | Fields / 216 | Calls | Tokens | Seconds | Est. USD | False escalations / reviews |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A · Nano | 63 | 207 | 72 | 63,807 | 37.42 | 0.02554 | — |
| B · Sonnet | 60 | 201 | 72 | 65,405 | 25.01 | 0.15249 | — |
| C · Nano then Sonnet review | 66 | 210 | 85 | 73,878 | 44.72 | 0.04935 | 5/13 |
| D · Three most complex per twelve to Sonnet | 66 | 210 | 72 | 69,010 | 36.39 | 0.08905 | — |
| E · D plus review of flagged Nano files | 66 | 210 | 77 | 71,908 | 39.87 | 0.09584 | 4/5 |
| F · Nano then budgeted Sonnet review | 65 | 209 | 80 | 69,520 | 42.35 | 0.03853 | 3/8 |

C and F reuse A's initial responses. E reuses D's. Each policy includes the first pass in its totals. Time sums Pi command durations through the final result and excludes startup and offline processing. Costs use the configured provider rates. F deducts the actual first pass from a $0.009 target per twelve files. It ranks flagged files by discrepancies per estimated dollar. It assumes 80 output tokens and a rough character conversion. All six batches stayed within target. The first pass alone can exceed the target and variable output lengths prevent a hard spending guarantee.

D cost 58% of B and missed the cost target. On fixed A and B responses, D's routing decisions gained one file over A. Choosing three at random in each group of twelve lost 0.75 files on average, with 24.6% of choices matching or beating the rule. Run variation accounts for some of the apparent benefit.

C corrected four files and broke one. E corrected one and broke one. In both cases the regression came from accepting a second answer that still failed consistency checks. Replaying the decisions with a rule to accept only a strict reduction in failed checks raised C and E to 67/72 each. This observation motivated the next test.

## Review on 72 further inputs

We reran both models on new files. The expensive model had lower exact accuracy, especially on doctest counts. G and H gave the second reader [specific guidance](../../benchmark/adaptive_review.py) such as ignoring traceback ellipses or distinguishing nested declarations from top-level manifest fields. All review conditions start with the identical A results.

| Policy | Exact | Calls | Tokens | Seconds | Est. USD | Corrected / reviewed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A · Nano | 67 | 72 | 63,865 | 47.99 | 0.02947 | — |
| B · Sonnet | 54 | 72 | 60,776 | 24.99 | 0.14322 | — |
| C · Sonnet review | 71 | 79 | 70,233 | 58.56 | 0.05143 | 4/7 |
| F · Budgeted Sonnet review | 68 | 76 | 66,934 | 51.85 | 0.03665 | 1/4 |
| G · Guided Nano review | 71 | 79 | 71,241 | 59.74 | 0.03386 | 4/7 |
| H · Guided Sonnet review | 71 | 79 | 70,075 | 56.08 | 0.04715 | 4/7 |

Two of the seven flagged files were already correct. No review broke a correct answer, so the strict improvement rule did not change these scores. All six F batches stayed within the estimated target. G cost 15% more and took 24% longer than A. It got four more files right. Its advantage over B was already largely present in A. The small number of review cases limits what we can infer about reviewer choice.

## Other kinds of questions

With no task-specific consistency checks, we tested the two single-model baselines and the upfront complexity rule. Both individual models answered all 24 README and function-tracing tasks exactly. The mixed policy scored 23/24 because one path contained an extra slash. Nano used 26,603 tokens, 22.15 seconds and $0.01545. Sonnet used 22,385 tokens, 18.82 seconds and $0.07092. Mixed used 26,658 tokens, 24.64 seconds and $0.04128. The small set was too easy to distinguish the two individual models on accuracy.

## Sequential and parallel delivery

We reused the twelve code files from group 5, changing only the slot count for each model. Every run returned twelve labeled results through the final JSON array in twelve calls.

| Model | Slots | Exact / 12 | Seconds | Tokens |
| --- | ---: | ---: | ---: | ---: |
| Nano | 1 | 11 | 20.07 | 10,424 |
| Nano | 3 | 11 | 7.90 | 10,717 |
| Sonnet | 1 | 7 | 10.90 | 9,135 |
| Sonnet | 3 | 10 | 4.78 | 9,238 |

These are individual timing pairs. The difference in Sonnet accuracy can reflect run variation. The parallel commands were measured earlier, as part of the review study.

## Can workers request review?

We asked Nano to add one boolean, `needs_review`, if a field was uncertain, hard to check or open to another interpretation. We reused the 72 review inputs and the 24 semantic cases. Only the original three fields counted toward exact accuracy. No follow-up was performed in this experiment.

Nano flagged eight files. Three contained mistakes, five were already correct and two more mistakes went unflagged. With the extra field Nano scored 91/96 in 78.24 seconds using 98,957 tokens at $0.04975. The ordinary Nano runs scored 91/96 in 70.14 seconds using 90,468 tokens at $0.04491. The extra field increased token use by 9.4%. Five errors are too few to calibrate self-reported uncertainty across tasks.

## Give the guidance upfront?

On 36 fresh inputs we compared ordinary prompts with the review guidance added before the first call. Each condition used 36 calls.

| Policy | Exact / 36 | Tokens | Seconds | Est. USD |
| --- | ---: | ---: | ---: | ---: |
| A · Nano | 35 | 34,127 | 18.27 | 0.01305 |
| J · Nano with guidance | 35 | 36,949 | 22.96 | 0.01550 |
| B · Sonnet | 28 | 36,709 | 11.40 | 0.08282 |
| K · Sonnet with guidance | 29 | 38,993 | 14.93 | 0.09270 |

G flagged no files and consequently shared A's result. The one missed error was a types path appearing elsewhere in the manifest. A literal source match could not tell whether the path came from the requested key. This split cannot establish how another review call would have performed.

## Decision

Retain the JSON reminder. Keep the routing, consistency checks and self-assessment in the benchmark. The code and documentation questions do not show a general advantage to assigning harder files to a more expensive model. Their results depend on the workload and model pair.

Across the 108 files where we evaluated guided Nano review, Nano alone scored 102/108 at $0.04252 in 66.26 seconds. Guided Nano review scored 106/108 at $0.04691 in 78.01 seconds. Sonnet alone scored 82/108 at $0.22603 in 36.39 seconds. Both Nano strategies met the accuracy and cost target on these tasks. Review added four correct files, seven calls and 11.75 seconds over Nano alone. Only seven decisions depended on the reviewer. Use a deterministic parser for tasks with a reliable parser. Broader deployment would require evidence that the selection rules work on other workloads.

The full archive includes 288 unique inputs, 1,083 calls and 1,012,770 reported tokens at an estimated $1.3913. These totals count shared primary responses once. No new routing policy or automatic review call is enabled in the extension.

## Reproduce

Run these checks at the repository root. The first two use the saved results and require no credentials. The optional third command regenerates the local answer keys, checks source hashes, recomputes the selection rules and verifies cost-based decisions. It requires matching local inputs.

```sh
python3 -B benchmark/analyze_adaptive.py
python3 -B -m unittest discover -s benchmark -p test_adaptive.py
python3 -B benchmark/analyze_adaptive.py --check-inputs
```

For new live measurements, use the [Pi RPC setup](../../benchmark/team_board.py), the two [configured models](../../benchmark/portable_workers.py), and CPython 3.14.7. The [input generator](../../benchmark/adaptive/inputs.py) reads the installed standard library and the published packages in `~/.local/lib/node_modules/@earendil-works/pi-coding-agent/node_modules`. Changes to the distribution or dependency tree can change the sample. Inspect the source selection before running. The following commands send the selected file contents to the configured providers and incur costs. The commands create a separate directory to preserve the archived results.

```sh
out=$(mktemp -d)
python3 -B benchmark/adaptive_study.py code-0 docs-0 packages-0 --original > "$out/pilot.jsonl"
python3 -B benchmark/adaptive_study.py packages-0 docs-0 code-0 --methods BA > "$out/reminder.jsonl"
python3 -B benchmark/adaptive_study.py code-1 docs-1 packages-1 docs-2 packages-2 code-2 --methods ABCDEF > "$out/six.jsonl"
python3 -B benchmark/adaptive_prompt.py docs-3 packages-3 code-3 code-4 > "$out/prompts.jsonl"
python3 -B benchmark/adaptive_review.py code-5 docs-5 packages-5 packages-6 code-6 docs-6 > "$out/review.jsonl"
python3 -B benchmark/adaptive_study.py claims-0 calls-0 --methods ABD > "$out/meaning.jsonl"
python3 -B benchmark/adaptive_study.py code-5 --methods BA --slots 1 > "$out/serial.jsonl"
python3 -B benchmark/adaptive_confidence.py calls-0 claims-0 packages-5 docs-6 code-5 packages-6 docs-5 code-6 > "$out/confidence.jsonl"
python3 -B benchmark/adaptive_review.py --upfront code-7 packages-7 docs-7 > "$out/upfront.jsonl"
python3 -B benchmark/analyze_adaptive.py --check-inputs "$out"/*.jsonl
```
