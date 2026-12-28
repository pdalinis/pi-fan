# Staged run recovery design review benchmark

Pi-fan 0.2.0, commit `05a7162`. This pilot compares a single Opus 5.5 prompt in Pi with the same prompt sent to `/fan` using an Opus 5.5 orchestrator and four Sonnet 5 workers with four parallel slots.

## Task and method

> Investigate what it would take for pi-fan to resume an interrupted staged /fan run after restarting Pi. Produce a design review only. Cover four workstreams: (1) durable state, session and branch identity; (2) stage scheduling, result ordering, retries and safe replay; (3) restoring an approved patch preview while preserving apply-time safeguards; (4) live versus restored user feedback and regression coverage. For each, separate current behavior from proposed changes and cite repository files with a symbol or line. Identify relevant existing tests, missing scenarios, and recommend a minimum first release. Keep the answer under 900 words. Do not edit files.

Each trial used its own copy of the tracked files at the same commit and a fresh Pi conversation. Both workflows had read, grep, find, and ls enabled. Trials ran sequentially in the order below. Timing begins at prompt submission and ends when Pi returns the final answer. Startup and manual grading are excluded. The filesystem and provider caches were not flushed.

Cost is the sum of Pi's per-response usage estimates at the configured LiteLLM rates. Per million tokens, the input/output/cache-read rates were $4/$20/$0.20 for Opus and $2/$10/$0.20 for Sonnet. No cache-write tokens were reported. These are proxy estimates rather than invoices.

## Measurements

| Trial | Workflow | Seconds | Model calls | Input | Output | Cache read | Opus cost | Sonnet cost | Coverage |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | direct | 36.1 | 5 | 14,215 | 3,341 | 21,801 | $0.1280 | $0.0000 | 8/12 |
| 2 | fan | 77.8 | 25 | 72,888 | 11,645 | 101,432 | $0.1405 | $0.2123 | 8/12 |
| 3 | fan | 89.1 | 30 | 75,572 | 12,682 | 137,579 | $0.1470 | $0.2319 | 7/12 |
| 4 | direct | 38.9 | 6 | 18,271 | 3,678 | 35,406 | $0.1537 | $0.0000 | 9/12 |

Direct Opus averaged 37.5 seconds and $0.141. Fan-out averaged 83.5 seconds and $0.366. The fan runs completed all four assignments and requested two and one follow-ups respectively. Even with cached reads discounted, planning, follow-ups, and synthesis used $0.141 and $0.147 of Opus per fan run.

## Quality grading

One point per item, awarded manually when the final answer explains the required behavior with a supporting repository reference in that workstream. Partial mentions earn zero. For replay, retaining completed stages and their retry/correction budgets counts as a stage-boundary design. The rubric was set before dispatch. This is a coverage score, not an exhaustive correctness review.

| Evidence check | Direct 1 | Fan 1 | Fan 2 | Direct 2 |
| --- | :---: | :---: | :---: | :---: |
| Profile SQLite holds settings rather than run checkpoints. | — | ✓ | ✓ | — |
| Branch stores a preview ID while pendingPatch payload is memory only. | ✓ | ✓ | ✓ | ✓ |
| Proposed persistence distinguishes session/branch and checkout. | ✓ | ✓ | ✓ | ✓ |
| Stage barrier plus queue/next cursor and result placement by worker index. | — | — | — | ✓ |
| Stage handoff brief and cumulative checked diff are required downstream. | — | — | — | — |
| Proposed safe replay keeps completed results and retry/follow-up budgets, avoids duplicate work. | ✓ | — | — | ✓ |
| Guard approved preview by branch ID and cwd. | ✓ | ✓ | ✓ | ✓ |
| Apply needs edit for replacements and write for creations. | — | — | — | — |
| Validate hashes and executable bits and git apply --check before applying. | ✓ | ✓ | — | ✓ |
| Live dashboard vs persisted fan-answer details. | ✓ | ✓ | ✓ | ✓ |
| Name relevant existing test(s) accurately. | ✓ | ✓ | ✓ | ✓ |
| Propose restart plus stale or cross-branch refusal tests. | ✓ | ✓ | ✓ | ✓ |

The first fan answer left the existence of the session-start handler unresolved and incorrectly claimed per-path symlinks are never checked again. The handler is registered in `index.js`, and `checkPatch` calls `snapshot`, which calls `target` and checks path components. The second fan answer said no test exercises `/fan-apply`; the RPC integration test invokes that command. Both direct answers identified that integration test but omitted the explicit mapping from replacements to the edit permission and creations to the write permission. All four recommended restoring approved previews as a first release. All exceeded the requested 900-word limit by a whitespace count of the raw Markdown (958, 1,011, 1,130, 993).

This measures one cross-cutting issue in a compact repository. It does not establish the outcome for larger codebases, different providers, or local workers.
