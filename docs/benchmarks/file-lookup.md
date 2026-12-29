# File lookup in offline Pi profiles

**The benchmark environment could make a working search tool unavailable.** The Pi extension calls the built-in `find` tool. The local Pi 1.10.0 installation had `fd` 10.5.0 under its profile's `bin` directory. Our benchmark used a fresh offline profile. It inherited the shell PATH, which included `rg` and omitted `fd`. The original search failures therefore cannot be attributed to model choice alone.

A trace of the exhibit task showed failed `find` calls reporting that `fd` was unavailable. A content search for a site name could return the index mentioning a card and omit the card itself, whose text contained only the artist name. Direct reads and directory listings could still reach it. Earlier results remain archived. They lack the individual error traces needed to say which particular answers this affected.

The [benchmark setup](../../benchmark/search_tools.py) now gives both ordinary Pi and workers access to installed search executables. PATH takes precedence. The helper links only `fd` and `rg` from the configured Pi profile into the disposable profile if needed. It does not copy credentials or settings. The normal benchmark warns if a binary is unavailable. The controlled repeat requires both.

## Controlled comparison

The [runner](../../benchmark/batch_lookup.py) used three parallel tasks with sharing disabled on each dataset. Each request asked for three direct values and three lookups through linked files. Two linked records existed. One was intentionally absent. The tests used the original museum exhibit case and new venue and parcel fixtures. Each configuration ran once per model per dataset in rotated order. The [18 saved runs](../../benchmark/batch_data/lookup.jsonl) include tool outcomes by worker, model usage and answers.

| Search environment | Correct | Fully cited | Existing links resolved | Missing links recognized | Failed find calls / attempts | Model calls | Tokens | Est. USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Missing fd | 35/36 | 35/36 | 11/12 | 6/6 | 25/25 | 94 | 128,701 | 0.07681 |
| Installed fd | 36/36 | 36/36 | 12/12 | 6/6 | 0/28 | 80 | 101,624 | 0.05796 |
| Missing fd with error guidance | 36/36 | 35/36 | 12/12 | 6/6 | 17/17 | 84 | 113,962 | 0.06302 |

| Model | Missing fd | Installed fd | Missing fd with error guidance |
|---|---:|---:|---:|
| Sonnet 5, median seconds | 7.61 | 5.01 | 5.27 |
| GPT-5.4 Nano, median seconds | 6.23 | 6.02 | 5.84 |

Restoring the binary reduced reported tokens by 21% and estimated cost by 25% in this sample. The single missed value was Sonnet returning UNKNOWN for an existing artist card. With guidance, Nano missed a required source on one venue answer. This is too little evidence to claim a general accuracy improvement. The repeatable finding is the tool failure itself. Provider timing, caching and overlapping jobs can affect cost and latency.

Version 0.6.0 adds guidance to failed `find` results in direct batches. It tells the worker that failure cannot establish absence, suggests a direct read or listing for a known in-scope path, and distinguishes content search from filename search. This adds no orchestrator call. It leaves successful search results and other commands alone. The installed-package test verifies that the worker sees the guidance once in its transcript and can still use a direct read.

## Repeat with search available

We repeated the [three batch tasks](batch-validation.md) on both models, with the renamed local lookup tables, fresh ordinary Pi controls and the same task-first worker assignments. Search executables were available in every profile. The [24 raw runs](../../benchmark/batch_data/recheck.jsonl) are separate from the controlled comparison above. The repeat started before the error guidance was integrated. Use the controlled comparison above to evaluate the reminder separately.

| Model | Mode | Correct | Fully cited | Median s | Calls | Tokens | Est. USD |
|---|---|---:|---:|---:|---:|---:|---:|
| Nano | Ordinary Pi | 18/18 | 15/18 | 6.26 | 10 | 25,337 | 0.00785 |
| Nano | Serial | 18/18 | 18/18 | 12.82 | 32 | 57,034 | 0.01424 |
| Nano | Parallel | 18/18 | 17/18 | 5.50 | 36 | 75,477 | 0.01555 |
| Nano | Parallel with sharing | 16/18 | 15/18 | 4.75 | 31 | 60,294 | 0.01641 |
| Sonnet | Ordinary Pi | 18/18 | 18/18 | 4.20 | 9 | 33,046 | 0.05178 |
| Sonnet | Serial | 18/18 | 18/18 | 13.00 | 32 | 58,701 | 0.04995 |
| Sonnet | Parallel | 18/18 | 18/18 | 4.99 | 33 | 60,664 | 0.04412 |
| Sonnet | Parallel with sharing | 18/18 | 18/18 | 4.91 | 34 | 68,317 | 0.06503 |

Parallel batches with sharing off finished faster than serial in 6/6 pairs (median paired speedup 2.41×), and faster than ordinary Pi in 4/6 pairs (1.06×). The ordinary Pi comparison was close. Sonnet's train time differed by just 0.04 seconds and its exhibit time by 0.01 seconds. Parallel Nano beat ordinary Nano on all three inputs, using nearly three times as many tokens. Prices use the [same rates](../../benchmark/analyze_nano_matrix.py) as the original study.

The only wrong values came from one Nano run with sharing enabled. The South train response used North's ID and time, despite citing South's filename. No board notes were posted or delivered. This does not show that sharing caused the error. Check source contents when a decision depends on a specific record. Filename coverage alone will miss incorrect attribution.

Keep direct batches opt-in. Use them for independent assignments where separate results are useful. Ordinary Pi remains a strong baseline on these short tasks.

## Reproduction

Run these commands from the repository root for offline scoring.

```sh
python3 -B benchmark/batch_lookup.py
python3 -B benchmark/batch_validation.py --recheck
python3 -B -m unittest discover -s benchmark -p 'test_batch*.py'
```

Live runs use the [configured models](../../benchmark/README.md) and incur inference charges. The first experiment requires `rg` on PATH and `fd` in Pi's profile only. The recheck accepts both tools on PATH or in the Pi profile.

```sh
python3 -B benchmark/batch_lookup.py --live --out /tmp/lookup-repeat.jsonl
python3 -B benchmark/batch_validation.py --recheck --live --out /tmp/batch-repeat.jsonl
```
