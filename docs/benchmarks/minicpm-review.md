# MiniCPM5 and Sonnet 5 patch review

**MiniCPM5 15B Q5 works with `/fan --review-source`.** On the [same release validation set](review-context.md#release-validation), it made 50 of 64 correct decisions with proposed files and 38 of 64 with only the diff. Sonnet 5 made 64 and 39 respectively. The MiniCPM gain was six correct decisions in each round. It fell short of Sonnet on source-assisted review.

| Reviewer | Input | Broken flagged /32 | Working rejected /32 | Incomplete | Correct /64 | Calls | Tokens | Mean seconds |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| MiniCPM | Diff | 17 | 11 | 0 | 38 | 65 | 99,270 | 72.94 |
| MiniCPM | Diff and proposed files | 23 | 5 | 1 | 50 | 67 | 140,013 | 104.84 |
| Sonnet | Diff | 22 | 15 | 0 | 39 | 65 | 65,684 | 3.04 |
| Sonnet | Diff and proposed files | 32 | 0 | 0 | 64 | 64 | 68,718 | 2.70 |

Each round covers 16 distinct questions, each with one working and one broken patch. The second round reverses order. Repeats are correlated. The hidden executable checks determine the labels. A revision request on a broken patch or approval of a working patch earns credit. This measures verdicts and does not grade the repair instructions. These results use fresh local calls and the saved Sonnet runs. Both used the extension's real review function in isolated Pi sessions, including the existing retry for an unusable response.

## MiniCPM details

| Round | Input | Broken flagged /16 | Working rejected /16 | Incomplete | Correct /32 |
|---|---|---:|---:|---:|---:|
| 1 | Diff | 9 | 5 | 0 | 20 |
| 1 | Diff and proposed files | 12 | 2 | 1 | 26 |
| 2 | Diff | 8 | 6 | 0 | 18 |
| 2 | Diff and proposed files | 11 | 3 | 0 | 24 |

- The flag caught three extra defects and avoided three false alarms in each round. Local compute has no API price here, so the hosted 25% cost test does not apply. Reported tokens rose 41% and mean time rose 44%. Median time rose from 48.28 to 72.84 seconds. Four concurrent batches shared four local inference slots on port 8081. Timing includes model retries and excludes Pi startup. It measures this deployment under load. Hardware and serving differences affect the model comparison.
- MiniCPM produced a valid verdict in 127 of 128 reviews. With source, 62 ended in a valid tool submission, one used the JSON fallback and one exhausted the 4,096-token output limit twice. That incomplete review on overlapping pairs counted as incorrect. The extension withheld approval. Both profiles used 32,768-token context windows.
- With source, MiniCPM approved eight defective patches. In both rounds it missed the caller that always passed false to the inactive-customer filter and the JavaScript split operation that discarded content after a second equals sign. It also rejected a valid label-trimming helper twice. The small sample and different tasks outside this set limit generalization.

## Live coding tasks

[Two local runs](../../benchmark/review_minicpm_live.jsonl) used MiniCPM for planning, both parallel workers and final review. The [saved all-Sonnet runs](../../benchmark/review_live_proposed.jsonl) used the same requests and passed both checks. Each model had one attempt per task.

| Task | MiniCPM outcome | Seconds | Calls | Tokens |
|---|---|---:|---:|---:|
| p-limit | Implementation worker failed before review | 496.09 | 15 | 50,055 |
| p-retry | Approved patch failed the callback check | 875.37 | 22 | 105,703 |

The p-retry trace confirmed that MiniCPM received both proposed files. The approved patch cleaned up and rejected the promise but continued into the failure callback. The [hidden test](../../benchmark/external_checks/retry.mjs) observed both the attempted operation and the unwanted callback. Changing only the rejection line to return immediately made the test pass on Node 22.19.0 and 26.7.0. This manual control is excluded from model scores.

## Sonnet for final review only

The [mixed runs](../../benchmark/review_mixed_live.jsonl) used the same two requests and proposed-file review. MiniCPM planned and staffed both workers. The isolated Pi profile selected Sonnet 5 as the final reviewer. Totals cover one attempt per task per configuration, including failed attempts.

| Planner and workers | Reviewer selected | Tasks delivered and passing | Seconds | Calls | Tokens |
|---|---|---:|---:|---:|---:|
| MiniCPM | MiniCPM | 0/2 | 1,371.46 | 37 | 155,758 |
| MiniCPM | Sonnet | 0/2 | 1,054.38 | 34 | 147,274 |
| Sonnet | Sonnet | 2/2 | 49.95 | 15 | 48,336 |

Both mixed runs ended before review, with zero Sonnet calls and no patch to execute. The p-limit run took 357.37 seconds and hit the generation limit twice. The p-retry run took 697.01 seconds. Its implementation worker kept proposing edits to GUIDE.md after being told that the documentation worker owned it. Both documentation workers finished. Early failures prevent drawing conclusions about the reviewer's effect on speed or live accuracy.

To isolate review, we replayed the earlier MiniCPM p-retry patch and its manual one-line correction in original, fixed, fixed, original order. We reconstructed worker assignments and supplied the diff and proposed files without test outcomes. [Direct Sonnet review](../../benchmark/review_mixed_replay.jsonl) and [review through the mixed profile](../../benchmark/review_mixed_routed.jsonl) each caught the missing return twice and accepted the correction twice. The latter used the extension's reviewer selection with a fixed plan and skipped worker generation. These are repeated decisions on one defect. They verify routing and detection, leaving worker repair untested.

## Sonnet for worker retries and final review

With **Retry only** enabled, both implementation workers hit MiniCPM's 4,096-token output limit. Sonnet took over both assignments and reviewed each combined patch. MiniCPM planned both tasks and completed both documentation assignments. Both [approved patches](../../benchmark/review_mixed_escalate.jsonl) [passed the hidden checks](../../benchmark/review_mixed_escalate_checks.jsonl). The unmodified sources failed those checks.

| Task | Seconds | Local calls | Hosted calls | Local tokens | Hosted tokens |
|---|---:|---:|---:|---:|---:|
| p-limit | 258.17 | 9 | 3 | 28,274 | 12,865 |
| p-retry | 318.94 | 10 | 3 | 36,257 | 10,814 |
| Total | 577.11 | 19 | 6 | 64,531 | 23,679 |

Each task used two hosted retry calls and one hosted review call. Compared with the saved all-Sonnet runs, escalation used 51% fewer hosted tokens and took 11.6 times as long. Total usage rose to 88,210 tokens across 25 calls. Token counts include cache reads and do not measure billing. These two attempts demonstrate recovery from an output limit. They do not establish reliability on unfamiliar tasks or coverage for other failures, such as repeated edits outside the assigned files.

## Assigning code to Sonnet from the start

MiniCPM planned both tasks and started the documentation work. The code category and final review used Sonnet. The second pair also enabled retry-only escalation for unpinned workers. Each row covers the same two requests, including failed attempts.

| Routing | Passed | Seconds | Calls | Hosted tokens | Total tokens |
|---|---:|---:|---:|---:|---:|
| MiniCPM first, Sonnet on retry and review | 2/2 | 577.11 | 25 | 23,679 | 88,210 |
| [Sonnet for code and review](../../benchmark/review_mixed_pin_code.jsonl) | [1/2](../../benchmark/review_mixed_pin_code_checks.jsonl) | 564.73 | 17 | 16,022 | 61,031 |
| [Same with retry escalation enabled](../../benchmark/review_mixed_combined.jsonl) | [2/2](../../benchmark/review_mixed_combined_checks.jsonl) | 252.61 | 19 | 31,118 | 60,076 |
| All Sonnet | 2/2 | 49.95 | 15 | 48,336 | 48,336 |

The fallback never ran in the second pair. Both pairs therefore used the same actual model assignments, delivering three passing patches in four attempts. On p-limit the local documentation worker exhausted its output limit twice in the first run, blocking review. In the second run it finished in 24.59 seconds. The two p-retry documentation assignments took 174.12 and 182.70 seconds and both passed. Sonnet spent 7.23 to 13.94 seconds per implementation. This sample shows substantial variation in documentation time and cannot establish a speed improvement from enabling escalation.

## Nano for planning and documentation

A [matched follow-up](../../benchmark/review_nano_routing.jsonl) compared GPT-5.4 Nano planning and documentation with fresh all-Sonnet 5 controls. Sonnet implemented and reviewed every patch with proposed source enabled. Each round covered p-limit and p-retry in both configurations. The second round reversed the full trial order. The [hidden checks](../../benchmark/review_nano_routing_checks.jsonl) passed for every patch and failed for both original files. The documentation check only verifies that GUIDE.md changed. For example, both Nano p-limit descriptions omitted explicit mention of pendingCount and clearQueue.

| Planner and docs | Passed | Seconds | Calls | Tokens | Sonnet tokens | Estimated USD |
|---|---:|---:|---:|---:|---:|---:|
| Nano | 4/4 | 70.20 | 30 | 72,185 | 43,688 | 0.12172 |
| Sonnet | 4/4 | 77.17 | 24 | 69,416 | 69,416 | 0.17349 |

Nano reduced estimated cost by 29.8% overall and cost less on each matched task. The [benchmark rates](../../benchmark/analyze_nano_matrix.py) distinguish ordinary input, cache reads, cache writes and output. Estimates use reported usage including 13,831 cached tokens for mixed runs and 24,592 for all-Sonnet. Actual billing may differ.

The mixed configuration took 32.29 seconds versus 41.51 in round one and 37.91 versus 35.66 in round two. Five of its six additional calls came from the Nano documentation worker in the second p-limit attempt. Two repeated tasks provide limited evidence for speed or reliability on other repositories.

## Python and Go follow-up

We repeated the matched comparison on two files new to this suite, [cachetools keys.py](https://github.com/tkem/cachetools/blob/v5.5.0/src/cachetools/keys.py) and [groupcache lru.go](https://github.com/golang/groupcache/blob/2c02b8208cf8c02a3e358cb1d9b60950647543fc/lru/lru.go). Each isolated fixture contained one pinned source file and a guide stub. The tasks were to export a configurable key factory and add a cache resize method. These are small file-level tasks. Full repository integration remains untested.

| Planner and docs | Passed | Seconds | Calls | Tokens | Estimated USD |
|---|---:|---:|---:|---:|---:|
| Nano | 4/4 | 100.52 | 50 | 135,427 | 0.17474 |
| Sonnet | 3/4 | 97.18 | 33 | 110,931 | 0.22515 |

Both configurations used Sonnet for implementation and final review. The [mixed runs](../../benchmark/review_nano_cross.jsonl) cost 22.4% less overall, despite more calls and tokens. Mixed cost more on both first-round tasks and less on both second-round tasks. The longest all-Sonnet Go attempt took 39.43 seconds and included two follow-up calls. Variation across rounds makes estimates sensitive to individual attempts.

The [hidden checks](../../benchmark/review_nano_cross_checks.jsonl) rejected the second all-Sonnet Python patch. The reviewer received both proposed files and approved a function missing from the module's explicit export list. Adding only `make_key` to `__all__` passed the same check. This manual control is excluded from the score. The original files failed the [Python](../../benchmark/external_checks/keys_test.py) and [Go](../../benchmark/external_checks/lru_test.go) checks as expected.

Manual inspection found all five [predefined documentation items](../../benchmark/review_nano_cross.py) in every guide, 20/20 per configuration. This measures coverage only. One Nano guide included trailing whitespace. The second all-Sonnet Python example used an eager computation inside `setdefault`, which would run on cache hits too.

Across JavaScript, Python and Go, Nano planning and documentation passed 8/8 attempts at an estimated $0.29646 in 170.72 seconds. All-Sonnet passed 7/8 at $0.39865 in 174.35 seconds. Four tasks run twice provide preliminary evidence for lower cost. The single failure does not establish an accuracy advantage.

## Complete repository trials

We used fresh source archives of [python-slugify v8.0.4](https://github.com/un33k/python-slugify/tree/v8.0.4) and [pflag v1.0.6](https://github.com/spf13/pflag/tree/v1.0.6). Workers had access to the full trees. Each request specified two implementation files and the README. Sonnet implemented and reviewed all patches. We repeated both configurations on both tasks in reverse order for round two. The [traces and patches](../../benchmark/review_nano_repos.jsonl) include phase counts and model assignments.

| Planner and docs | Code checks | README examples | Seconds | Calls | Tokens | Estimated USD |
|---|---:|---:|---:|---:|---:|---:|
| Nano | 4/4 | 2/4 | 270.37 | 56 | 381,598 | 0.33685 |
| Sonnet | 4/4 | 2/4 | 154.81 | 32 | 159,152 | 0.42182 |

Both [unchanged projects](../../benchmark/review_nano_repos_controls.json) passed their existing suites and failed the new checks. [All eight patched trees](../../benchmark/review_nano_repos_checks.jsonl) passed the upstream suites and independent checks. The [Python tests](../../benchmark/external_checks/slug_repo.py) exercised verbatim fallback output through the library and CLI. The [Go tests](../../benchmark/external_checks/pflag_repo_test.go) exercised both flag types, copying, programmatic updates, parsing and change tracking. Time covers the fan request through the patch response, excluding startup and subsequent tests.

Mixed routing cost 20.1% less and took 74.6% longer. Its first pflag attempt alone used 254,637 tokens and 171.68 seconds, including 125.92 seconds on the documentation worker. The second took 37.17 seconds. Total tokens include 212,440 cache reads for mixed and 46,667 for all-Sonnet. Two tasks give limited evidence about typical latency.

**Review coverage was limited.** All eight runs enabled proposed source. No complete post-edit file fit the 4 KiB budget, so every final review used the diff alone. These trials provide no measurement of the benefit of supplying source.

We [replayed the requested CLI and Go examples](../../benchmark/replay_repo_examples.py) after inspecting the patches. A README passed if all those examples compiled where applicable and matched the stated results. We supplied imports, flag sets and parsing steps for Go fragments. This separate diagnostic does not grade all prose or other examples.

- Both Nano Python example sets passed. The first all-Sonnet Python guide put the option after the end-of-options marker, yielding `fallback-default-slug` instead of `default-slug`. Its second guide passed.
- The first Nano Go example mutated slice variables directly and lost the added values during parsing. Its second called nonexistent methods on slice pointers. The first Sonnet Go example incorrectly predicted the loss of an appended value. Its second produced the shown results but left the interaction between programmatic changes and parsing unexplained.

## How much source helps reviewers catch broken examples?

We [replayed the eight repository patches](../../benchmark/review_repo_context.jsonl) twice with Sonnet 5, reversing trial order for the second round. Four READMEs contained a demonstrated example failure and four passed the example checks. Each mode therefore saw eight broken and eight working examples, counting repeats. The reviewer received the original request, reconstructed assignments, and the same diff without test results or original worker rationales. The experiment used the extension's review function and existing retry behavior in isolated sessions. It measures review only.

| Context | Broken patches sent back /8 | Example defect diagnosed /8 | Working approved /8 | Calls | Tokens | Mean seconds | Estimated USD total |
|---|---:|---:|---:|---:|---:|---:|---:|
| 4 KiB whole files | 2 | 0 | 8 | 17 | 52,339 | 6.71 | 0.17969 |
| 16 KiB whole files | 2 | 2 | 8 | 18 | 139,298 | 8.08 | 0.37096 |
| 4 KiB excerpts | 0 | 0 | 8 | 16 | 73,726 | 3.30 | 0.18408 |

The current 4 KiB limit fit no files. At 16 KiB both implementation files fit on every patch. Excerpts expanded around the post-edit code hunks within a shared 4 KiB serialized budget. All modes included README changes in the diff. The two source modes used the extension's existing source-specific review instructions. Times exclude Pi startup. Provider latency varied and two long reviews affected the 16 KiB mean.

We manually checked whether each revision identified the demonstrated failure and directed the documentation worker to correct it. Both 4 KiB rejections concerned code that passed its checks. The 16 KiB reviewer identified the same direct slice mutation mistake twice. It missed the misplaced CLI option, the incorrect Go result after Append, and calls to nonexistent methods on slice pointers. Excerpts missed all four. This small set was selected after observing the original failures and cannot estimate general review accuracy.

**Keep the current limit for now.** The larger budget more than doubled review cost and helped on just one distinct defect. The follow-up below tests explicit instructions to trace examples.

## Explicit example review at 4 KiB

We ran [64 paired Sonnet 5 reviews](../../benchmark/review_example_prompt.jsonl) using the current prompt and a [benchmark-only addition](../../benchmark/review_example_prompt.py) asking the reviewer to trace changed examples, verify methods and parameters, predict results and identify the failing step. Both used the same diff-only inputs under the existing 4 KiB whole-file limit. We reversed the complete trial order for round two. The eight original patches were joined by [eight new examples](../../benchmark/review_fresh_examples.py) on the same two implementations. Each new pair differs only in the stated output. We executed the examples independently and withheld observed outputs from the reviewer.

| Instructions | Original defects diagnosed /8 | Fresh defects diagnosed /8 | Correct docs-only revisions /16 | Working approved /16 | Calls | Tokens | Seconds | Estimated USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Current | 1 | 5 | 5 | 13 | 35 | 103,018 | 272.74 | 0.40479 |
| Trace examples | 0 | 7 | 5 | 12 | 33 | 96,806 | 255.19 | 0.37728 |

We counted a diagnosis when the verdict identified the demonstrated defect and requested a relevant README correction. The stricter column excludes verdicts that also requested unnecessary implementation edits. The current reviewer returned one incomplete verdict, counted as a failure. Both prompts twice rejected a working example that showed ordinary output when a fallback was available. They preferred an example that triggered fallback. This rubric measures executable behavior.

**Keep the current prompt.** Each prompt gave five correct documentation-only revisions. The new instructions missed all four original defects in both rounds, including the misplaced CLI option and calls to nonexistent methods. They helped with the simpler new output pairs. The groups are small and repeated, and the new examples reuse the same repositories. Measured savings include differences in retries and response lengths.

## Combining explicit example review with 16 KiB of source

We repeated the same 64 reviews at 16 KiB. [Every review](../../benchmark/review_example_prompt_16k.jsonl) received both complete post-edit implementation files (10,203–11,028 serialized bytes) and the README changes in the diff. At 4 KiB neither implementation file fit. The analyzer verified identical requests, assignments and diffs across budgets. The larger budget also activates the existing source-specific review instructions. Both prompts ran in each round, with trial order reversed in the second round.

| Budget and prompt | Diagnosed /16 | Correct docs-only revisions /16 | Working approved /16 | Calls | Tokens | Seconds | Estimated USD |
|---|---:|---:|---:|---:|---:|---:|---:|
| 4 KiB current | 6 | 5 | 13 | 35 | 103,018 | 272.74 | 0.40479 |
| 4 KiB trace examples | 7 | 5 | 12 | 33 | 96,806 | 255.19 | 0.37728 |
| 16 KiB current | 4 | 4 | 16 | 32 | 234,802 | 188.93 | 0.60573 |
| 16 KiB trace examples | 6 | 6 | 16 | 34 | 250,937 | 213.67 | 0.65772 |

The combined setting approved all working examples and made no unnecessary code requests. It diagnosed one of eight original failures and five of eight fresh failures. Both 16 KiB prompts missed the misplaced CLI option and the nonexistent Go methods in both rounds. The revised prompt caught both fresh Go output errors twice. Its two extra diagnoses over the current 16 KiB prompt came in the first round.

Compared with the current 4 KiB configuration, the combined setting cost 62% more and diagnosed the same number of failures. Its main gain was avoiding false alarms. The budgets ran at different times, so elapsed time cannot establish a speed advantage. This small, repeated sample does not support changing the default. Directly testing documented examples remains valuable.

## Executing the documented examples

The [benchmark validator](../../benchmark/validate_repo_examples.py) checked the same 16 patches twice in opposite orders. It extracted 20 new fenced examples per round, applied each patch to a fresh repository tree and compared the documented claims with the results. It called the Python CLI directly with parsed arguments and simulated piped input. For Go, it supplied imports and missing flag-set setup, compiled the snippets and captured output or slice values at the annotated steps.

| Method | Broken cases identified /16 | Working cases passed /16 | Calls to Sonnet | Measured seconds |
|---|---:|---:|---:|---:|
| Current review at 4 KiB | 6 | 13 | 35 | 272.74 |
| Explicit example review at 16 KiB | 6 | 16 | 34 | 213.67 |
| Local example checks | 16 | 16 | 0 | 7.23 |

The [two runs](../../benchmark/validated_repo_examples.jsonl) agreed on every check. Each caught seven output mismatches and one invalid Go API use. All 20 blocks were supported in this corpus. The 3.59 and 3.65 second times include extraction of the cached archives, patching and execution with a warm Go cache. They exclude corpus preparation and dependency installation. Model timings cover final review, which also considers broader code correctness. Local checks use no model tokens and do not review code quality or surrounding prose.

These are **eight distinct failures and eight working cases**, repeated twice. The formats and expected labels were known during development. The checker reads expected values from the examples and the [regression tests](../../benchmark/test_validate_repo_examples.py) compare its results against the earlier independent labels. Supported syntax is specific to these two repositories. The benchmark refuses a changed patch corpus. Temporary directories do not sandbox arbitrary code. Keep execution restricted to inspected fixtures and test generalization separately before considering a product feature.

## Read-only checks on five unfamiliar Python repositories

The [static prototype](../../benchmark/static_examples.py) parses source declarations and example text without importing a project or executing a documented command. For Python, it checks argument binding for directly resolved functions, constructors and instance methods. For CLI examples, it compares long option names and selected literal choices against parser definitions. The benchmark supplies the CLI module and command prefix. A match covers only these properties.

The [paired benchmark](../../benchmark/bench_static_examples.py) uses examples adapted from upstream usage and signatures. Each pair contains a valid form and one deliberate mistake. These controlled mutations measure specific error classes. We also scanned unmodified Python and interactive examples in the READMEs and packaging's version and specifier docs. The interactive scan considers input lines only.

| Project | Seeded API or CLI mistakes flagged | Valid counterparts flagged | Upstream blocks matched | Partly checked | Unsupported |
|---|---:|---:|---:|---:|---:|
| [python-qrcode 8.2](https://github.com/lincolnloop/python-qrcode/tree/v8.2) | 3/4 | 0/4 | 0 | 6 | 4 |
| [python-dotenv 1.1.1](https://github.com/theskumar/python-dotenv/tree/v1.1.1) | 4/4 | 0/4 | 2 | 2 | 2 |
| [humanize 4.12.3](https://github.com/python-humanize/humanize/tree/4.12.3) | 4/4 | 0/4 | 6 | 4 | 1 |
| [packaging 25.0](https://github.com/pypa/packaging/tree/25.0) | 4/4 | 0/4 | 0 | 2 | 0 |
| [Tomli 2.2.1](https://github.com/hukkin/tomli/tree/2.2.1) | 4/4 | 0/4 | 0 | 4 | 1 |

The checker flagged 16/17 invalid Python calls and 3/3 CLI mistakes. It abstained on an unresolved method because it could not exclude inheritance. All eight additional output claims were unsupported, including four deliberately incorrect outputs. Across all 24 seeded mistakes it detected 19. The [two runs](../../benchmark/static_examples_results.jsonl) gave identical results, each taking about 25 ms to index the cached source strings and check the 48 controlled examples. This excludes downloading, extracting and scanning the upstream docs. There were no model calls.

The upstream scan raised no warnings. Only 8/34 blocks matched the supported call syntax throughout. In 18 more blocks the checker resolved some calls in isolation. Other expressions, dynamic dispatch, actual results and the surrounding prose remain unverified. The examples were selected with knowledge of the checker, and unmodified docs have no independent correctness labels. Keep the prototype advisory and benchmark-only pending broader evaluation.

## Read-only JavaScript and TypeScript checks

The [compiler prototype](../../benchmark/static_js.mjs) uses TypeScript 5.9.3 in memory. It reads the compiler's own library declarations and receives the selected package sources and examples as strings. It does not execute project code, load project configuration, run examples or emit files. The [benchmark](../../benchmark/bench_static_js.py) compares published type declarations from the pinned JavaScript source trees with inference from the JavaScript implementations. Both modes use the same TypeScript source for the other two libraries.

| Repository | Example language for paired cases | Defects caught with types | Defects caught with implementation only |
|---|---|---:|---:|
| [yocto-queue 1.2.1](https://github.com/sindresorhus/yocto-queue/tree/v1.2.1) | JavaScript | 4/4 | 2/4 |
| [p-map 7.0.3](https://github.com/sindresorhus/p-map/tree/v7.0.3) | JavaScript | 4/4 | 2/4 |
| [camelcase 8.0.0](https://github.com/sindresorhus/camelcase/tree/v8.0.0) | JavaScript | 4/4 | 0/4 |
| [mitt 3.0.1](https://github.com/developit/mitt/tree/3.0.1) | TypeScript | 4/4 | 4/4 |
| [tiny-invariant 1.3.3](https://github.com/alexreardon/tiny-invariant/tree/v1.3.3) | TypeScript | 4/4 | 4/4 |

Neither mode flagged any of the 20 valid counterparts. The controlled examples targeted type-contract mistakes such as incorrect arguments, invalid option keys and nonexistent methods. Some of these would be accepted at runtime by JavaScript. Four additional output claims, including two deliberately wrong results, remained unverified.

**Coverage on complete examples was lower.** Across 19 unmodified JavaScript and TypeScript README blocks, five matched the available types. One mitt example intentionally demonstrated the exact diagnostic produced. Thirteen were inconclusive, often because of missing external packages or omitted setup. We then seeded a mistake in each of eight selected blocks, including the five matches and three incomplete blocks. With declarations, the checker detected five and abstained on three. With implementation only, it detected three, missed two and abstained on three. This selection measures behavior on known example shapes and does not estimate general recall.

The [saved results](../../benchmark/static_js_results.json) repeated exactly for each configuration in reverse order. Each pass over 71 examples took 96–179 ms, excluding compiler startup, archive retrieval, extraction and example preparation. No model calls were needed. Keep this advisory. A matching type signature gives no assurance of correct runtime output, and missing context should remain visible to the user.

## Does adding compiler diagnostics help Sonnet review examples?

The next two sections preserve the original comparison after correcting tiny-invariant. The [later approval experiment](#requiring-concrete-defects-for-nano-revisions) corrects a second label across all configurations.

We [replayed 31 synthetic README additions](../../benchmark/review_js_diagnostics.jsonl) through the extension's Sonnet 5 patch reviewer. Each pair used the same request, worker assignment and diff. We alternated which mode ran first. Only the second input variant included a static review field with the compiler status, any supported diagnostics and a note that runtime behavior was unchecked. No reference grades were included. Each variant ran once per patch.

The set contains one short example pair per package, eight complete README blocks and their mutated copies, one intentional type error and four output claims. Both modes identified all 15 seeded mistakes. We initially treated every unchanged example as valid. Both reviewers also flagged the wrong error prefix in [tiny-invariant's README](https://github.com/alexreardon/tiny-invariant/blob/v1.3.3/README.md). The [implementation](https://github.com/alexreardon/tiny-invariant/blob/v1.3.3/src/tiny-invariant.ts) uses `Invariant failed`. We counted that patch as defective after inspecting the code. The [analyzer](../../benchmark/analyze_js_diagnostics.py) reports both label sets. The original labels gave 15/15 rejections of seeded defects and 11/16 approvals for both modes.

| Sonnet input | Defective returned | Working approved | Calls | Tokens | Seconds | Estimated USD |
|---|---:|---:|---:|---:|---:|---:|
| Diff | 16/16 | 11/15 | 32 | 41,536 | 146.28 | 0.18506 |
| Diff and static report | 16/16 | 11/15 | 32 | 43,694 | 141.51 | 0.18738 |

**No verdict changed.** The four working examples returned for revision were all short snippets. Most requests asked for more complete usage or output. The assisted review of a valid camelcase snippet incorrectly requested a named import despite the [default export](https://github.com/sindresorhus/camelcase/blob/v8.0.0/index.d.ts). The unassisted review of the mutated tiny-invariant example identified the bad numeric message but also suggested a boolean, which the signature disallows. Detection counts do not certify the proposed edits. We did not generate and retest repairs.

Adding reports increased token use by 5.2% and estimated cost by 1.3%. A retrospective selection using assisted responses only on the ten compiler warnings would spend 42,050 tokens, 1.2% above baseline, with the same verdicts. This is a calculation from existing calls. Times exclude compiler preparation and Pi startup. There is no demonstrated speed or accuracy benefit on this set. Keep compiler evidence experimental and test more difficult cases before changing the default.

## Can Nano replace Sonnet for README review?

The [Nano trials](../../benchmark/review_js_diagnostics_nano.jsonl) used the same 31 README patches with and without compiler reports. Input hashes matched the [saved Sonnet controls](../../benchmark/review_js_diagnostics.jsonl) in all 62 comparisons. The table uses the corrected tiny-invariant label. Times cover the review stage only. Each model ran once per input in separate batches.

| Reviewer | Broken returned /16 | Specific fixes /16 | Working approved /15 | Calls | Tokens | Seconds | Estimated USD |
|---|---:|---:|---:|---:|---:|---:|---:|
| Sonnet | 16 | 16 | 11 | 32 | 41,536 | 146.28 | 0.18506 |
| Nano | 16 | 12 | 1 | 31 | 51,632 | 206.69 | 0.04911 |
| Nano with compiler report | 16 | 13 | 2 | 31 | 52,448 | 206.15 | 0.04866 |

Pi treats a nonempty revision list as a request for changes. Nano with diagnostics returned 29 of 31 patches, including one with positive feedback in its revision list. Compiler reports changed only one Nano approval, on a working camelcase example. The ten compiler warnings changed no approval decisions. Using only those ten reports in a retrospective selection would yield 1/15 working approvals.

For the [manual correction audit](../../benchmark/analyze_js_diagnostics.py), the instruction sent to the worker had to offer at least one concrete valid change for the primary defect. A generic verification request, a diagnosis confined to the summary or a suggestion only to mark a mistake intentional did not earn credit. A credited instruction can contain other mistakes. In particular, Nano retained the wrong error prefix in tiny-invariant, while Sonnet suggested an invalid boolean alternative alongside a valid string fix in one variant. No repairs were applied.

Nano with diagnostics cost 74% less than plain Sonnet for the review calls but took 41% longer in these runs. It requested revisions on nine additional working patches. Any follow-up work would affect the end-to-end totals. Keep Sonnet as the preferred reviewer in this comparison. These results apply to README-only patches and do not measure Nano's planning or editing ability.

## Requiring concrete defects for Nano revisions

The [benchmark-only rule](../../benchmark/review_js_diagnostics.py) replaces the instruction to request a correction when evidence is insufficient. It directs Nano to approve unless it can point to a specific violation and provide a minimal correction. We ran [62 new reviews](../../benchmark/review_js_diagnostics_nano_strict.jsonl) on identical patch inputs, once with and once without compiler reports. We checked the hashes against both saved baselines.

**Label correction.** The original p-map control with `backpressure: 3` satisfies the type declaration. The [implementation](https://github.com/sindresorhus/p-map/blob/v7.0.3/index.js#L177-L199) defaults concurrency to infinity and rejects a smaller backpressure. A finite setting such as `{concurrency: 2, backpressure: 3}` satisfies both constraints. All configurations returned the control for changes and none identified this runtime issue. The corrected set contains 17 broken and 14 working patches. Under the preceding 16/15 labels, stricter Nano returned 15/16 broken and approved 7/15 working without diagnostics, versus 16/16 and 4/15 with diagnostics.

| Reviewer | Broken returned /17 | Specific fixes /17 | Working approved /14 | Calls | Tokens | Seconds | Estimated USD |
|---|---:|---:|---:|---:|---:|---:|---:|
| Sonnet | 17 | 16 | 11 | 32 | 41,536 | 146.28 | 0.18506 |
| Nano | 17 | 12 | 1 | 31 | 51,632 | 206.69 | 0.04911 |
| Nano with diagnostics | 17 | 13 | 2 | 31 | 52,448 | 206.15 | 0.04866 |
| Stricter Nano | 16 | 15 | 7 | 31 | 58,377 | 225.37 | 0.05474 |
| Stricter Nano with diagnostics | 17 | 14 | 4 | 31 | 59,953 | 226.98 | 0.05524 |

The same manual rubric credits a concrete change for the primary defect only. For example, replacing a string with a number addresses the seeded p-map type error but can still violate the runtime constraint. Stricter Nano approved the stale tiny-invariant output without diagnostics and preserved the wrong prefix in its suggested revision with diagnostics. It also suggested changing legal imports and claimed that mitt required an optional handler. Recommendations were inspected, not applied.

**Keep Sonnet as the preferred reviewer for this comparison.** Stricter Nano without diagnostics approved six more valid patches than ordinary Nano, but still sent half the working patches back. Its estimated review cost was 70% lower than Sonnet and elapsed time was 54% longer. These are single runs on previously examined examples, excluding any resulting revision work. No production setting changed.

## Selective escalation from Nano to Sonnet

We kept strict Nano’s approvals and sent only revision requests to Sonnet. Sonnet’s decision was final. The [benchmark](../../benchmark/review_js_escalation.py) used the same 31 patches and corrected labels. The independent comparison replays saved Sonnet decisions on identical input hashes. In the [live comparison](../../benchmark/review_js_escalation.jsonl), Sonnet received the plain diff and Nano’s verdict with instructions to discard speculative requests. Both comparisons reuse the recorded first stage. Times sum individual review durations and exclude applying revisions. Each route has one observation per patch.

| Route | Sonnet reviews | Broken returned /17 | Specific fixes /17 | Working approved /14 | Calls | Tokens | Seconds | Estimated USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Sonnet alone | 31 | 17 | 16 | 11 | 32 | 41,536 | 146.28 | 0.18506 |
| Strict Nano alone | 0 | 16 | 15 | 7 | 31 | 58,377 | 225.37 | 0.05474 |
| Independent Sonnet replay | 23 | 16 | 15 | 12 | 55 | 90,609 | 345.65 | 0.20388 |
| Independent replay with diagnostics at both stages | 27 | 17 | 16 | 11 | 59 | 98,660 | 354.16 | 0.22293 |
| Sonnet shown Nano’s verdict | 23 | 13 | 12 | 10 | 54 | 97,044 | 324.92 | 0.20821 |

Sonnet cleared three of seven false alarms when shown Nano’s verdict. It also approved three broken patches by treating a suggested fix as already applied. These involved camelcase’s locale option (7), mitt’s event name (12) and a camelcase output claim (28). Nano’s approval of the stale tiny-invariant prefix (18) bypassed Sonnet entirely. The p-map control (3) was returned with the same runtime defect. Specific fixes use the manual rubric above.

**Keep Sonnet alone for final review.** Even independent replay cost more than Sonnet alone. The live second stage increased estimated cost by 12.5% and took 2.22 times as long in total. The live prompt also differed from the independent baseline, so this comparison cannot isolate the effect of including Nano’s verdict.

Run `python3 -B benchmark/review_js_escalation.py` to verify recorded inputs and reproduce totals. Add `--live` to resume missing Sonnet reviews.

## Reproduction

Run `python3 -B benchmark/analyze_minicpm_review.py` from the repository root for offline checks. [Data round one](../../benchmark/review_minicpm_data_0.jsonl), [data round two](../../benchmark/review_minicpm_data_1.jsonl), [state round one](../../benchmark/review_minicpm_state_0.jsonl) and [state round two](../../benchmark/review_minicpm_state_1.jsonl) contain the decisions, model identifiers, token counts and stop reasons.

Live scripts resume existing records. Use a fresh copy without the five MiniCPM output files for new trials. The local profile expects the OpenAI-compatible `minicpm5-15b-q5` server at `http://127.0.0.1:8081/v1`. Run the four review batches concurrently, then the patch generation tasks separately.

```bash
for block in data state; do
  for round in 0 1; do
    python3 -B benchmark/review_release.py "$block" "$round" --minicpm &
  done
done
wait
python3 -B benchmark/review_live.py --minicpm
```

For the mixed runs, configure the Sonnet profile used by [the runner](../../benchmark/sharing_runner.py) alongside the local server. The following scripts resume their own output files. Use a fresh copy without the three mixed output files to repeat the calls. Keep the earlier MiniCPM live output for both replays.

```bash
python3 -B benchmark/review_mixed.py
python3 -B benchmark/review_mixed_replay.py
python3 -B benchmark/review_mixed_replay.py --routed
```

Run `python3 -B benchmark/review_mixed.py --escalate` for the retry configuration. It resumes `benchmark/review_mixed_escalate.jsonl`. Inspect the saved diffs before running `python3 -B benchmark/review_mixed.py --check-escalation`. The checker uses Node with the permission flag and expects the fixture dependencies under `$FAN_PATCH_DEPS/node_modules`, including `retry`, `is-network-error` and `yocto-queue`.

Use `python3 -B benchmark/review_mixed.py --pin-code` and then `python3 -B benchmark/review_mixed.py --combined` for the two code routing configurations. Inspect the diffs before running the matching `--check-pin-code` and `--check-combined` commands. The checker exits unsuccessfully when a requested patch is missing, as in the first p-limit attempt.

For the Nano comparison, run `python3 -B benchmark/review_nano_routing.py` with both hosted models available via the configured LiteLLM profile. The script resumes saved trials. Inspect the diffs, run `python3 -B benchmark/review_nano_routing.py --check` and summarize with `python3 -B benchmark/analyze_review_nano_routing.py`. The last command also works offline with the saved results.

For Python and Go, run `python3 -B benchmark/review_nano_cross.py`, inspect the saved diffs, then run `python3 -B benchmark/review_nano_cross.py --check`. The recorded export failure produces a nonzero check exit. Use `python3 -B benchmark/analyze_review_nano_routing.py --cross` for offline totals. The Go checker uses the toolchain under `$FAN_PATCH_DEPS/go/bin` or the system Go installation.

For the complete repositories, use Python 3.12 or newer, Go and the configured hosted models. Set `FAN_REPOS` to a scratch directory (default `/private/tmp/fan-repos-v1`) and install `text-unidecode==1.3` into its `deps` subdirectory. Run `python3 -B benchmark/review_nano_repos.py` to resume or generate trials. Inspect diffs before running `python3 -B benchmark/review_nano_repos.py --check`. Use `python3 -B benchmark/analyze_review_nano_routing.py --repos` for offline totals. The example replay script is restricted to the original inspected records.

Run `python3 -B benchmark/review_repo_context.py` to resume the review comparison using the original repository patches. Run `python3 -B benchmark/analyze_repo_context.py` to verify input hashes, usage and recorded verdicts. Manual diagnosis scores apply only to the exact saved output. New runs require fresh grading.

For the instruction comparison, run `python3 -B benchmark/review_example_prompt.py` with the same dependencies as the full repository trials. Run `python3 -B benchmark/analyze_example_prompt.py` to rerun the new examples and verify the paired input hashes, usage and grades. The [manual grades](../../benchmark/analyze_example_prompt.py) are bound to the saved output digest.

To repeat the combined comparison, pass `--budget 16k` to both `benchmark/review_example_prompt.py` and `benchmark/analyze_example_prompt.py`. Omitting the flag selects the separate 4 KiB results.


Run `python3 -B benchmark/validate_repo_examples.py` with the same full-repository dependencies to regenerate the local results. Run `python3 -B -m unittest discover -s benchmark -p test_validate_repo_examples.py` to check the stored verdicts, supported syntax and refusal of unknown fixtures.

Run `python3 -B benchmark/bench_static_examples.py` to reproduce the read-only comparison. The runner downloads digest-pinned archives on cache misses under `FAN_STATIC_CACHE` (default `/private/tmp/fan-static`) and reads text from the archives in memory. Run `python3 -B -m unittest discover -s benchmark -p test_static_examples.py` to check the parser and saved results offline.

For the JavaScript and TypeScript experiment, use a separate scratch prefix. The [five compiler tests](../../benchmark/test_static_js.mjs) cover unsupported inputs, deliberate errors, output claims and non-execution.

```bash
export FAN_STATIC_JS_CACHE="$(mktemp -d)"
npm install --prefix "$FAN_STATIC_JS_CACHE" --ignore-scripts --no-save --no-audit --no-fund typescript@5.9.3
python3 -B benchmark/bench_static_js.py
node --test benchmark/test_static_js.mjs
```

The runner caches digest-pinned source archives in that directory. The default scratch prefix is `/private/tmp/fan-static-js`.

For the paired Sonnet experiment, use the same compiler prefix and the configured LiteLLM profile. Run `python3 -B benchmark/review_js_diagnostics.py` to resume trials. Run `python3 -B benchmark/analyze_js_diagnostics.py` to regenerate the reports, verify input hashes and costs, and compare decisions without making model calls.

For the paired Nano comparison, add `--nano` to both `python3 -B benchmark/review_js_diagnostics.py` and `python3 -B benchmark/analyze_js_diagnostics.py`. The analyzer checks both models' inputs and configured rates. Its manual fix counts apply only to the saved output hashes.

Use `python3 -B benchmark/review_js_diagnostics.py --strict` to resume the stricter Nano trials. Run `python3 -B benchmark/analyze_js_diagnostics.py --strict` to compare the original and corrected labels, verify the approval rule and input hashes, and check usage against prices. The analyzer requires the cached source archives and compiler to reproduce reports without network access.
