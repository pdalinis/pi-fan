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
pi install git:github.com/pdalinis/pi-fan@v0.6.0
```

To load a local checkout, run `pi --no-extensions -e ./index.js` from its root.

</details>

## What's new in v0.6.0

Use [`/fan --batch`](#run-independent-tasks-directly) to give workers independent read-only assignments and get separate answers in order. Add `--file` to send small text files directly to the worker provider.

```text
/fan --batch --file policy.md Cite both files. --task --file North.csv Find the first eligible North train. --task --file South.csv Find the first eligible South train.
```

In [40 matched tests with Nano and Sonnet](https://github.com/pdalinis/pi-fan/blob/v0.6.0/docs/benchmarks/batch-study.md), batches with files finished faster in 38 cases than the same parallel batches without attachments. The median speedup was **1.77×**. [Release notes](https://github.com/pdalinis/pi-fan/releases/tag/v0.6.0)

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

Put common instructions before the first `--task`. Each standalone `--task` starts a new assignment. Supply at least two nonempty assignments. Pi assigns one research worker per task, regardless of `/fan-workers`. Each worker receives its task first, followed by the common instructions. The `/fan-parallel` limit still applies. Workers use the research model override if configured, then the worker default or current Pi model.

If a filename search fails, the worker gets a reminder to check a known path directly or list its directory before reporting a file missing.

Answers appear in the order you supplied, with failures marked alongside completed work. `/fan-finish` returns what is ready. There are no orchestrator calls for planning, failure diagnosis, follow-ups or final review. A worker may retry a transient provider error. Use ordinary `/fan` for dependencies, conflicting evidence, a combined recommendation or patches. Batch mode cannot use `--review-source`.

Sharing follows your saved preference. Auto stays off because there is no planner. Use `--share` to expose peer assignments and short notes, or `--no-share` to keep assignments separate. Put these flags before the common instructions.

#### Give a worker small source files

When you know the exact files, use `--file` to send their text with the first model call. Put shared files before the common instructions. Put a task's own files immediately after its `--task`, before the question. Repeat `--file` for multiple files.

```text
/fan --batch --file "service rules.md" Cite both files. --task --file North.csv Find the earliest active North train. --task --file South.csv Find the earliest active South train.
```

The North worker starts with the rules and North.csv. The South worker starts with the same rules and South.csv. The workers can still use their enabled read-only tools to look up additional evidence.

- Each worker can receive up to **16 KiB** of attached UTF-8 text, including shared files. Use paths relative to the project directory. Quote paths with spaces. Symlinks, parent traversal, absolute paths, `.git` entries and binary files are rejected.
- The read tool must be enabled. A missing or invalid attachment fails that assignment before model inference. Other assignments can finish. For optional evidence that might be missing, mention it in the question instead of attaching it.
- File contents go to the assigned model provider. Only attach files that provider may see. Pi-fan reuses the first snapshot of each attached path for the run. It keeps the contents out of the assignment metadata and board roster. Workers can still quote evidence in their replies or notes.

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
