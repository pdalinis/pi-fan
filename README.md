# pi-fan — parallel subagents for codebase research and reviewed patches in Pi

pi-fan lets you use one `/fan` request to investigate a project or prepare a code change in Pi. The orchestrator splits the work across local or hosted models. Independent assignments run together. When the next assignment needs a decision or a diff, it waits for the previous stage’s handoff. Research ends with an answer in Pi. Implementation ends with a reviewed patch you can inspect and apply.

![Detailed Pi dashboard at stage 2 of 3. CLI and help and CLI tests are active, the README worker is queued, and Verify is waiting for Implement.](docs/images/fan-dashboard.png)

*Captured in Pi with a simulated provider and two parallel slots. The README worker can start as soon as a slot opens. The review worker waits for the whole implementation stage and receives its checked diff.*

## Install

Requires Node.js 22.19 or later and a configured Pi model. Tested with Pi 1.10.0. To install v0.5.0 from GitHub, run:

```sh
pi install git:github.com/pdalinis/pi-fan@v0.5.0
```

Install the latest npm release with this command.

```sh
pi install npm:@pdalinis/pi-fan
```

To load a local checkout, run `pi --no-extensions -e ./index.js` from its root. Use `/reload` in an existing Pi session after installing or updating.

## Try it

```text
/fan-workers 4
/fan-parallel 2
/fan Where would we add a CLI option, document it, and test it?
```

Up to two workers run at once. Each free slot takes the next queued assignment in the active stage. Use a self-contained request so workers have the background they need.

| Command | Purpose |
| --- | --- |
| `/fan <request>` | Ask a question for findings, or request an implementation for a reviewed diff. |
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

### Share findings during a run

The board lives in memory for the current batch. Try `/fan --share Where would we add --jobs? Check the parser, tests and docs.` If the parser worker discovers a shared flag registry, it can point the other workers there before they spend time searching.

Workers can call `team_board` with `{}` to see assignments and status, or with `{"update":"Flags are registered in src/options.ts near line 42"}` to replace their own note. Aim for 320 characters or fewer. Pi-fan automatically cuts notes to 1,024 Unicode code points. Each peer sees the latest changed note once on its next model call, including when it starts from the queue. A roster lookup shows assignments and status without repeating notes. Workers never need to poll. A note cannot interrupt a response or reopen a finished assignment. Use stages for required dependencies.

Sharing defaults to `never`. The experimental `/fan-sharing auto` setting asks the orchestrator during planning whether shared findings could save work. It can enable sharing for independent tasks. A missing or invalid decision keeps sharing off.

Use `/fan-sharing always` to give every eligible group a board. A leading `--share` or `--no-share` overrides the saved setting for one request. Use `/fd` while workers run to see the board status.

Each stage starts fresh, as do correction and follow-up batches. Only workers in the same stage and batch share a board. Their configured providers can receive each other's assignments and notes. Sharing can add tokens and tool calls. Use `--no-share` when reviewers need to form independent judgments.

### Sharing benchmarks

Across 36 runs on two small CLI research tasks, Never and Always tied on answer coverage. Auto covered fewer facts on both models. The board was available in 21 runs. Workers checked it 15 times and posted no findings, so these results cannot establish the benefit of exchanging notes.

| Model | Never | Always | Auto |
|---|---:|---:|---:|
| MiniCPM5 15B Q5 | 42/48 | 42/48 | 37/48 |
| Sonnet 5 | 41/48 | 41/48 | 39/48 |

