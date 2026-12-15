# pi-fan

Pi-fan is an extension for the Pi coding agent. Its purpose is to shorten the time to an answer when a request contains independent questions that Pi can investigate concurrently. The project takes its direction from the 9:04 chapter of [The Latency Budget – 3 Agent Patterns](https://www.youtube.com/watch?v=ggIiousIwMo&t=544s).

## Fan-out workflow

- The parent Pi session identifies independent questions and gives each worker a focused task and the context it needs.
- The extension runs those tasks concurrently, subject to a concurrency limit. Each result carries its task label so completion order cannot mix up the findings.
- The parent uses the results to answer the original request. If a worker fails, the parent can still use the successful findings and identify the gap.

For a first end-to-end example, ask Pi what would need to change to add a CLI option. One worker traces argument parsing, another finds relevant tests, and a third checks the user documentation. The parent combines their file references into one implementation plan.

## Implementation starting point

Consult [Pi’s upstream subagent example](https://github.com/earendil-works/pi/tree/main/packages/coding-agent/examples/extensions/subagent) for its parallel task interface and isolated worker contexts. To evaluate the latency goal, run the same independent tasks sequentially and concurrently with the same model, compare elapsed time through the final answer, and check that both answers cover each task.
