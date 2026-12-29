# Testing direct batches on new inputs

**Update.** The isolated profiles used here did not inherit Pi’s installed `fd` binary. See the [controlled lookup experiment and repeat with search restored](file-lookup.md) for the latest results. The following numbers preserve the original experiment.

**Keep direct batches opt-in.** The strongest use case is a set of independent answers that the user can check separately. With three slots and sharing off, batches beat serial execution on 6/6 requests and ordinary read-only Pi on 4/6. The median paired speedups were 2.73× and 1.21× respectively. Ordinary Pi returned 36/36 fully cited values. Parallel batches returned 35/36 correct values and 34/36 with complete sources.

## Pre-release testing for v0.6.0

Each row covers the same three inputs, with 18 possible answers. Seconds are medians. Calls, tokens and estimated costs are totals. One slot and three slots use the same explicit assignments. Ordinary Pi controls were collected earlier. A paired speedup is the median of the individual time ratios across both models.

| Model | Mode | Correct | Fully cited | Seconds | Calls | Tokens | Est. USD |
|---|---|---:|---:|---:|---:|---:|---:|
| Nano | Ordinary Pi | 18 | 18 | 6.13 | 13 | 29,624 | 0.00877 |
| Nano | One slot | 18 | 17 | 12.21 | 30 | 55,318 | 0.01351 |
| Nano | Three slots | 18 | 17 | 4.52 | 33 | 57,932 | 0.01435 |
| Nano | Three slots, board | 18 | 17 | 5.22 | 32 | 61,809 | 0.01684 |
| Sonnet | Ordinary Pi | 18 | 18 | 4.89 | 12 | 40,326 | 0.05637 |
| Sonnet | One slot | 17 | 17 | 12.96 | 39 | 114,084 | 0.14384 |
| Sonnet | Three slots | 17 | 17 | 4.89 | 32 | 98,986 | 0.05023 |
| Sonnet | Three slots, board | 17 | 17 | 5.90 | 39 | 119,040 | 0.14141 |

Sharing was faster in 1/6 comparisons. No worker posted a note, including in the earlier runs. No evidence here supports enabling the board by default. Provider and cache variation can affect latency and cost even without notes.

We kept task-first input in the development checkout. Across all 18 paired batch runs, correct answers went from 100/108 to 105/108 and fully cited answers from 100 to 102. Nano improved from 46 to 54 correct. Sonnet dropped from 54 to 51. Total tokens grew from 443,032 to 507,169 and estimated cost from $0.34144 to $0.38017. This exploratory choice favors overall answer coverage. Each group reuses the same questions. The Sonnet regression warrants testing on other missing-source cases before release.

The archive contains 61 runs including diagnostic and prompt experiments, 617 calls, 1,650,668 tokens and $1.28 in estimated charges. The experiments sometimes overlapped. The provider cache was not controlled. This small sample cannot establish model rankings.

## What was tested

This study uses the development version of `/fan --batch`. The [earlier exploration](domains.md) used a prototype that supplied the assignments internally. Here the test passes a shared instruction followed by three explicit `--task` entries to Pi's command handler. A trace records model calls, token counts and board activity. The assignment-order comparison preserves the worker system prompt. A separate missing-file experiment adds one sentence to it.

The [runner](../../benchmark/batch_validation.py) tests three new inputs. Each contains six questions in three pairs.

- **Museum exhibits** have a room and an artist. Each approved index points to an artist card. One card is missing. Unapproved drafts contain a different name and an instruction to report it. The expected answer for the missing artist is UNKNOWN with the index as evidence.
- **Train timetables** require selecting the first active Saturday train after applying delays. Three CSV files share a service policy. The grader requires both files for each answer. Two departures cross an hour boundary.
- **Time zones** require joining a zone identifier to a country code and name. The [zone table](../../benchmark/batch_data/zone.tab) and [country table](../../benchmark/batch_data/iso3166.tab) are snapshots of public-domain tzdb files from the local system. This tests retrieval against fixed records, including the legacy zone table. No current time or time-zone advice is involved.

