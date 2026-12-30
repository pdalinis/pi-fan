# Structured batch review

**Inspect suggestions before accepting them.** Full Sonnet review fixed three mistakes and introduced one across 50 synthetic records. Selective Sonnet review fixed one and introduced one. Selective Nano review introduced two. Pi-fan therefore keeps the worker answer in `data` by default. You can inspect `review.suggested` or explicitly add `--accept-corrections`.

## Cold runs

We compared GPT-5.4 Nano and Claude Sonnet 5 on shift logs, returns, permits, release notes and rail updates. Each group has ten records. We reserved the last two groups for testing after the prompt experiment. In each group, we rotated the order of the five conditions and ran them in separate Pi processes with three slots, `--files-only`, a schema, `--retry-model same` and JSONL export.

The table scores the **effect of accepting every valid correction**. Each condition generated its own first answers. Compare “Before” and “After” within a row to isolate the effect of review. Independent first answers varied even with identical settings.

| Worker | Reviewer | Before / 50 | After / 50 | Fixed | Newly wrong | Review calls | All calls | Tokens | Seconds | Est. USD |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Nano | None | 46 | 46 | 0 | 0 | 0 | 50 | 26,047 | 29.65 | 0.01606 |
| Sonnet | None | 47 | 47 | 0 | 0 | 0 | 50 | 15,921 | 28.01 | 0.06226 |
| Nano | Sonnet, uncertain | 48 | 48 | 1 | 1 | 38 | 88 | 42,239 | 52.20 | 0.06679 |
| Nano | Sonnet, all | 47 | 49 | 3 | 1 | 50 | 100 | 46,284 | 54.24 | 0.07813 |
| Nano | Nano, uncertain | 45 | 43 | 0 | 2 | 38 | 88 | 49,037 | 52.72 | 0.02877 |

The first three groups accounted for 24 of the 38 selective reviews per configuration. Amounts and durations computed from text often lack literal matches. In the two additional groups, full Sonnet review moved from 18 to 20 correct, selective Sonnet stayed at 19 and selective Nano fell from 15 to 14. The selector missed a changelog answer that included “by default” in a feature name because the whole phrase was present.

These are exact typed object matches against generated references. Every export was checked against the ordered session results. Timing sums dispatch through final answer and export, excluding process startup and message retrieval. Costs use provider-reported usage and configured rates. One run per group and condition, small templated records and provider variability limit generalization.

## Why the prompt changed

In the initial three-group pilot, Sonnet failed the review response contract on all 55 requests. It sometimes explained its reasoning and returned an extraction instead of an audit decision. Pi-fan retained the original answers. Repeating the required decision format after the input produced valid decisions on all 54 Sonnet review requests in the rerun. Nano also returned valid decisions on all 24 rerun requests. The table uses the revised prompt plus the two additional groups.

Valid decisions still included wrong changes. For example, a 21:56 to 02:02 shift spans 246 minutes. Subtracting a 19-minute break and adding a 12-minute extension gives 239. Sonnet changed that correct answer to 359 in both review conditions. That is why automatic changes require explicit opt-in.

## Controlled comparison on identical proposals

We used a temporary extension copy to seed a checkpoint with twelve fixed proposals, six deliberately wrong. Every subsequent reviewer response came from a live model. The profile selected a worker, schema, local verification file and instructions. A local uniqueness rule flagged both sides of a duplicate. The reviewer saw only the current assignment and its source.

| Reviewer | Selective calls | Exact after accepting | Additional calls for full coverage | Exact after accepting all |
| --- | ---: | ---: | ---: | ---: |
| Sonnet | 7 | 10/12 | 5 | 12/12 |
| Nano | 7 | 10/12 | 5 | 12/12 |

Both models corrected four errors under selective review. They missed the same two because those rows were never selected. One used a superseded count and one used an old depot. Both values appeared in the source. Full coverage reused the seven decisions already saved per reviewer. Each application of cached suggestions used zero model calls. An additional 25% sample reused three decisions. The artificial error rate shows what these checks can catch under controlled conditions.

## Overlap experiment

We replayed the original proposals offline and flagged a field when it started or ended with a shorter value from that same field in another row, separated by a space. Across 100 proposals from the two additional groups, this caught seven of twelve incorrect objects. It also flagged seven of fourteen deliberately valid names in a stress test, including names with common prefixes or product suffixes. Requiring the same added words across two distinct shorter names still flagged six valid names. This heuristic remains outside the extension.

## Reproduction

The [archived runs](../../benchmark/batch_review) contain 50 commands including the pilot and controlled runs. They account for 629 model calls, 287,562 reported tokens and an estimated $0.45. Two small diagnostic probes used to inspect response formatting are outside the archive and totals.

Run the following offline from the project root.

```sh
python3 -B benchmark/analyze_review_batches.py
python3 -B benchmark/review_overlap.py
python3 -B -m unittest discover -s benchmark -p test_review_batches.py
```

To repeat the paid trials, configure the providers used by `benchmark/portable_workers.py`. Each command writes JSON lines to standard output. The pilot removes the appended reminder in a temporary copy. The controlled comparison seeds the synthetic proposals in a temporary project.

```sh
python3 -B benchmark/review_batches.py --pilot
python3 -B benchmark/review_batches.py
python3 -B benchmark/review_batches.py changes routes
python3 -B benchmark/review_controls.py
```
