# Automatic file evidence pilot

The [prototype](../../benchmark/evidence.js) runs only in temporary copies of the extension. It takes the first successful text read of each of up to three paths in a batch and delivers up to 1,600 characters per path on a peer's next model request. The payload includes path, offset, requested limit and a clipping flag. Each peer gets a path once, and only if it has not read it already. No board tool, waiting, file locking or extra model call is required. This experiment uses a small research fixture with one local model. Path-only deduplication can miss different ranges of a large file.

## Method

MiniCPM5 15B Q5 ran planning, two workers and synthesis. Each trial used a fresh Pi profile and the same three count-lines files. The [existing rubric](team-board.md#grading-key) scores final answers out of eight. Each matched pair used the same prompt. The planner selected assignments independently. Times run from RPC prompt submission through the final answer, excluding startup. Reported tokens include cached reads. One run per condition, with warm server caches and no fixed seed.

Both parallel trials with sharing delivered zero excerpts. A subsequent one-slot pair tested the same overlap task with a queued worker. These are separate comparisons. There was no change to the shipped extension.

| Task | Slots | Sharing | Checks | Seconds | Worker stage s | Calls | Tokens | Reads | Paths read by both | Excerpts delivered |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Overlap | 2 | On | 7/8 | 177.63 | 128.98 | 14 | 29,876 | 11 | 3 | 0 |
| Overlap | 2 | Off | 8/8 | 194.30 | 133.95 | 15 | 32,374 | 19 | 3 | 0 |
| Independent | 2 | Off | 7/8 | 93.92 | 35.89 | 9 | 15,530 | 4 | 2 | 0 |
| Independent | 2 | On | 7/8 | 97.17 | 37.52 | 10 | 16,871 | 4 | 2 | 0 |
| Overlap | 1 | Off | 5/8 | 186.65 | 124.73 | 17 | 46,089 | 15 | 3 | 0 |
| Overlap | 1 | On | 7/8 | 163.51 | 93.78 | 8 | 20,435 | 9 | 0 | 3 |

## What happened

**Parallel.** Both workers requested the same files in batches before either received peer evidence. The overlap trial with sharing retried a repeated search and missed the README omission (item 6). The baseline retried a repeated read and covered all eight checks, though it shortened the help regex when describing the test. Both independent answers missed item 2, returning `Unknown argument: x` instead of `Unknown argument: --help`. The two pairs totaled 24 model calls per condition. The drop from 23 to 15 reads came from fewer repeat reads within workers. No cross-worker overlap was eliminated.

**Queued.** The second worker received all three file bodies in its first request. The 1,888 characters matched the fixture files exactly. That worker went from nine reads to zero, 19,205 to 3,283 reported tokens and 63.78 to 43.64 seconds. The first worker still reread files, increasing from six reads to nine. End to end, the run used 56% fewer tokens and took 12% less time. Of the 25,654 tokens saved, 24,679 were cached input. Uncached input plus output fell from 9,685 to 8,710.

The queued baseline missed items 4–6 and incorrectly listed stdin tests as missing. The sharing answer covered mixed-argument rejection and described the README's lack of strictness. I withheld item 5 because it supplied the error expression without spelling out the specific mixed-argument stderr text.

## Recommendation

Keep this experimental. Test queued evidence reuse with more workers than slots, fixed tasks, repeated runs and larger files before enabling it. There is no evidence here for delaying parallel workers to manufacture a handoff. This prototype only shares the first range per path and does not handle changes to file contents.

## Reproduction

With Pi and the local model on port 8081, run from the repository root. The traces include the shared fixture text.

```sh
python3 -B benchmark/evidence.py > benchmark/evidence.jsonl
python3 -B benchmark/evidence.py --queued > benchmark/evidence_queued.jsonl
python3 benchmark/analyze_passive.py benchmark/evidence.jsonl
python3 benchmark/analyze_passive.py benchmark/evidence_queued.jsonl
```

See the [parallel trace](../../benchmark/evidence.jsonl) and [queued trace](../../benchmark/evidence_queued.jsonl).
