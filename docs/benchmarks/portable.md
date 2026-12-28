# Testing review and worker instructions across models

The strongest candidate for further testing is a reviewer instruction for patches with proposed source. It asks the reviewer to follow the changed behavior through the actual code and demonstrate a failed requirement before requesting edits. Nano made fewer unnecessary revision requests. Sonnet was already close to the ceiling on these tests. Keep the existing defaults and model selection controls while testing this with more providers.

The eight-hour run recorded 1,867 patch reviews and 48 end-to-end research runs, totaling 3,048 metered model calls, 4,285,283 tokens and an estimated $7.08. This counts repeated observations. It excludes baselines saved before this experiment. No production settings changed.

## Code review

The [candidate instruction](../../benchmark/review_portable.py) is called `proof` in the records. Both arms include proposed source, the same request, the same diff and the same worker assignment. No new tools or model-specific branches are required. These runs call the real patch reviewer through a temporary extension. A decision is scored correct if a broken patch gets a revision request or a valid patch gets an empty revisions array. A reviewer can reject a patch for the wrong reason. These scores do not establish that its proposed fix works.

| Set | Reviewer | Rule | Broken returned | Valid approved | Correct | Calls | Tokens | Seconds | Est. USD |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| Existing | Nano | Default | 45/48 | 30/48 | 75/96 | 96 | 99,767 | 376.81 | 0.07681 |
| Existing | Nano | Candidate | 45/48 | 45/48 | 90/96 | 96 | 98,900 | 306.06 | 0.06817 |
| Existing | Sonnet | Default | 47/48 | 48/48 | 95/96 | 96 | 102,613 | 263.05 | 0.38047 |
| Existing | Sonnet | Candidate | 47/48 | 46/48 | 93/96 | 96 | 103,434 | 262.38 | 0.38868 |
| Fresh | Nano | Default | 24/24 | 7/24 | 31/48 | 48 | 53,286 | 213.70 | 0.04359 |
| Fresh | Nano | Candidate | 24/24 | 16/24 | 40/48 | 48 | 54,689 | 199.07 | 0.04156 |
| Fresh | Sonnet | Default | 23/24 | 22/24 | 45/48 | 48 | 50,245 | 134.60 | 0.19129 |
| Fresh | Sonnet | Candidate | 23/24 | 22/24 | 45/48 | 49 | 51,096 | 134.85 | 0.19324 |
| Repeat | Nano | Default | 24/24 | 8/24 | 32/48 | 48 | 55,291 | 220.83 | 0.04609 |
| Repeat | Nano | Candidate | 24/24 | 18/24 | 42/48 | 48 | 56,693 | 204.71 | 0.04406 |
| Repeat | Sonnet | Default | 23/24 | 23/24 | 46/48 | 48 | 50,694 | 127.80 | 0.19578 |
| Repeat | Sonnet | Candidate | 23/24 | 22/24 | 45/48 | 48 | 50,377 | 127.72 | 0.19261 |

The first 96 patches were development data. We tested the candidate after observing failures in earlier batches. Nano gained 17 decisions and lost two on matched inputs. The separate [fresh set](../../benchmark/portable_fresh.py) contains 24 new JavaScript and Python pairs. Within each pair the diff is identical. An unchanged helper or caller determines the outcome. Locally executed checks verify both labels before review. The first fresh run interleaved the four combinations and rotated which came first. Nano gained nine decisions and lost none. Sonnet had identical decisions. The two patches in a pair are related and the examples are small, so the raw patch count overstates the amount of independent evidence.

In the repeat, we shuffled the same fresh cases with a new seed and swapped the starting prompt. Nano gained ten decisions and lost none. Sonnet gained one and lost two. Nano reduced unnecessary changes in both runs while taking slightly fewer seconds and using slightly more tokens. The repeat checks variability on these examples. Testing a third reviewer and actual revised patches would help establish portability before any default change.

### Does field order matter?

We selected the six fresh pairs where either model missed the same case twice under the candidate prompt. We moved proposed source ahead of the diff in the input JSON and kept the prompt unchanged. Sonnet scored 11/12, compared with 9/12 and 10/12 before. It caught an unchanged caller stripping too many leading slashes. Nano improved from 7/12 in both prior rounds to 8/12, but missed a percentage conversion defect that it previously caught. Selection on prior failures makes improvement more likely even without a change. Keep the original order pending a fresh comparison.

