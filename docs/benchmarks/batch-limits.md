# Batch previews and call limits

We ran 22 commands across GPT-5.4 Nano and Claude Sonnet 5 on eight synthetic shipment records. Each worker extracted a tag, a quantity and a boolean. Each command ran in a fresh Pi RPC process, with a shared project and profile per model. All execution runs used `--files-only`, a schema, `--retry-model same`, a named checkpoint, a JSONL export and an explicit call cap.

## Did the preview match the work?

Both models produced the same counts. The harness compared checkpoint and output bytes before and after every preview and blocked command. Neither changed. Every completed export matched the in-session answer in file order.

| Operation per model | Initial calls required | Limit | Actual calls |
| --- | ---: | ---: | ---: |
| Preview eight new files | 8 | 8 | 0 |
| Attempt with insufficient allowance | 8 | 7 | 0 |
| Three slots, new checkpoint | 8 | 8 | 8 |
| One slot, separate checkpoint | 8 | 8 | 8 |
| Export saved rows | 0 | 0 | 0 |
| Preview one forced refresh | 1 | 0 | 0 |
| Export again without refresh | 0 | 0 | 0 |
| Preview two edits | 2 | 2 | 0 |
| Try exporting after edits | 2 | 0 | 0 |
| Process the edits | 2 | 2 | 2 |
| Export the updated results | 0 | 0 | 0 |

No live response required a retry. Separate package tests used a fixture provider to trigger invalid JSON and schema failures. They checked that a limited retry allowance preserves a first request for every queued task, and that a later run can reuse successes and retry just the failed task.

## Timing and accuracy

| Model | Slots | Exact rows | Seconds | Reported tokens | Estimated USD |
| --- | ---: | ---: | ---: | ---: | ---: |
| Nano | 1 | 8/8 | 5.992 | 2,389 | 0.00100 |
| Nano | 3 | 8/8 | 2.783 | 2,448 | 0.00107 |
| Sonnet | 1 | 8/8 | 6.085 | 1,188 | 0.00385 |
| Sonnet | 3 | 8/8 | 5.826 | 1,200 | 0.00397 |

Each pair used identical files and model settings. Nano ran the parallel condition first and Sonnet ran the serial condition first. Elapsed time covers command dispatch through answer and export, excluding startup and subsequent message retrieval. One pair per model gives little evidence about typical speed. With two edited files, Nano finished in 1.655 seconds and Sonnet in 1.411 seconds. All returned rows matched the typed reference answers, including the unchanged rows reused from earlier runs.

## Reproduce

Replay the [archived results](../../benchmark/batch_limits.jsonl) offline with `python3 -B -m unittest discover -s benchmark -p test_batch_limits.py`. To repeat the paid measurements with the providers configured for the resume study, run `python3 -B benchmark/batch_limits.py` from the project root. The script writes JSON lines to standard output.
