# pi-fan — parallel subagents for the Pi coding agent

pi-fan is a Pi coding agent extension for parallel, read-only codebase research with local or hosted language models. Ask [Pi](https://pi.dev) a question that spans several parts of a project. The orchestrator divides it into read-only investigations, dispatches workers, and combines their findings into one answer. Each worker has a fresh conversation and sees its assignment, the request, and the built-in read-only tools enabled in the parent session. Your Pi chat history, skills, and MCP tools stay out of worker prompts.

![Pi dashboard showing the CLI investigation complete, tests and documentation running, and packaging queued](docs/images/fan-dashboard.png)

*Four assignments, two parallel slots. Tests and documentation are running. Packaging starts as soon as either slot opens. Captured in Pi using a simulated model provider.*

## Install

Requires Node.js 22.19 or later and a configured Pi model. Tested with Pi 1.10.0. Install the public npm package with Pi.

```sh
pi install npm:@pdalinis/pi-fan
```

To install the tagged GitHub release, run `pi install git:github.com/pdalinis/pi-fan@v0.1.0`. To try a local checkout, run `pi -e ./index.js` from its root. Use `/reload` in an existing Pi session after installing or updating.

## Try it

```text
/fan-workers 4
/fan-parallel 2
/fan Where would we add a CLI option, document it, and test it?
```

Two workers start immediately. Each free slot takes the next queued assignment. Use a self-contained request so workers have the background they need.

| Command | Purpose |
| --- | --- |
| `/fan <request>` | Launch an investigation. |
| `/fan-models` | Choose an orchestrator, a default worker model, and optional overrides for numbered workers. Both roles initially inherit the current Pi model. |
| `/fan-workers [auto or count]` | Show or set the total team size. The default is `auto`. A fixed count of one skips the planning call. |
| `/fan-parallel [count]` | Show or set the maximum simultaneous workers. The default is three. |
| `/fd` | Toggle the detailed live dashboard and remember the view. |
| `/fan-finish` | Stop active investigations, skip queued assignments, and summarize available findings. |

The dashboard shows the request, current tool activity, queue, and completed assignments. When it closes, the answer stays in the conversation. Use Pi’s expand-output key (Ctrl+O by default) for per-worker assignments, models, token counts, queue time, time to first output, tool time, and recovery details.

## How fan-out works

```mermaid
flowchart LR
    Q["Your question"] --> P["Orchestrator plans assignments"]
    P --> W1["Trace the CLI"]
    P --> W2["Find relevant tests"]
    P --> W3["Check the docs"]
    W1 --> R["Orchestrator reviews findings"]
    W2 --> R
    W3 --> R
    R --> A["One answer in Pi"]
```

Each branch is an independent assignment. The parallel limit controls how many branches run at once. If the review identifies missing evidence, the orchestrator can send a focused follow-up to the worker responsible.

## Models and context

Workers share the project directory. Each configured model provider receives the request and any project content its worker reads. Select local provider models with `/fan-models` to run inference locally.

The planner sees the worker slots’ models, context windows, output limits, and tools. Worker rows distinguish cumulative tokens from the most recent prompt size. Estimates are labeled. At an estimated 80% of capacity, pi-fan shortens text tool history, prioritizing recent excerpts. A smaller context limit reported by a provider during overflow recovery informs later planning until the extension reloads.

After a worker failure, the orchestrator can revise the assignment and restart it. Temporary provider errors retry after two seconds. Repeated identical tool calls across three consecutive turns trigger a strategy change. During synthesis, the orchestrator can request a focused follow-up for missing evidence. Each worker has one shared retry or follow-up allowance. The answer can include partial findings and names unfinished assignments when you finish early.

Settings are shared across projects using the same Pi profile. By default they live in `~/.pi/agent/pi-fan/settings.sqlite`. On upgrade, pi-fan imports settings from the current session branch if the profile has no saved preferences.

## Development

From a checkout with Pi 1.10.0, Node.js, npm, and Python 3.10 or later on your PATH, run `npm test`. The integration test packs the extension, installs it into a temporary Pi profile, and runs a fan-out against a loopback model fixture. It needs no provider credentials.

Inspired by the fan-out chapter of [The Latency Budget – 3 Agent Patterns](https://www.youtube.com/watch?v=ggIiousIwMo&t=544s). Released under the [MIT License](LICENSE).
