# Proposed files in final patch review

Use `/fan --review-source` to include complete proposed versions of small changed files in the final review. This is opt-in because a reviewer can see unchanged lines and incur additional costs. The option caps the added file map at 4,096 serialized UTF-8 bytes, skips files that do not fit and can omit source for context headroom. This experiment tests when the unchanged code matters to a reviewer. It uses Claude Sonnet 5 through Pi 1.10.0. Nano was rate-limited before planning, so this report cannot establish the performance of Nano workers paired with a Sonnet reviewer.

## Release validation

We froze the proposed-file prompt before a [final set of 16 questions](../../benchmark/review_release.py). Each question has a passing patch and a broken one. The two rounds used the same examples in different orders. **Both rounds met the decision criteria.** This supports a per-request option for small files. The results measure final-review decisions on synthetic tasks. They cannot predict accuracy on arbitrary projects.

| Round | Input | Broken patches flagged | Working patches rejected | Seconds | Tokens | Model calls | Estimated USD |
|---|---|---:|---:|---:|---:|---:|---:|
| 1 | Diff | 11/16 | 8/16 | 99.42 | 33,466 | 33 | 0.13793 |
| 1 | Diff and proposed files | 16/16 | 0/16 | 86.07 | 34,321 | 32 | 0.12967 |
| 2 | Diff | 11/16 | 7/16 | 94.98 | 32,218 | 32 | 0.13162 |
| 2 | Diff and proposed files | 16/16 | 0/16 | 86.66 | 34,397 | 32 | 0.13043 |

Raw trials cover [data transformations, first round](../../benchmark/review_release_data_0.jsonl), [second round](../../benchmark/review_release_data_1.jsonl), [state and limits, first round](../../benchmark/review_release_state_0.jsonl) and [second round](../../benchmark/review_release_state_1.jsonl). The source condition used 4.6% more reported tokens across both rounds. Lower estimated charges in these runs reflect the input and output mix.

## How we tested

The [runner](../../benchmark/review_context.py) generates one passing and one failing implementation per question. It runs the resulting JavaScript or Python program locally with a hidden check before sending a review. Most pairs have byte-identical diffs. The outcome depends on a helper, caller or other path outside the diff. A few controls have the problem visible in the diff itself. The reviewer sees the question, one assignment and a diff. Only the source condition adds the small file. The reviewer receives neither the outcome nor the check.

We ran each pair twice with reversed case and condition order, using isolated Pi sessions. Repeated inputs are correlated. A revision request on a failing patch counts as a detection, even if the explanation is imperfect. A revision request on a passing patch counts as a false alarm. A valid implementation here means that it passes the prepared checks. Scores measure the decision to approve or request changes. They do not establish that a worker could successfully repair the issue.

The target for each comparison was at least two additional failing patches sent back, no increase in false alarms and at most 25% more estimated cost. Prices per million tokens were $2 input, $0.20 cache reads, $2.50 cache writes and $10 output. Time sums individual final review calls including any formatting retry. It excludes startup, planning, patch generation and subsequent corrections. Some suites ran concurrently. These short examples may understate cost for larger files.

## Exploratory results

Each row combines two rounds. The first two suites were evaluated together. The third was added separately to test alternate paths after seeing the early results.

| Suite | Defects detected with diff | With source | False alarms with diff | With source | Review cost with diff | With source |
|---|---:|---:|---:|---:|---:|---:|
| [Helpers and controls](../../benchmark/review_context.py) | 16/16 | 16/16 | 12/16 | 0/16 | $0.146 | $0.124 |
| [Unchanged callers](../../benchmark/review_callers.py) | 12/16 | 16/16 | 8/16 | 0/16 | $0.163 | $0.139 |
| [Alternate paths](../../benchmark/review_paths.py) | 0/16 | 14/16 | 0/16 | 0/16 | $0.097 | $0.131 |

The first two suites together met the target in both rounds. Helpers alone showed no detection gain. Alternate paths exceeded the cost threshold in both rounds. The reviewer missed a setting that lost a false value before it reached the changed function.

We then tested two opt-in prompts on these same 48 patches, comparing with the saved first-round diff baseline. The first prompt detected 23 of 24 defects with one false alarm. The revised prompt asks the reviewer to trace behavior through callers, filters, alternate paths and loops. It detected 23 of 24 defects with zero false alarms. These are development results.

The revised prompt with pre-edit source then faced [eight new pairs](../../benchmark/review_holdout.py). It found seven of eight bugs in both rounds, compared with six and five using the diff. Only the second round met the detection target. This prompted the switch to complete proposed files. On the 48 development patches, that version caught 24 of 24 defects with no false alarms. The final validation above used fresh pairs.

## Real patch checks

In two fresh all-Sonnet patch runs using the initial pre-edit prompt, the p-retry patch passed the early-exit checks. The p-limit patch hung when the concurrency limit changed while paused. The reviewer had received the complete original source. The setter repeatedly attempted to start work while the dispatcher declined to dequeue anything.

We replayed six saved JavaScript patches twice with the revised prompt, withholding outcomes and reconstructing worker assignments. The reviewer accepted the four passing patches both times. It rejected one version of the p-limit hang twice and approved the other twice. Source access alone is insufficient to establish correctness. Keep executable tests and manual review before applying changes.


Switching to proposed files produced the same limitation on [the saved patches](../../benchmark/review_js_patches.jsonl). The [replay results](../../benchmark/review_regressions_proposed.jsonl) show that one version of the hang still escaped detection in both runs. In [two fresh runs with the final flag](../../benchmark/review_live_proposed.jsonl), both approved patches passed the hidden [queue](../../benchmark/external_checks/limit.mjs) and [retry](../../benchmark/external_checks/retry.mjs) tests on Node 22.19.0 and 26.7.0. Generation varied between runs, so these two successes cannot be attributed to the reviewer alone.

## Reproduction

From the repository root, run `python3 -B benchmark/analyze_review_context.py` with Node available to execute the synthetic controls and verify saved outcomes, counts, prices and release criteria offline. The synthetic benchmark invokes the real reviewer directly. It bypasses planning, source selection and worker generation. Package integration tests cover selection and routing.

Live runs use the [Pi and LiteLLM setup](../../benchmark/README.md#run-new-trials) and consume provider credits. The runners resume existing JSONL records. Use a fresh copy without the corresponding output files to collect new results. For the release comparison, run the following for both round numbers.

```bash
for round in 0 1; do
  python3 -B benchmark/review_release.py data "$round"
  python3 -B benchmark/review_release.py state "$round"
done
```

The development runners are `review_context.py`, `review_callers.py`, `review_paths.py` and `review_holdout.py` in the benchmark directory. Each accepts a round number. Use `review_candidate.py` with a development suite name and `candidate`, `trace` or `proposed` for the three prompt variants. The final live smoke runner is [review_live.py](../../benchmark/review_live.py). It checks the source hashes for [p-limit](https://github.com/sindresorhus/p-limit/blob/v6.2.0/index.js) and [p-retry](https://github.com/sindresorhus/p-retry/blob/v6.2.1/index.js). Inspect generated patches before running them in disposable copies.