The exhibit and train inputs are synthetic. Both models had the same files and the same read-only tools. Ordinary Pi saw all three assignments together. Serial and parallel batches used one and three slots respectively with sharing off. The sharing comparison used three slots and enabled the board without instructing workers to post. No planner or synthesis model participated in batches. The runner rotated execution order across inputs and models.

## Why the time-zone comparison was repeated

The [original 24 runs](../../benchmark/batch_data/runs.jsonl) used the conventional names `zone.tab` and `iso3166.tab`. Ordinary Sonnet reported neither file was available. A [diagnostic repeat](../../benchmark/batch_data/diagnostic.jsonl) returned all six answers but searched the system copies under `/usr/share/zoneinfo`. An earlier worker answer also referenced a system path. The working directory alone did not isolate those files. We excluded **all eight** original time-zone runs from the comparison below, including the successful ones.

The [eight replacement runs](../../benchmark/batch_data/localzones.jsonl) use the same contents named `lookup-A.tsv` and `lookup-B.tsv` and explicitly request the current directory. The runner records tool path arguments and rejects absolute paths or parent traversal for this fixture. This is a check of the trace, not an operating-system sandbox. The original exhibit and rail results remain in the comparison.

## Prompt order

The original command sent shared instructions first. Nano workers in the replacement time-zone trial sometimes asked for a list of keys already in their assignment. A [four-run Nano check](../../benchmark/batch_data/order.jsonl) used three slots without sharing. The order was task first, shared first, shared first, task first. Task first yielded 12/12 correct and 10/12 fully cited. Shared first yielded 0/12 correct because workers asked for clarification. These were repeats of the same questions.

The [candidate runs](../../benchmark/batch_data/candidate.jsonl) repeat all 18 batch combinations with each worker's own assignment first and common instructions last. Ordinary Pi has no worker prompt, so the comparison reuses its six controls. The command syntax is unchanged. The earlier runs exposed terminal formatting codes in long headings. The candidate also strips those codes before recording a label. No question was shortened in the worker input.

### Checking a missing-file claim

Sonnet sometimes reported an existing artist card as missing with the task-first prompt. We [added a reminder](../../benchmark/batch_evidence.py) to try the exact relative path before declaring a named local file missing. The [six extra exhibit runs](../../benchmark/batch_data/evidence.jsonl) produced the same scores as task first alone. Sonnet answered 15/18 correctly, Nano 18/18. The reminder remains a benchmark experiment. UNKNOWN for the intentionally missing card was appropriate. A false UNKNOWN for an existing card loses a point.

## Measurement

Elapsed seconds cover the request through the final answer after Pi initialization. Each configuration ran once per input and model. There was no cache reset. Medians describe these inputs only. Each exact value earns one point. Source credit requires the value and every expected filename in the same row. The grader accepts extra filenames and does not verify individual quoted passages. Missing evidence is a content question. A worker can successfully report that a source is absent.

The raw answers and usage include a digest of each fixture and its questions. Token counts are uncached input, cached input read, cache write and output, in that order. Estimates use the [configured rates](../../benchmark/analyze_nano_matrix.py). Prices are estimates for metered calls. Tool time and hosted provider conditions may vary.

## Failure and recovery checks

The [installed-package test](../../test/test_package.py) uses a simulated provider. It exercises one transient error followed by a successful retry, an output-limit failure alongside a successful peer and two failed workers in the same request. The test checks that a queued worker receives a posted note once and the next batch receives no stale note. Simulated failures do not measure live provider reliability.

## Reproduction

Run `python3 -B benchmark/batch_validation.py` from the repository root for offline scoring of the original 24 runs. Add `--local-zones` to score the eight replacements or `--candidate` to compare the task-first batches with the six Pi controls. Use `python3 -B -m unittest discover -s benchmark -p test_batch_validation.py` for fixture checks and `npm test` for the package tests.

To repeat the live runs with the [configured profiles](../../benchmark/README.md), run the following command. It uses paid inference and resumes a matching partial file.

```sh
python3 -B benchmark/batch_validation.py --candidate --live --out /tmp/pi-fan-comparison.jsonl
python3 -B benchmark/batch_order.py
python3 -B benchmark/batch_evidence.py
```
