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