## Examples and reference files

On the previous 31 README patches, the strict instruction returned all 17 broken patches on Sonnet and approved 10/14 valid patches. The [earlier default](minicpm-review.md#requiring-concrete-defects-for-nano-revisions) approved 11/14. The short instruction approved only 9/14 on Sonnet and 3/14 on Nano.

Using the same `trace` prompt throughout, we varied the reference material from five pinned packages. Each cell gives broken patches returned for changes and working patches approved. Declaration files were used where available, otherwise the package TypeScript source served both roles. Combined context includes the implementation and declarations stripped of documentation blocks.

| Reference | Nano /17 and /14 | Sonnet /17 and /14 | Nano tokens | Sonnet tokens |
|---|---|---|---:|---:|
| None | 16, 6 | 17, 10 | 55,568 | 40,668 |
| API | 16, 10 | 17, 9 | 70,996 | 88,123 |
| Implementation | 16, 10 | 17, 10 | 97,230 | 107,395 |
| Combined | 17, 9 | 17, 11 | 103,305 | 111,543 |

Both reviewers identified the p-map concurrency constraint in the implementation-only run. Some other runs rejected the snippet for omitting an example output, which the request did not require. Nano exhausted both output attempts on one implementation-only case. Sonnet had one incomplete review in the separate combined-context `witness` variant. Both failures count against accuracy and all metered usage is included. Automatically attaching all reference files would add substantial overhead. These trials use benchmark-only reference data and do not expand the files sent by the extension.

On [48 new output claims](../../benchmark/portable_outputs.py), Sonnet made 48/48 correct decisions with each of three prompts. Nano scored 38/48 with the default, 42/48 with `trace` and 40/48 with `witness`. We executed the fixed expressions in Node and Python to generate the labels. The models saw the example and claimed result only.

## Parallel research through the final answer

We ran [three small synthetic projects](../../benchmark/portable_workers.py) covering a Python service, JavaScript client and Markdown manual. Each trial used a fresh Pi profile, three independent questions, live planning, worker tools, automatic board selection and synthesis. Every parent and worker pairing ran each request with one and three slots under both the current instructions and a shorter alternative. This yields 48 runs in [the worker log](../../benchmark/portable_workers.jsonl).

| Parent | Workers | Correct numbered lines /36 | Exact three-line answers /12 | Median seconds | Calls | Tokens | Est. USD |
|---|---|---:|---:|---:|---:|---:|---:|
| Nano | Nano | 18 | 1 | 33.42 | 330 | 383,884 | 0.14748 |
| Nano | Sonnet | 35 | 7 | 17.51 | 209 | 374,331 | 0.30858 |
| Sonnet | Nano | 36 | 11 | 49.51 | 329 | 400,899 | 0.31339 |
| Sonnet | Sonnet | 35 | 10 | 26.29 | 300 | 562,086 | 0.63637 |

| Parent | Workers | One slot, median seconds | Three slots, median seconds | Correct lines, one slot /18 | Correct lines, three slots /18 |
|---|---|---:|---:|---:|---:|
| Nano | Nano | 43.76 | 29.19 | 12 | 6 |
| Nano | Sonnet | 27.15 | 13.77 | 18 | 17 |
| Sonnet | Nano | 52.11 | 22.82 | 18 | 18 |
| Sonnet | Sonnet | 37.16 | 22.10 | 17 | 18 |

With three slots the Sonnet parent and Nano workers produced six exact responses in six trials. Estimated cost averaged $0.0261 per request versus $0.0531 with Sonnet in both roles, a 51% reduction. The reverse pairing was quicker but gave an incorrect layout for the JavaScript theme question in one run. The drop in total correct lines with parallel workers was concentrated in the all-Nano configuration.

The original literal-coverage metric counted words in a caveat after an incomplete answer. We added a stricter post-run check. Each of the first three nonempty lines must give its question number, filename and two expected values in order, ignoring punctuation. Exact answers must also have no extra lines. An automatically appended recovery notice therefore costs a formatting point. The table uses these stricter checks. The original coverage scores remain in the log.

Three slots were faster in 21/24 matched comparisons. Median time was 40.81 seconds with one slot and 22.43 with three. The median of the individual speed ratios was 1.70. Correct lines fell from 65/72 to 59/72. The shorter worker prompt scored 58/72 versus 66/72 for the current instructions and increased total calls from 571 to 597. Keep the existing instructions. The fastest mixed pairing merits a larger comparison on unfamiliar repositories.

One sequential Sonnet-parent run with Nano workers took 349.06 seconds after a provider timeout and successful retry. Removing that matched pair leaves 20 of 23 faster with three slots, with a median paired speed ratio of 1.63. All usage totals reflect recorded calls. A small number of worker trials overlapped the start of the repeat review batch. Each configuration was run only once per project and the projects required simple lookups. These data cannot establish a universal model ranking.

## Follow-up with Opus 5.5 as orchestrator

This separate round used the same three projects, three parallel slots, automatic sharing and two worker instructions. Opus planned and synthesized the answers. We ran six trials with Nano workers, then six with Sonnet workers. The first two rows are the archived Sonnet baselines. The new round is excluded from the eight-hour totals above.

| Parent | Workers | Correct values /18 | Strict lines /18 | Exact responses /6 | Median seconds | Calls | Tokens | Est. USD per run |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Sonnet 5 | Nano | 18 | 18 | 6 | 22.82 | 158 | 196,444 | 0.02605 |
| Sonnet 5 | Sonnet 5 | 18 | 18 | 5 | 22.10 | 148 | 276,528 | 0.05314 |
| Opus 5.5 | Nano | 17 | 16 | 3 | 30.44 | 137 | 162,743 | 0.03826 |
| Opus 5.5 | Sonnet 5 | 18 | 12 | 4 | 12.00 | 87 | 156,029 | 0.04200 |

Correct values use the archived attribution metric, checking that both expected literals occur in order on a line with the correct filename and no competing values. We inspected the new responses manually. Two Opus answers with Sonnet workers included introductory sentences before three correct lines. This explains the six missed lines under strict positional scoring. Both occurred with concise instructions. With default instructions Opus and Sonnet workers delivered three exact responses in three trials, with a median of 19.41 seconds.

With Nano workers, the retry example took the rate-limit branch despite the earlier exhaustion check. One correct installer answer was labeled unverified, and the client answer included a separate verification warning. The value score credits correct literals even when qualified. Opus with Sonnet workers used 50 fewer calls than Opus with Nano workers and cost about 10% more. The short tasks, fixed run order and historical baselines limit any inference about general speed.

The [12 new records](../../benchmark/opus_workers.jsonl) cost an estimated $0.48150 in total. Opus was registered under a separate temporary provider name using the configured LiteLLM endpoint. Per million tokens the profile specified $4 input, $0.20 cache reads, $5 cache writes and $20 output. Run `python3 -B benchmark/opus_workers.py` to verify and score the saved data. The optional `--live` flag resumes missing trials.

## Reproduction

Run `python3 -B benchmark/verify_portable.py` from the project root to check all archived result hashes and totals without model calls or source downloads. For full input verification, run with the same local benchmark prerequisites as [the JS diagnostics experiment](minicpm-review.md#reproduction). The schedule command verifies saved inputs, labels, prompt hashes, order and costs without calling a model by default. The package cases need the pinned archives and local compiler. Raw review records are in [benchmark/portable](../../benchmark/portable). Usage includes retries and uses the [configured prices](../../benchmark/analyze_nano_matrix.py). Elapsed time excludes pacing between trials. Hosted response latency varies with load.

```bash
python3 -B benchmark/portable_schedule.py strict brief trace interfaces implementations combined helpers validation proof outputs fresh repeat source_first
python3 -B benchmark/analyze_portable.py
python3 -B benchmark/analyze_portable_workers.py
python3 -B -m unittest discover -s benchmark -p test_portable.py
```

To resume a partial review batch, pass its name with `--live --until` and a timezone-aware ISO timestamp to the schedule script. Worker trials use `benchmark/portable_workers.py --until` with the same timestamp format. Runs resume from the saved prefix. Use a separate checkout without those result files for a new trial. Provider setup and pricing are separate from the prompts, fixtures and grading rules.
