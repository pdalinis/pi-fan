# pi-fan — parallel research and reviewed patches for Pi

[![npm version](https://img.shields.io/npm/v/@pdalinis/pi-fan)](https://www.npmjs.com/package/@pdalinis/pi-fan)
[![Test Pi package](https://github.com/pdalinis/pi-fan/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/pdalinis/pi-fan/actions/workflows/test.yml)
[![MIT license](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

Ask Pi one question with `/fan`. Independent workers can trace the code, check tests and read documentation in parallel. Pi combines their findings into one answer. For implementation requests, you get a reviewed diff to inspect before applying it.

**1.70× median speedup** with three parallel slots versus one across [24 pairs of research runs](https://github.com/pdalinis/pi-fan/blob/v0.5.0/docs/benchmarks/portable.md#parallel-research-through-the-final-answer). Three slots finished faster in 21 comparisons. Answer coverage fell from 65/72 to 59/72 correct lines, mostly in the all-Nano runs. The tests used three small synthetic projects.

## Quick start

You need Node.js 22.19 or later and Pi with a configured model. Tested with Pi 1.10.0.

```sh
pi install npm:@pdalinis/pi-fan
```

In an existing Pi session, run `/reload`. Then try this from your project.

```text
/fan Where would we add a CLI option, document it, and test it?
```

By default, Pi chooses the number of assignments, runs up to three workers at once and uses your current model. Worker sharing is off. Open `/fd` during a run to see progress.

<details>
<summary>Install from GitHub or a local checkout</summary>

```sh
pi install git:github.com/pdalinis/pi-fan@v0.11.0
```

For a pinned GitHub installation, run the install command above to change versions. For an unpinned npm installation, run `pi update npm:@pdalinis/pi-fan`. Run `/reload` in an existing session.

To load a local checkout, run `pi --no-extensions -e ./index.js` from its root.

</details>

## What's new in v0.11.0

[Process records from CSV or JSONL](#process-records-from-csv-or-jsonl). Preview the work before sending records to a model.

```text
/fan --batch --input customers.csv --key customer_id --column note --chunk-size auto --resume customers --dry-run Extract renewal_date from the note. Use null when absent.
```

Remove `--dry-run` and add `--output previous.jsonl` to save the results. After editing or reordering the file, use `--compare previous.jsonl --changes-only --output changes.jsonl` to export changes. The checkpoint reuses unchanged records.

The default sends one record per request. Group records only when they can safely share a model context. In the [record benchmarks](https://github.com/pdalinis/pi-fan/blob/v0.11.0/docs/benchmarks/record-batches.md), larger groups sped up uniform shipping data but sometimes mixed up event notices.

[Request a second opinion](#request-a-second-opinion) on selected rows, a sample or every successful answer. Review is opt-in. Suggestions preserve the original data unless you add `--accept-corrections`. You can also [check for conflicting records](#find-conflicting-records) and [reuse a profile](#reuse-a-batch-profile).

[Release notes](https://github.com/pdalinis/pi-fan/releases/tag/v0.11.0) · [Review benchmarks](https://github.com/pdalinis/pi-fan/blob/v0.11.0/docs/benchmarks/batch-review.md) · [Call limits](https://github.com/pdalinis/pi-fan/blob/v0.11.0/docs/benchmarks/batch-limits.md) · [Verification and export](https://github.com/pdalinis/pi-fan/blob/v0.11.0/docs/benchmarks/verification-export.md)

## Choosing models

Pi-fan works with any compatible Pi model. Use `/fan-models` to choose the orchestrator, worker default and final patch reviewer independently. These tested combinations are starting points.

| Goal | Orchestrator | Workers | What we observed |
|---|---|---|---|
| Lower cost | Sonnet 5 | GPT-5.4 Nano | All 18 answers correct at about half the estimated cost of all-Sonnet. |
| Lower latency | Opus 5.5 | Sonnet 5 | 12-second median. Two of six responses added extra commentary. |
| Local inference | MiniCPM5 15B Q5 | MiniCPM5 15B Q5 | Tested locally. Check [provider settings](#context-and-provider-access) to keep every role local. |

The hosted comparisons used three parallel slots and six runs per pairing. See [research results](https://github.com/pdalinis/pi-fan/blob/v0.5.0/docs/benchmarks/portable.md), [MiniCPM review tests](https://github.com/pdalinis/pi-fan/blob/v0.5.0/docs/benchmarks/minicpm-review.md) and [review with proposed files](https://github.com/pdalinis/pi-fan/blob/v0.5.0/docs/benchmarks/review-context.md) for methods and limitations.

![Detailed Pi dashboard at stage 2 of 3. CLI and help and CLI tests are active, the README worker is queued, and Verify is waiting for Implement.](docs/images/fan-dashboard.png)

*Captured in Pi with a simulated provider and two parallel slots. The README worker can start as soon as a slot opens. The review worker waits for the whole implementation stage and receives its checked diff.*

## Commands

| Command | Purpose |
| --- | --- |
| `/fan <request>` | Ask a question for findings, or request an implementation for a reviewed diff. |
| `/fan --batch [shared instructions] --task <first> --task <second>` | Run independent read-only assignments and return labeled answers directly. |
| `/fan-clear <name>` | Clear one [saved batch](#resume-or-update-a-batch) in this project. |
| `/fan-sharing [auto\|always\|never]` | Show or save the worker sharing preference for this Pi profile. |
| `/fan --no-share <request>` | Disable worker sharing for this run. |
| `/fan --share <request>` | Let workers in the same stage share assignments and short findings for this run. |
| `/fan --review-source <request>` | Include the proposed contents of small changed files in final patch review for this run. |
| `/fan-models` | Choose models for planning, workers, escalation, and final patch review. Override worker models by task category. |
| `/fan-workers [auto or count]` | Show or set the total team size. The default is `auto`. In auto mode the orchestrator chooses the number of assignments. |
| `/fan-parallel [count]` | Show or set the maximum simultaneous workers. The default is three. |
| `/fd` | Toggle the detailed live dashboard and remember the view. |
| `/fan-apply` | Apply the latest reviewed diff on the current session branch. |
| `/fan-finish` | Stop active investigations, skip queued assignments, and summarize available findings. |

The dashboard shows the request, current tool activity, queue, and completed assignments. When it closes, the answer stays in the conversation. Use Pi’s expand-output key (Ctrl+O by default) for per-worker assignments, models, token counts, queue time, time to first output, tool time, and recovery details.

### Run independent tasks directly

Use `--batch` when you already know how to divide the work and want a separate answer for each assignment.

```text
/fan --batch Cite the policy and the signed agreement for each answer. --task What is the delivery deadline for the East region? --task What is the delivery deadline for the West region?
```

Put common instructions before the first `--task`. Each standalone `--task` starts a new assignment. When using `--task`, supply at least two nonempty assignments. You can also use [`--each`](#one-task-per-file-and-json-output) with one or more matching files or [`--input`](#process-records-from-csv-or-jsonl) for a dataset. Pi assigns one research worker per task, regardless of `/fan-workers`. Each worker receives its task first, followed by the common instructions. The `/fan-parallel` limit still applies. Workers use the research model override if configured, then the worker default or current Pi model.

If a filename search fails, the worker gets a reminder to check a known path directly or list its directory before reporting a file missing.

Answers appear in the order you supplied, with failures marked alongside completed work. `/fan-finish` returns what is ready. There are no orchestrator calls for planning, failure diagnosis, follow-ups or final review. A worker may retry a transient provider error. Use ordinary `/fan` for dependencies, conflicting evidence, a combined recommendation or patches. Batch mode cannot use `--review-source`.

Sharing follows your saved preference unless you use `--files-only`. Auto stays off because there is no planner. Use `--share` to expose peer assignments and short notes, or `--no-share` to keep assignments separate. Put these flags before the common instructions.

#### Give a worker small source files

When you know the exact files, use `--file` to send their text with the first model call. Put shared files before the common instructions. Put a task's own files immediately after its `--task`, before the question. Repeat `--file` for multiple files.

```text
/fan --batch --file "service rules.md" Cite both files. --task --file North.csv Find the earliest active North train. --task --file South.csv Find the earliest active South train.
```

The North worker starts with the rules and North.csv. The South worker starts with the same rules and South.csv. The workers can still use their enabled read-only tools to look up additional evidence.

- Each worker can receive up to **16 KiB** of attached UTF-8 text, including shared files. Use paths relative to the project directory. Quote paths with spaces. Symlinks, parent traversal, absolute paths, `.git` entries and binary files are rejected.
- The read tool must be enabled. A missing or invalid attachment fails that assignment before model inference. Other assignments can finish. For optional evidence that might be missing, mention it in the question instead of attaching it.
- File contents go to the assigned model provider. Only attach files that provider may see. Pi-fan reuses the first snapshot of each attached path for the run. It keeps the contents out of the assignment metadata and board roster. Workers can still quote evidence in their replies or notes.

#### One task per file and JSON output

```text
/fan --batch --each "invoices/*.md" --format json Extract vendor and invoice_id as strings and amount_cents as an integer.
```

Use `--each` instead of `--task` for one assignment per file. Give a literal directory and a case-sensitive suffix pattern such as `*.md` or `reports/*.csv`. Matching stays in one directory and skips hidden entries, subdirectories and symlinks. Zero matches or more than 50 stop the run before inference. Files run in filename order subject to `/fan-parallel`. Each match goes to the configured worker provider, so check the directory before running. The same attachment limits apply. Use `--file rules.md` for shared evidence from a separate file outside the match set.

Place `--format json` before the instructions with either batch style. Pi returns a JSON array in the `fan-answer` message content. Each entry has a one-based `task`, `inputs`, `data` and `error`. File-driven entries also include `file`. Workers must return an object. Invalid answers and failed assignments have null data and an error string. Check field names, types and values before using the results. Pi's terminal still displays the run summary.

#### Limit workers to attached files

When each assignment has all its evidence up front, add `--files-only` before the instructions.

```text
/fan --batch --files-only --each "receipts/*.txt" --format json Extract vendor and receipt_id as strings. Use null for missing or disputed values.
```

Pi must have the read tool enabled to load attachments. Pi-fan gives each worker its instructions and attached text without lookup tools or the team board. This overrides saved sharing for one run. Explicit `--share` is incompatible. For a list of `--task` assignments, every task needs a shared or individual file. Workers still send attachments to their configured provider and can produce unsupported answers. Leave this option out if they need to check other files.

#### Process records from CSV or JSONL

Use `--input` when each row answers the same question. For a file with `customer_id` and `note` columns, preview the work, then save a full result.

```text
/fan --batch --input customers.csv --key customer_id --column note --chunk-size 5 --resume customers --dry-run Extract the renewal date from the note as renewal_date. Use null when absent.
/fan --batch --input customers.csv --key customer_id --column note --chunk-size 5 --resume customers --output previous.jsonl Extract the renewal date from the note as renewal_date. Use null when absent.
```

After updating the file, run the same instructions with the checkpoint and the previous export.

```text
/fan --batch --input customers.csv --key customer_id --column note --chunk-size 5 --resume customers --compare previous.jsonl --changes-only --output changes.jsonl Extract the renewal date from the note as renewal_date. Use null when absent.
```

- **Input.** Choose one project-relative UTF-8 file up to 16 MiB with 1–5,000 records. Each record may use up to 16 KiB as compact JSON. CSV needs distinct nonblank headers and consistent column counts. Quoted commas, escaped quotes and multiline fields work. CSV values stay strings. JSONL needs one object per nonblank line. Quote long numeric identifiers to preserve precision.
- **Fields.** By default the entire record goes to the model. Repeat `--column` to select specific top-level fields by exact name. All rows must have those fields. The examples send only `note` for extraction and review. The customer ID stays in the local result and export. Include it as a column too if the task needs it. Editing excluded fields leaves saved results reusable when the key stays the same.
- **Privacy.** Each request contains one record by default. `--chunk-size 2` through `25` lets multiple records share one model context. Only group records that can safely be seen together. `auto` groups up to ten using record length and model limits. These are upper bounds and a single long record may still exceed a small model's context. Input mode implies `--files-only` and JSON output. Lookup tools and sharing are off. Use it separately from `--task`, `--each` and `--file`.
- **Identity.** Results follow input order. `key` defaults to the one-based row number as text. Set `--key` to a unique top-level string or safe integer field to keep matches across reordering. Numeric 1 and string "1" count as the same key. With `--resume`, pi-fan reuses successful records even if you change chunk size or edit a neighbor. Use `--refresh 0012` to redo that key. Use a fresh checkpoint when comparing chunk sizes.
- **Calls.** Preview the pending chunks with `--dry-run`. The initial budget reserves one call per chunk. `--retry-model same` retries missing or invalid rows together once. An unreadable reply or unknown ID can invalidate the whole chunk. Validation and optional reviews use each row's own source. Reviews cost one call per selected uncached row. Usage for a shared call appears on its first record. Use the model totals for accounting.
- **Comparison.** Supply a full pi-fan JSONL export with the same key field. Pi-fan compares returned `data` by key locally. Editing an input can yield an unchanged result. Full output labels each row `added`, `changed`, `unchanged` or `failed` and appends `removed` keys with null data. Omit `--changes-only` to save the next full baseline. A changes-only export retains conflicts and unresolved reviews, marks JSONL rows with `partial: true` and cannot serve as a baseline. No changes produce an empty JSONL file or a CSV header. Comparison alone does not reuse work.

#### Resume or update a batch

Add `--resume` and a name to a `--files-only` batch. Run the same command after interruption or after editing files.

```text
/fan --batch --files-only --resume receipts --each "receipts/*.txt" --format json Extract vendor and receipt_id as strings.
```

Each successful answer is saved immediately. Pi-fan checks current file access and contents before reuse. A matching answer requires no model call. The summary shows the number reused and the JSON array keeps its usual shape and order. Missing, failed and unfinished assignments have no new saved answer. An in-flight request may already have incurred a charge when interrupted.

- New, renamed or edited files run again. Removed files disappear from the results. Shared file changes affect all assignments that receive them. The worker instructions, schema, resolved model configuration and retry choice also participate in matching. Returning to a previous combination can reuse its answer.
- Use `--refresh "receipts/april.txt"` before the instructions to discard the matching saved answer and rerun that file. With explicit `--task` assignments use a one-based task number such as `--refresh 2`. Repeat the option for multiple targets. Leave it out on the next run. Review results before relying on them. A saved answer may be factually wrong, and a provider may change behind an unchanged model ID.
- Use `/fan-clear receipts` to delete all saved versions for that name in the current project. Names are case-sensitive, start with a letter or digit and allow up to 64 ASCII letters, digits, underscores and hyphens. Stop other sessions using the same checkpoint first.
- **Storage is opt-in.** Answers can include sensitive material. They persist unencrypted in `~/.pi/agent/pi-fan/checkpoints/batches.sqlite` by default, scoped to the Pi profile, real project directory and name. The database stores hashes of requests and the answers, which may quote attachments. Clearing a checkpoint leaves Pi conversation history intact. Batches without `--resume` skip this storage.

Attached-file and record batches support resume. Workers with lookup tools or a shared board can see changes outside these inputs.

#### Preview a batch and limit model calls

Check which files would go to workers before running an attached-file batch.

```text
/fan --batch --files-only --resume receipts --each "receipts/*.txt" --format json --dry-run Extract vendor and receipt_id as strings.
/fan --batch --files-only --resume receipts --each "receipts/*.txt" --format json --max-calls 10 Extract vendor and receipt_id as strings.
/fan --batch --files-only --resume receipts --each "receipts/*.txt" --output receipts.csv --max-calls 0 Extract vendor and receipt_id as strings.
```

The first command returns a JSON plan with one action per assignment. `run` needs a model, `reuse` has a matching saved answer, `refresh` requests a replacement and `error` identifies an input problem. The plan shows filenames, model IDs and the number of initial calls. It omits attachment text and saved answers. Pi-fan makes no model calls, leaves checkpoints untouched and skips writing the export. Normal validation still applies, including output permissions and overwrite checks.

The second command allows ten calls. Pi-fan checks the files and saved answers again at execution time. If an input fails or the initial calls exceed the limit, Pi-fan returns a plan with `blocked: true` before starting any workers. This also preserves any existing export and answers selected for refresh. The third command uses a zero limit to export only when every answer is reusable.

Both flags require `--files-only`. Use a nonnegative whole number for `--max-calls`. Each new assignment gets one reserved call. With `--input`, each pending chunk gets one. Retries compete for the remaining calls in execution order. A row that needs a retry when none remain reports an error. The cap counts Pi-fan requests to the model registry, including calls that fail. Provider-internal retries, token usage and charges are outside this limit. Leave both flags off to retain ordinary partial processing.

For automation, check `details.preview` before reading the result array. A preview or blocked command returns a JSON object. A completed capped run includes `details.budget` with `limit`, `initialCalls` and `used`.

#### Validate structured answers and retry individual failures

Save a project-relative schema, such as `schemas/receipt.json`, to check each worker's answer before returning it.

```json
{
  "type": "object",
  "properties": {
    "receipt_id": { "type": ["string", "null"] },
    "amount_cents": { "type": ["integer", "null"] },
    "paid": { "type": ["boolean", "null"] }
  },
  "required": ["receipt_id", "amount_cents", "paid"],
  "additionalProperties": false
}
```

```text
/fan --batch --files-only --each "receipts/*.txt" --schema schemas/receipt.json --retry-model same Extract receipt_id, amount_cents and paid. Preserve leading zeros. Use null when unknown.
```

`--schema` implies `--format json`. Put these options before the shared instructions. Pi-fan checks the worker's object locally. A mismatch gives that assignment null data and an error. The rest of the batch can finish. The schema goes to the worker provider as part of its instructions. It requires the read tool and a separate UTF-8 file of at most 16 KiB, subject to the same path restrictions as attachments. Keep it outside the set matched by `--each`.

The supported JSON Schema subset requires an object root. Every rule needs a `type`. Nested rules accept a type or a list of types, including `null`. Object rules require `properties` and allow `required` and boolean `additionalProperties`. Array rules require `items`. Pi-fan also supports inclusive `minimum` and `maximum` for numbers, `minLength` and `maxLength` in Unicode code points for strings, and `minItems` and `maxItems` for arrays. Scalar types are string, boolean, number, integer and null. Use `enum` for literal scalar choices. Rules can nest eight levels below the root. Unsupported keywords, including references and patterns, stop the batch before dispatch. A valid object can still contain wrong facts.

Use `--retry-model same` to give a failed assignment one fresh attempt on the same worker model. For a different model, replace `same` with an available `provider/model` ID. This sends the original assignment, attachments, schema and corrective guidance to that provider. The retry uses the same tool and sharing settings. The previous answer is omitted. Use only providers allowed to see that material.

This option works with `--format json` or `--schema`. It covers empty, truncated and malformed JSON responses and schema mismatches. It shares the single retry allowance with temporary provider errors, which retry the original provider. A missing input file never triggers a model retry. Successful assignments keep their answers. Inspect worker details for retry and model information. Without the option, format failures incur no extra calls.

#### Check facts and export results

For receipts where the ID must appear in the original text and the amount must be nonnegative, save these rules as `schemas/checks.json`.

```json
{
  "fields": {
    "receipt_id": { "source": true },
    "amount_cents": { "minimum": 0 }
  }
}
```

```text
/fan --batch --files-only --each "receipts/*.txt" --schema schemas/receipt.json --verify schemas/checks.json --resume receipts --retry-model same --output receipts.jsonl Extract receipt_id, amount_cents and paid. Preserve leading zeros. Use null when unknown.
```

`--verify` and `--output` each imply JSON and work independently, with or without a schema. A failed check gives the row null data and an error. Add `--retry-model same` or a provider/model to give that assignment one chance to correct it. Changing the checks changes the checkpoint match. Changing only the output path lets you export the same saved results to CSV with no additional calls.

Rules are a project-relative UTF-8 JSON file up to 16 KiB. They require the read tool. Keep the file separate from attachments. Pi-fan runs the checks locally. A retry can disclose the failed check, including field names and bounds. Use `--files-only` to disable worker lookups.

- Referenced fields must be present at the top level. Field checks reject null by default. For nullable extractions, use a rule such as `"room": {"source": true, "allowNull": true}`. This accepts explicit null when permitted by the schema. It still rejects an absent field. Other checks such as sums and uniqueness still require values.
- In `fields`, use inclusive numeric `minimum` and `maximum`, a scalar `enum`, or `"nonempty": true` to reject blank text and empty arrays or objects. Zero and false count as values.
- `"source": true` requires a nonblank, case-sensitive substring of the current file with `--each`, or of an attachment with `--task`. With `--input`, only scalar values within the current record and selected columns count as evidence. A superseded ID can still match. Review the selected facts.
- For a schema with separate amounts, add `"sums": [{"fields":["net","tax"],"total":"gross"}]` to check exact safe integer sums, such as cents. Use `"compare": [{"left":"tax","op":"<=","right":"net"}]` for numeric comparisons with `<`, `<=`, `>` or `>=`. Strict `==` and `!=` also accept strings and booleans.

Export requires Pi's active write tool. The extension saves one file after processing and keeps the results in the session even if saving fails. Choose a project-relative path in an existing directory outside the input pattern. Symlinks and input files are rejected. Use `--overwrite` to replace an existing output. An export can contain sensitive text and persists independently of checkpoints.

- `.jsonl` preserves each complete result, including failures, on its own line.
- `.csv` includes `task`, `file`, `inputs`, `error` and one `data.<field>` column per field. Inputs and nested values use JSON. Missing, null and empty values can look alike. Formula-like strings get a leading apostrophe. Import ID columns as text to retain leading zeros.

#### Request a second opinion

```text
/fan --batch --files-only --each "receipts/*.txt" --schema schemas/receipt.json --resume receipts --review uncertain --review-limit 5 Extract receipt_id, amount_cents and paid. Preserve leading zeros. Use null when unknown.
```

Review is opt-in and implies JSON. By default the reviewer uses the model that produced the row. Choose another with `--review-model provider/id`. Supplying only the reviewer selects `uncertain`. To change the primary model for this batch, use `--worker-model provider/id`. These options require `--files-only`.

| Mode | Which successful rows receive a second look |
| --- | --- |
| `--review uncertain` | Rows in conflict first, then rows with more distinct signals. Signals include nulls, blank text, empty collections and text or numbers missing verbatim from the source. |
| `--review all` | Every successful row, subject to the limits. |
| `--review sample:10` | A random 10% of successful rows, rounded up. Choose 1–100. A checkpoint name makes the sample repeatable for the same set of record keys, filenames or task numbers. |

The reviewer receives the assignment, its attachments, schema if present and proposed object. It has no lookup tools. Consider which provider may see sensitive documents. A calculated number can trigger review even when correct. A plausible but outdated identifier can escape selection.

**Review suggests changes by default.** Look for `review.status` on selected rows. A `suggested` row keeps `data` intact and puts the alternative in `review.suggested`. Other outcomes include `confirmed`, `flagged`, `failed` and `skipped`. Check the reason on unresolved rows. To apply all valid suggestions, explicitly add `--accept-corrections`. A `corrected` row keeps the previous answer in `review.original`. Replacements must preserve top-level keys and pass the same per-row checks. A reviewer can still change a correct answer to a wrong one.

- `--review-limit N` caps new review requests. The overall `--max-calls` budget covers initial requests, retries and reviews, in that order. Reviews use the remaining allowance. A zero overall cap blocks an export that needs new reviews within the review limit.
- `--resume` saves review decisions separately from worker answers. Repeating the command with `--accept-corrections --max-calls 0` can apply cached suggestions without new calls. Changing reviewers preserves the primary answers. `--refresh` clears the selected answer and its reviews. Failed reviews can be tried again.
- `--dry-run` shows the reviewer and an upper bound on new reviews. Actual selection depends on the completed answers. For fully cached primary results the plan also shows selected and reusable review counts.

#### Find conflicting records

Add cross-record checks to a `--verify` file. For example, require distinct invoice numbers and one currency per account.

```json
{
  "unique": ["invoice_id"],
  "consistent": [{"by": "account_id", "field": "currency"}]
}
```

Each listed field must hold a nonblank string, finite number or boolean. Each field in `unique` is checked separately. Comparisons respect type and case. Only successful rows participate. Every affected row gets `conflicts` with the field names and participating task numbers. Conflicts preserve the data and raise a warning. Pi-fan checks again after applying corrections. The checks run locally, including on cached rows. Reviewers see only their own assignment. CSV exports include JSON columns for `review` and `conflicts` when present.

#### Reuse a batch profile

Save defaults in a trusted project-relative UTF-8 JSON file up to 16 KiB, outside the input set. For example, save this as `receipts-job.json` alongside the schema and checks from the receipt examples.

```json
{
  "instructions": "Extract receipt_id, amount_cents and paid. Preserve leading zeros.",
  "schema": "schemas/receipt.json",
  "verify": "schemas/checks.json",
  "retryModel": "same",
  "review": "uncertain",
  "reviewLimit": 3,
  "maxCalls": 20
}
```

```text
/fan --batch --files-only --profile receipts-job.json --each "receipts/*.txt" --resume receipts --dry-run
/fan --batch --files-only --profile receipts-job.json --each "receipts/*.txt" --resume receipts --review-limit 2 --output receipts.jsonl
```

You can also specify `workerModel` and `reviewModel`. Profiles for `--input` can set `chunkSize` to a whole number from 1 to 25 or `"auto"`. Inspect profiles before use because they can select providers and supply instructions. Command-line settings and shared instructions override matching defaults. All paths resolve from the project directory. Profiles cannot select attachments, enable writes, name checkpoints or accept corrections.

### Share findings during a run

The board lives in memory for the current batch. Try `/fan --share Where would we add --jobs? Check the parser, tests and docs.` If the parser worker discovers a shared flag registry, it can point the other workers there before they spend time searching.

Workers can call `team_board` with `{}` to see assignments and status, or with `{"update":"Flags are registered in src/options.ts near line 42"}` to replace their own note. Aim for 320 characters or fewer. Pi-fan automatically cuts notes to 1,024 Unicode code points. Each peer sees the latest changed note once on its next model call, including when it starts from the queue. A roster lookup shows assignments and status without repeating notes. Workers never need to poll. A note cannot interrupt a response or reopen a finished assignment. Use stages for required dependencies.

Sharing defaults to `never`. The experimental `/fan-sharing auto` setting asks the orchestrator during planning whether shared findings could save work. It can enable sharing for independent tasks. A missing or invalid decision keeps sharing off.

Use `/fan-sharing always` to give every eligible group a board. A leading `--share` or `--no-share` overrides the saved setting for one request. Use `/fd` while workers run to see the board status.

Each stage starts fresh, as do correction and follow-up batches. Only workers in the same stage and batch share a board. Their configured providers can receive each other's assignments and notes. Sharing can add tokens and tool calls. Use `--no-share` when reviewers need to form independent judgments.

In [36 worker sharing trials](https://github.com/pdalinis/pi-fan/blob/v0.5.0/docs/benchmarks/auto-workers.md), Always and Never tied on answer coverage. Workers posted no notes, so the benefit of exchanging findings remains unmeasured.

### Read the run summary

Open `/fd` during a run to see calls, reported tokens and estimated API charges by model. The final answer keeps the summary. Expand it to see what each model spent on planning, worker assignments, retries, handoffs, review and synthesis. Each stage shows wall time, the last worker to finish so far and the assignments that queued behind occupied slots. Stage time includes its handoff or patch review. Research follow-ups after the planned stages have their own timing row.

In `/fan-models`, use **Local models for usage reporting** to mark models you host, including models behind a proxy. Their calls and tokens appear under their own model names and the API total excludes them. Estimates use Pi’s provider usage and pricing. Local hardware and electricity costs are outside the estimate.

## Propose changes

Use the same command for research and implementation. For example, `/fan Where would we add --jobs?` asks for findings. `/fan Add --jobs and update the CLI docs and tests` asks for a patch preview. Workers read existing files and submit exact replacements or new text files through a structured proposal tool. The tool returns edits to the parent for review. Workers that respond in text can also submit the same JSON format. The parent combines independent edits, checks for stale or overlapping replacements, and reviews the combined diff for consistency. When the planner knows which files need edits, each file has one author. If assignments name the same edit target, one worker receives the combined requirements and the others report relevant baseline findings. All workers can read those files for context. The parent checks every proposal for misplaced or conflicting edits before asking the affected workers to resubmit. A patch author can receive up to two corrections. Each resubmission includes the complete proposal. If the final review still requests changes after that limit, Pi displays the checked diff and outstanding issues for inspection.

Inspect the diff in Pi. Type `/fan-apply` to apply that exact preview. Git must be installed. Applying replacements requires the parent’s edit tool to be enabled, and creating files requires its write tool. The command checks the file snapshots again before applying. Run project tests after applying. A preview is held in memory on its originating branch until applied, superseded by another patch run, or reloaded. Early finish returns available findings without approving a partial patch.

## How fan-out works

```mermaid
flowchart TD
    Q["/fan Add --json to count-lines.js"] --> D["1 · Discover the CLI contract"]
    D --> H["Handoff: numeric lines field, zero for empty input"]
    subgraph S["2 · Implement · two parallel slots"]
        C["CLI and help"]
        T["CLI tests"]
        M["README example"]
    end
    H --> C
    H --> T
    H --> M
    C --> P["Parent combines edits and checks the diff"]
    T --> P
    M --> P
    P --> V["3 · Verify the proposed behavior against the diff"]
    V --> R["Final patch reviewer checks the combined diff"]
    R -->|Correction needed| F["Responsible author revises proposal"]
    F --> P2["Parent checks revised diff"]
    P2 --> R
    R -->|Approved| A["Preview in Pi"]
    A -->|You run /fan-apply| W["Update project files"]
```

The orchestrator can choose ordered stages when an assignment depends on an earlier decision or proposed change. Inside each stage, workers run in parallel. Between stages, the orchestrator combines the findings into a handoff. For patch work, the parent also checks the cumulative diff against the checkout and passes it to the next stage. Later workers can inspect proposed changes while their file tools still read the original files. If a prerequisite stage fails, downstream assignments are skipped. A final findings worker that loops while reviewing a checked diff retries from the diff and captured evidence with file tools disabled. If that review still fails, the final patch reviewer receives the unfinished check with the combined diff.

For example, try `/fan First agree on a JSON output format, then propose implementation and test changes in parallel, then inspect the combined diff for compatibility.` The compact dashboard shows the active stage and what comes next. Type `/fd` for the stage sequence, waiting dependencies, and a handoff excerpt. Expand the final answer’s worker details to read the handoffs and see workers grouped by stage.

The worker count covers the whole plan. The parallel limit controls how many branches run at once. If the review identifies missing evidence, the orchestrator can send a focused follow-up to the worker responsible.

### Optional source context for patch review

Try `/fan --review-source Add a pause method to the job queue without interrupting active jobs.` This lets the final reviewer check unchanged callers and helpers outside the diff. You can combine the flag with `--share` or `--no-share` in either order. It has no effect on research runs.

**The final review provider can receive entire proposed files, including lines outside the diff.** Use this option only when that provider may see the contents. It can add tokens on every review round. By default pi-fan sends the usual review request without adding these snapshots.

When the read tool is enabled, pi-fan builds the proposed contents in memory from the checked snapshots and edits. It includes only existing files that changed and fit in full. The total limit is 4,096 bytes of JSON, reduced for small context windows or large requests. Files that do not fit are skipped. Expand the result to see how many complete files the last review included. Approval can still miss defects. Inspect and test the patch.

## Models and context

### Context and provider access

Each worker starts a fresh conversation with the enabled built-in read-only tools. Planned workers receive the request and their assignment. Later stages also receive the handoff. Batch workers start with their own assignment and any shared instructions. Sharing can expose peer assignments and notes.

Workers share the project directory. Pi's read-only tools can access files outside it when the environment permits. Each configured model provider receives the prompts and tool results sent to its workers. If file access must be restricted, run Pi in an environment with those restrictions. For local-only inference, choose local models for the orchestrator, worker default, and any category overrides. Let the final patch reviewer inherit the orchestrator or select a local reviewer. Leave worker escalation off or select a local escalation model.

The orchestrator and worker default initially inherit the current Pi model. The planner classifies each assignment as code, docs, tests, review, research, debugging, tooling, or general. A category can occur more than once in a plan. Unassigned categories and unclassified tasks use the worker default. Numbered overrides from previous versions are ignored. The planner sees the models, context windows, output limits, and tools available to each category. Worker rows distinguish cumulative tokens from the most recent prompt size. Estimates are labeled. At an estimated 80% of capacity, pi-fan shortens text tool history, prioritizing recent excerpts. A smaller context limit reported by a provider during overflow recovery informs later planning until the extension reloads.

**Final patch reviewer** in `/fan-models` defaults to the orchestrator. Choose Sonnet for **Orchestrator** and Opus for **Final patch reviewer** to have Sonnet plan and prepare handoffs while Opus reviews the combined diff, requests corrections, and reviews the revised patch. The **review** worker category controls individual worker assignments.

`/fan-models` also offers **Worker escalation**. Leave it off for fixed model assignments. To try local-first routing, choose MiniCPM as the worker default and Sonnet as the escalation model. **Retry only** switches an unpinned worker on its existing retry after a response hits the model output limit, an identical-tool-call loop, or a patch proposal that still fails after format repair. For patch corrections, if an exact-text replacement still fails on the same file after the first correction, the second correction uses the escalation model when configured. The diagnostic distinguishes missing text from ambiguous text and includes an excerpt of the current file. The worker keeps its new model for follow-ups. Provider backoff and context-window recovery use the assigned model.

For routing at dispatch as well, set **Escalate on** to **Complex assignments and retries**. The existing planning call can give a concrete reason to start an unpinned assignment on the escalation model. Explicit category choices pin both the assignment and its retries. The detailed dashboard and expanded results show model selection and any switch. Choosing a hosted escalation model allows it to receive that worker’s assignment and recovery context.

After a worker failure, the orchestrator can revise the assignment and restart it. Temporary provider errors retry after two seconds. On the second consecutive identical read and result, the worker receives a reminder to submit its patch or report its findings, or to change the path or line range if evidence is missing. The summary counts these reminders. A third identical tool call and result still triggers recovery. During synthesis, the orchestrator can request a focused follow-up for missing evidence. Each worker has one failure retry. Research workers can also receive one follow-up for missing evidence. The orchestrator receives a bounded history of successful reads, failed paths, and excerpts. A repeated-read retry also receives the exact arguments that triggered the loop. If a research retry stalls after gathering evidence, synthesis can use those excerpts and mark the assignment partial. The answer shows the original error, correction, and retry outcome. The answer can include partial findings and names unfinished assignments when you finish early.

Settings are shared across projects using the same Pi profile. By default they live in `~/.pi/agent/pi-fan/settings.sqlite`. On upgrade, pi-fan imports settings from the current session branch if the profile has no saved preferences.

## Development

From a checkout with Pi 1.10.0, Node.js, npm, and Python 3.10 or later on your PATH, run `npm test`. The integration test packs the extension, installs it into a temporary Pi profile, and runs a fan-out against a loopback model fixture. It needs no provider credentials.

Inspired by the fan-out chapter of [The Latency Budget – 3 Agent Patterns](https://www.youtube.com/watch?v=ggIiousIwMo&t=544s). Released under the [MIT License](LICENSE).
