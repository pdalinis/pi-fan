# Research beyond codebases

[Record batches](../docs/benchmarks/record-batches.md) compare CSV and JSONL extraction with different group sizes on Nano and Sonnet. Regrade the archived results with `python3 -B benchmark/analyze_records.py`.

[Structured batch review](../docs/benchmarks/batch-review.md) compares two worker models, selective and full review, and the effects of accepting suggestions. Run `python3 -B benchmark/analyze_review_batches.py` for offline scoring.

[Batch previews and call limits](../docs/benchmarks/batch-limits.md) compares preview counts to live work, including edits, refreshes and cached exports.

[Verification and export](../docs/benchmarks/verification-export.md) covers local checks, selective retries, CSV and JSONL. Run `python3 -B benchmark/analyze_verification.py` to replay the archived answers offline.

[Batch resume measurements](../docs/benchmarks/batch-resume.md) cover file edits, interruptions and changing models. Run `python3 -B benchmark/analyze_resume.py` to verify the archived results offline.

[Adaptive review](../docs/benchmarks/adaptive-review.md) compares routing, selective second passes and format reminders on public source files, manifests and documentation. Run `python3 -B benchmark/analyze_adaptive.py` for offline scoring.

[Structured batch results](../docs/benchmarks/structured-routing.md) compare schema validation, retries and worker selection. Run `python3 -B benchmark/analyze_route_study.py` to score the saved responses offline.

[Self-contained file batches](../docs/benchmarks/files-only.md) compares lookup tools with `--files-only`. Run `python3 -B benchmark/analyze_files_only.py` to check the saved trials.

[Quotation checks](../docs/benchmarks/batch-quotes.md) measures literal evidence matching and selective retries on 66 files. Run `python3 -B benchmark/analyze_batch_quotes.py` for offline validation.

[Incomplete documents](../docs/benchmarks/batch-documents.md) tests file batches on minutes, email threads and deployment logs. Recompute scores offline with `python3 -B benchmark/analyze_batch_documents.py`.

[File-driven batches](../docs/benchmarks/batch-each.md) compares ordered JSON extraction and selective verification. Check saved answers offline with `python3 -B -m unittest discover -s benchmark -p test_batch_each.py`.

[Small files in direct batches](../docs/benchmarks/batch-study.md) tests the new `--file` argument, task prompts, source presentation and ordinary Pi controls. [Detailed results](../docs/benchmarks/batch-study-tables.md) link to every saved run. Verify the archive offline with `python3 -B benchmark/analyze_batch_study.py`.

[File lookup and the search-enabled repeat](../docs/benchmarks/file-lookup.md) cover a missing `fd` dependency in earlier offline profiles. Use `python3 -B benchmark/batch_validation.py --recheck` to score the fresh controls and batches.

[Direct batch validation](../docs/benchmarks/batch-validation.md) compares ordinary Pi, serial and parallel workers, board use, missing evidence and instruction order on three new datasets. Score the candidate offline with `python3 -B benchmark/batch_validation.py --candidate`.

Run `python3 -B benchmark/batch_smoke.py` to exercise the local `/fan --batch` command on the same three inventory tasks with one and three slots. This makes paid calls using both configured Nano and Sonnet profiles. Each JSON line includes elapsed seconds, model calls, tokens, scores and the direct answer. The six expected values each require three filenames for source credit.

In the [four recorded smoke runs](batch_smoke.jsonl), all six values were correct and fully cited in each run. Each configuration saw the same single fixture. These timings check the implementation and provide no estimate of variation across tasks.

| Model | Slots | Seconds | Calls | Tokens |
|---|---:|---:|---:|---:|
| Nano | 1 | 23.62 | 9 | 12,329 |
| Nano | 3 | 9.88 | 10 | 14,856 |
| Sonnet | 1 | 20.45 | 10 | 20,919 |
| Sonnet | 3 | 9.22 | 11 | 22,866 |

[Seven research use cases](../docs/benchmarks/domains.md) compare ordinary Pi, worker sharing, sequential and parallel assignments, and an experimental direct-answer path. [Detailed tables](../docs/benchmarks/domain-tables.md) link to the recorded results. Run `python3 -B benchmark/domain_summary.py` to verify the archive offline.

# Final patch review

[Cross-model review and worker tests](../docs/benchmarks/portable.md) compare Nano and Sonnet on executable examples, code patches and end-to-end research.

[MiniCPM and Sonnet](../docs/benchmarks/minicpm-review.md) compares the two reviewers on the same patch pairs. Verify local results with `python3 -B benchmark/analyze_minicpm_review.py`.

[Proposed file context](../docs/benchmarks/review-context.md) compares the default diff with the opt-in `/fan --review-source` flag. Run `python3 -B benchmark/analyze_review_context.py` to verify the saved release evidence offline.

# Worker sharing benchmarks for pi-fan 0.4.0

The 220 scored trials cover three questions. Each linked report includes methods, limitations and commands for repeating the experiment.

| Report | Trials | Finding |
|---|---:|---|
| [Planner decisions](../docs/benchmarks/auto-planner.md) | 160 | The shipped Auto prompt matched 17 of 20 expected decisions with MiniCPM and 15 of 20 with Sonnet. |
| [End-to-end research](../docs/benchmarks/auto-workers.md) | 36 | Never and Always covered the same number of requested facts. Workers made 15 board lookups and posted no findings. |
| [Early file locations](../docs/benchmarks/early-lead.md) | 24 | Two automatic delivery experiments delivered 11 matching leads. Only one recipient read the rule without searching first. |

The trials use two workers and small synthetic projects. Planner-only trials exclude workers, and the early-location trials use fixed assignments. Only the end-to-end comparison measures the shipped modes from planning through the final answer. The alternative planner formats and automatic delivery experiments operate on temporary copies of the extension. The npm package excludes this directory.

## Check the saved measurements

Run from the repository root with Python 3.10 or later. These commands read the included JSONL files without contacting a model. The worker reports explain how answers were graded. The analyzers aggregate those grades.

```sh
python3 -B benchmark/analyze_auto_planner.py
python3 -B benchmark/analyze_auto_workers.py
python3 -B benchmark/analyze_early_lead.py
```

## Run new trials

Use the v0.4.0 checkout with Node.js 22.19 or later and Pi 1.10.0 on PATH. The harness instruments the extension source, so changes to the source can require updates to the harness. The local provider expects an OpenAI-compatible endpoint at `http://127.0.0.1:8081/v1` serving `minicpm5-15b-q5`. Hosted trials use `claude-sonnet-5` from an existing Pi LiteLLM profile and incur provider usage.

The hosted runner reads the `litellm` entry in the Pi profile's `auth.json` and `models-store.json`. It checks the configured model endpoint against the profile's `LITELLM_BASE_URL` and passes the key to the isolated Pi subprocess through its environment. Use the local option if this configuration is unavailable. Each trial creates a temporary profile and copies only fixture files into the working project.

Use separate output paths for new runs. Raw traces can include tool arguments, paths and model text. Review them before sharing. The reports link to the reduced measurement files used for this release.
