# Nano and Sonnet on executable patches

## Setup

The [trial runner](../../benchmark/nano_patch.py) used pi-fan v0.4.0 with live planning and final patch review. Each run had two slots and two workers, one for implementation and one for a short GUIDE.md update. Worker sharing was off. The parent model also reviewed the patch. Each configuration ran once per task with the order rotated across tasks. The only patch-specific instrumentation captured the approved diff. The earlier research experiments' preloading, review prompts and selection rule were disabled.

We used the same four [pinned upstream source files](nano-external.md) with a minimal documentation stub. Each task had a fresh temporary directory. The tests were written before the model runs and kept outside the worker directories. We inspected diffs before applying them to new copies. The original files failed the checks as expected and [reference implementations](../../benchmark/nano_patch_controls.py) passed. The test suites exercise the requested behavior and selected regressions. They do not replace upstream suites or measure multi-file navigation.

| Project | Hidden checks |
|---|---|
| [p-limit](../../benchmark/external_checks/limit.mjs) | Pause, concurrency changes, active completion, FIFO resume, slot filling, queue clearing, rejection |
| [p-retry](../../benchmark/external_checks/retry.mjs) | Pre-aborted signal, same error and retry counts, no callback after refusal, listener cleanup, normal retry |
| [MarkupSafe](../../benchmark/external_checks/markup_test.py) | Skip only None, keep falsey values, preserve subclass, escape once, handle HTML and single-pass input |
| [shlex](../../benchmark/external_checks/shlex_test.go) | Preserve comments and empty values, quoting, malformed input, partial results, original Split behavior |

A task passes when the extension produces an approved preview, the patch applies, the hidden checks pass and the guide changes. We inspected documentation separately. A missing preview counts as a failure. Totals include planning, worker retries and review through the final response, excluding Pi startup, fixture setup and test execution. Estimated costs use the [model comparison rates](nano-matrix.md), including reported cached tokens.

## Results

On the three tasks completed without provider throttling, Sonnet coordinating Nano workers produced the most passing patches and the lowest total estimated cost. All-Sonnet reached a verdict fastest. The sample is too small to choose a new default.

| Parent and reviewer | Workers | Approved | Passed | Seconds | Calls | Tokens | Estimated USD |
|---|---|---:|---:|---:|---:|---:|---:|
| Nano | Nano | 1/3 | 1/3 | 234.40 | 49 | 179,865 | 0.09257 |
| Sonnet | Nano | 3/3 | 3/3 | 113.84 | 29 | 85,104 | 0.08616 |
| Sonnet | Sonnet | 3/3 | 2/3 | 74.27 | 26 | 78,183 | 0.18167 |

| Task | All Nano | Sonnet with Nano workers | All Sonnet |
|---|---|---|---|
| p-limit | No approved patch after output limit | Pass | Approved, timed out |
| p-retry | No approved patch after follow-ups | Pass | Pass |
| MarkupSafe | Pass | Pass | Pass |
| shlex | HTTP 429 | HTTP 429 | Pass |

The all-Sonnet p-limit patch guarded dispatch while paused but left the concurrency setter looping while the queue was nonempty and capacity available. Dispatch made no progress, so the seven-second timeout fired. The mixed patch checked the paused state in the setter as well. The runtime checks do not cover type annotations. Both Sonnet-led Python patches narrow the iterable annotation despite accepting zero and False at runtime.

For shlex, the provider rate-limited Nano during both original runs involving it and again on both separate repeats. All-Sonnet passed in 17.69 seconds. This task is excluded for every configuration above. Including the original Go attempts, the observed delivery counts were 1/4, 3/4 and 3/4 respectively. Failed requests may have incomplete usage data.

## Reproduction

[Live observations](../../benchmark/nano_patch.jsonl) include the proposed changes that reached approval. [Check results](../../benchmark/nano_patch_checks.jsonl) record outcomes separately. Run `python3 -B benchmark/analyze_nano_patch.py` from the project root for offline accounting. The optional `--retry` substitutes the separate [HTTP 429 repeats](../../benchmark/nano_patch_retry.jsonl) and their [checks](../../benchmark/nano_patch_retry_checks.jsonl) for the two affected trials.

For new measurements use a fresh copy without the output JSONL files and the earlier Pi and LiteLLM setup. The checks used Node 26.7.0, Python 3.14.7, Go 1.27.5 and Git. Set FAN_PATCH_DEPS to a temporary directory containing node_modules with yocto-queue 1.2.1, retry 0.13.1, is-network-error 1.1.0 and [MarkupSafe's _native.py](https://github.com/pallets/markupsafe/blob/3.0.2/src/markupsafe/_native.py) at the directory root. Go can be on PATH or under go/bin in that directory.

1. Run `python3 -B benchmark/nano_patch_controls.py` to verify the harness.
2. Run `python3 -B benchmark/nano_patch.py` to generate previews. Inspect each diff before executing generated code. The checks use temporary copies and do not provide full isolation from the host.
3. Run `python3 -B benchmark/check_nano_patch.py` to apply and check the previews.
4. For recorded HTTP 429s, run `python3 -B benchmark/nano_patch_retry.py` after cooldown. Inspect new diffs, then use `python3 -B benchmark/check_nano_patch.py --retry`.

## Follow-up with Sonnet only at final review

The [new configuration](../../benchmark/nano_patch_review_only.py) uses Nano for planning and both workers and selects Sonnet with the isolated profile's `patchReviewModel` setting. [All three starts](../../benchmark/nano_patch_review_only.jsonl) received HTTP 429 at planning on p-limit. The initial setup used the display label for the setting. We corrected it before the two retries. No workers ran, so there is no end-to-end score, latency or cost comparison for this configuration. The runner stops on throttling and resumes the affected task on the next invocation.

### Review diagnostic

We replayed the eight previously approved diffs using the extension's actual Sonnet review function. We reconstructed the two assignments and withheld the generating model names, original rationales and test outcomes. This selected sample includes only one approved patch from the all-Nano team. The replay cannot measure what a new plan or follow-up would produce.

- [Diff-only replay](../../benchmark/nano_patch_replay.jsonl) approved all eight in 32.76 seconds using 17,506 tokens at an estimated $0.0582. Seven passed the earlier executable checks. Sonnet missed the p-limit hang. The unchanged setter loop was outside the diff context.
- [Adding the original file](../../benchmark/nano_patch_replay_source.jsonl) for both p-limit patches took 10.88 seconds and an estimated $0.02315 in total. Sonnet accepted the working patch and requested a pause guard on the broken one. It predicted that new jobs would start. In fact the guarded dispatcher could no longer change the queue, so the unguarded setter loop could run forever.
- We manually applied the single suggested condition in a temporary copy. The [paired test](../../benchmark/nano_patch_guard.py) reproduced the timeout before the change and passed afterward. This was one post hoc example. It warrants further testing of reviewer context.

To resume the live trial, run `python3 -B benchmark/nano_patch_review_only.py`. Inspect any approved diffs before running `python3 -B benchmark/check_nano_patch.py --review-only` and `python3 -B benchmark/analyze_nano_patch.py --review-only`. The separate diagnostic uses `benchmark/nano_patch_replay.py` with and without `--source`.
