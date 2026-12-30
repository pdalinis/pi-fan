# Changelog

## [0.11.0]

- Process a CSV or JSONL file with `--batch --input`. Group records with `--chunk-size`, preview calls and retry missing or invalid results by row.
- Limit record contents sent to models with repeatable `--column` selections. Field checks can allow explicit null using `allowNull`.
- Use `--key` with checkpoints to reuse records after reordering. Compare against a full JSONL export with `--compare` and optionally export just the changes with `--changes-only`.

## [0.10.0]

- Attached-file batches support optional review of all, selected or sampled rows. Suggestions preserve the worker answer unless you explicitly add `--accept-corrections`.
- Added reusable `--profile` defaults, per-run worker and reviewer choices, and local duplicate and consistency checks.
- Preview attached-file batches with `--dry-run` and cap worker requests with `--max-calls N`. A zero limit allows fully cached exports.
- Structured batches can save JSONL or CSV with `--output`. Existing files require `--overwrite`.
- Added numeric, string and array bounds to schemas. Optional `--verify` rules check source text, values, comparisons and integer sums before retries or checkpoint reuse.

## [0.9.0]

- Added opt-in `--resume name` for attached-file batches, `--refresh` for individual assignments and `/fan-clear name` to remove saved answers for the current project.
- Checkpoints store unencrypted answers under the Pi profile. Existing defaults are unchanged. See the [resume and incremental processing benchmarks](https://github.com/pdalinis/pi-fan/blob/v0.9.0/docs/benchmarks/batch-resume.md).

## [0.8.1]

- Remind workers to return a JSON object after the attached text when a batch uses both `--files-only` and `--schema`. This adds no extra model call. See the [benchmark results](https://github.com/pdalinis/pi-fan/blob/v0.8.1/docs/benchmarks/adaptive-review.md).

## [0.8.0]

- Added `--schema` for local validation of structured batch answers using a documented JSON Schema subset.
- Added opt-in `--retry-model same` and `--retry-model provider/model` for one corrective attempt on individual structured output failures.
- Published [structured batch benchmarks](https://github.com/pdalinis/pi-fan/blob/v0.8.0/docs/benchmarks/structured-routing.md) comparing validation, retries and experimental worker routing. Existing defaults are unchanged.

## [0.7.0]

- Added `--files-only` to run attached batches without lookup tools or the worker board.
- Added `/fan --batch --each "reports/*.csv"` for one read-only task per matching file.
- Added `--format json` to return ordered batch results with per-task errors.
- Published [file-batch measurements](https://github.com/pdalinis/pi-fan/blob/v0.7.0/docs/benchmarks/files-only.md) and [evidence verification experiments](https://github.com/pdalinis/pi-fan/blob/v0.7.0/docs/benchmarks/batch-quotes.md). Existing defaults are unchanged.

## [0.6.0]

- Added `/fan --batch` for explicit, independent read-only tasks. Each worker returns a labeled answer directly. Existing defaults are unchanged.
- Use `--file` in a batch to provide small shared or task-specific text files on the first worker call. The configured worker provider receives the file contents.
- Batch results follow assignment order and keep successful answers when another worker fails.
- Published [Nano and Sonnet benchmarks](https://github.com/pdalinis/pi-fan/blob/v0.6.0/docs/benchmarks/batch-study.md) comparing batch runs with and without files.

## [0.5.0]

- Use `/fan --review-source` to include the proposed contents of small changed files with the diff for final patch review. The option applies to one request and can send unchanged lines to the review provider. Expanded results show the number of complete files included in the last review.
- Added model selection guidance and reproducible benchmarks for final review and parallel research. Existing model and sharing defaults are unchanged.

## [0.4.0]

- Workers can share assignments, status and short findings through an in-memory board. Sharing defaults to `never`. Set `/fan-sharing always` or try `/fan-sharing auto` to let the orchestrator decide during planning. Override one run with `/fan --share` or `/fan --no-share`.
- Each stage and batch has its own board. Workers see changed notes once on their next turn. When sharing is enabled, configured providers can receive peer assignments and notes.
- Open `/fd` for live sharing status, model calls, reported tokens and estimated costs. Expanded results include usage by phase and timing by stage. Mark local models in `/fan-models` to exclude them from the API cost estimate.
- Repeating an identical read and result twice prompts a reminder before the existing recovery step on the third repeat.

## [0.3.0]

- Choose a final patch reviewer independently of the orchestrator that plans work and prepares stage handoffs.
- Configure a worker escalation model for retries or complex assignments. Explicit category overrides keep their assigned model. Run details show model switches and their reasons.
- Patch corrections distinguish missing and ambiguous replacement text and include a file excerpt. Repeated anchor failures can route to the escalation model.

## [0.2.0]

- `/fan` can organize work into ordered stages and pass findings and a checked diff to the next workers. The live dashboard shows the active stage, queued assignments, and waiting dependencies. Expanded run details retain each handoff.
- Implementation requests produce a reviewed patch preview. Use `/fan-apply` to apply it. Workers can submit edits through a structured proposal tool. The parent checks file ownership, conflicting edits, and stale snapshots, and can send corrections to the responsible author.
- Model overrides now follow task categories such as code, tests, and docs. Unassigned categories use the worker default.
- A final reviewer caught in a repeated-read loop retries with the checked diff and file tools disabled. If the check remains unfinished, the orchestrator receives it for final review.

## [0.1.0]

- Run concurrent read-only investigations with configurable team size, model assignments, and parallelism.
- Follow worker activity, context usage, timings, and recovery in the Pi terminal. Finish early with the evidence already collected.
- Keep settings across sessions and inspect worker details alongside the final answer.
