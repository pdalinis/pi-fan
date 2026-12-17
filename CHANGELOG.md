# Changelog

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