Each score counts correct facts across six answers. The [benchmark reports and reproducible scripts](https://github.com/pdalinis/pi-fan/tree/v0.5.0/benchmark) include time, calls, token use and separate experiments with automatic delivery.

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

### Choosing models

Use `/fan-models` to choose the orchestrator, worker default and final patch reviewer independently. For a starting point with hosted models, try Sonnet 5 as orchestrator and GPT-5.4 Nano as the worker default. In six small three-worker research trials this pairing answered all 18 questions correctly at about half the estimated cost of using Sonnet for both roles. For lower latency, try Opus 5.5 with Sonnet 5 workers. That pairing had a 12-second median in a separate round and sometimes added extra commentary. For local-only work, configure every role locally. MiniCPM is one tested option.

These results depend on the tasks and providers. See the [research comparisons](https://github.com/pdalinis/pi-fan/blob/v0.5.0/docs/benchmarks/portable.md), [MiniCPM review tests](https://github.com/pdalinis/pi-fan/blob/v0.5.0/docs/benchmarks/minicpm-review.md) and [review with proposed files](https://github.com/pdalinis/pi-fan/blob/v0.5.0/docs/benchmarks/review-context.md) for methods and limitations.

### Context and provider access

Each worker starts a fresh conversation with its assignment, the request, and the enabled built-in read-only tools. Later stages also receive the handoff. Workers share the project directory. Each configured model provider receives the request and any project content its worker reads. For local-only inference, choose local models for the orchestrator, worker default, and any category overrides. Let the final patch reviewer inherit the orchestrator or select a local reviewer. Leave worker escalation off or select a local escalation model.

The orchestrator and worker default initially inherit the current Pi model. The planner classifies each assignment as code, docs, tests, review, research, debugging, tooling, or general. A category can occur more than once in a plan. Unassigned categories and unclassified tasks use the worker default. Numbered overrides from previous versions are ignored. The planner sees the models, context windows, output limits, and tools available to each category. Worker rows distinguish cumulative tokens from the most recent prompt size. Estimates are labeled. At an estimated 80% of capacity, pi-fan shortens text tool history, prioritizing recent excerpts. A smaller context limit reported by a provider during overflow recovery informs later planning until the extension reloads.

**Final patch reviewer** in `/fan-models` defaults to the orchestrator. Choose Sonnet for **Orchestrator** and Opus for **Final patch reviewer** to have Sonnet plan and prepare handoffs while Opus reviews the combined diff, requests corrections, and reviews the revised patch. The **review** worker category controls individual worker assignments.

`/fan-models` also offers **Worker escalation**. Leave it off for fixed model assignments. To try local-first routing, choose MiniCPM as the worker default and Sonnet as the escalation model. **Retry only** switches an unpinned worker on its existing retry after a response hits the model output limit, an identical-tool-call loop, or a patch proposal that still fails after format repair. For patch corrections, if an exact-text replacement still fails on the same file after the first correction, the second correction uses the escalation model when configured. The diagnostic distinguishes missing text from ambiguous text and includes an excerpt of the current file. The worker keeps its new model for follow-ups. Provider backoff and context-window recovery use the assigned model.

For routing at dispatch as well, set **Escalate on** to **Complex assignments and retries**. The existing planning call can give a concrete reason to start an unpinned assignment on the escalation model. Explicit category choices pin both the assignment and its retries. The detailed dashboard and expanded results show model selection and any switch. Choosing a hosted escalation model allows it to receive that worker’s assignment and recovery context.

After a worker failure, the orchestrator can revise the assignment and restart it. Temporary provider errors retry after two seconds. On the second consecutive identical read and result, the worker receives a reminder to submit its patch or report its findings, or to change the path or line range if evidence is missing. The summary counts these reminders. A third identical tool call and result still triggers recovery. During synthesis, the orchestrator can request a focused follow-up for missing evidence. Each worker has one failure retry. Research workers can also receive one follow-up for missing evidence. The orchestrator receives a bounded history of successful reads, failed paths, and excerpts. A repeated-read retry also receives the exact arguments that triggered the loop. If a research retry stalls after gathering evidence, synthesis can use those excerpts and mark the assignment partial. The answer shows the original error, correction, and retry outcome. The answer can include partial findings and names unfinished assignments when you finish early.

Settings are shared across projects using the same Pi profile. By default they live in `~/.pi/agent/pi-fan/settings.sqlite`. On upgrade, pi-fan imports settings from the current session branch if the profile has no saved preferences.

## Development

From a checkout with Pi 1.10.0, Node.js, npm, and Python 3.10 or later on your PATH, run `npm test`. The integration test packs the extension, installs it into a temporary Pi profile, and runs a fan-out against a loopback model fixture. It needs no provider credentials.

Inspired by the fan-out chapter of [The Latency Budget – 3 Agent Patterns](https://www.youtube.com/watch?v=ggIiousIwMo&t=544s). Released under the [MIT License](LICENSE).
