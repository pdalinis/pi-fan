# Passive worker coordination pilot

A temporary extension copy automatically supplied each worker with its peer's assignment and newly observed file activity on existing model requests. The [prototype](../../benchmark/passive.js) reported tool starts, including path, pattern and read range when present. It never sent file contents or results. Each peer retained up to 24 unique actions per batch, with at most six new actions displayed per request. Neither condition exposed a communication tool. The shipped extension is unchanged.

## Measurements

Two local MiniCPM5 15B Q5 workers, two parallel slots, fresh Pi profiles and the same three count-lines files in each trial. The [original eight-check rubrics](team-board.md#grading-key) and prompts were reused. Order is shown below. Each command used the same model throughout, including planning and synthesis. The planner chose assignments independently. End-to-end time starts at prompt submission and includes any retries through the final answer. Reported tokens include cache reads.

| Case | Passive | Checks | Total s | Worker stage s | Calls | Input | Output | Cached | Total tokens | Reads | Shared files |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Overlap | Yes | 4/8 | 290.59 | 189.55 | 18 | 10,996 | 8,763 | 27,664 | 47,423 | 21 | 3 |
| Overlap | No | 5/8 | 99.61 | 57.15 | 11 | 2,783 | 3,097 | 14,827 | 20,707 | 8 | 3 |
| Independent | No | 8/8 | 67.97 | 37.09 | 9 | 2,091 | 2,122 | 9,658 | 13,871 | 4 | 2 |
| Independent | Yes | 7/8 | 70.68 | 48.59 | 10 | 3,851 | 2,081 | 10,603 | 16,535 | 4 | 2 |

Shared files count distinct paths opened by both workers per run, regardless of range. This measures overlap, which can include useful verification. In the passive runs, for all five shared paths the second worker first opened the file after receiving the peer's read activity. Across both cases, the workers also shared two search targets with passive coordination versus one without. A search target combines grep or find, normalized path and pattern, ignoring other options. Both conditions duplicated two directory listings.

The passive overlap run delivered ten actions. A worker repeated the same read on three successive turns, triggering recovery. This run accounts for most of the difference. Both answers covered checks 1, 2, 7 and 8. Only the baseline connected mixed arguments to the error branch and exit 1 (check 4). Neither specified the first argument rule, exact mixed stderr or the README omission.

The passive independent run delivered six actions. It dropped the two hyphens from the stderr text (check 2). Running `node manual-test/count-lines.js --help x` returned `Unknown argument: --help` with status 1. The baseline passed all eight checks.

## Decision

Keep this prototype out of the default workflow. Workers saw the overlap in time but still needed evidence. Metadata alone did not avoid duplicated reading here. One trial per condition on a tiny project cannot establish a general slowdown or attribute the retry to coordination.

Run `python3 -B benchmark/passive.py > benchmark/passive.jsonl` from the repository root with Pi and the local model on port 8081. Run `python3 benchmark/analyze_passive.py` to summarize the [raw trace](../../benchmark/passive.jsonl). Grade the final answers manually, excluding recovery diagnostics.
