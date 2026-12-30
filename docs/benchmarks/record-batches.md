# CSV and JSONL record batches

**Start with ten records per request when grouping is appropriate.** Select the fields the model needs and specify how to handle unknowns. In the 100-row follow-up, ten matched the accuracy of 25, ran faster on Nano and took about the same time on Sonnet. Size 25 used fewer calls and was fastest on uniform 500-row shipping data. Keep the one-row default when records need isolation.

## Design

A batch runs one extraction task across a file. Each model call gets up to the requested number of rows. Following [Pi's subagent example](https://github.com/earendil-works/pi/tree/main/packages/coding-agent/examples/extensions/subagent), the scheduler bounds concurrency and keeps independent requests isolated. Pi-fan uses a fresh agent with no tools per chunk. Records inside a chunk share context. The default is one record per request.

The tests used `nano/gpt-5.4-nano` and `litellm/claude-sonnet-5` through Pi RPC. The scorer compares the entire output object, including JSON types and nulls, against the generator's answer for each key. It checks key order, task numbers, call totals, chunk sizes and retries. The live runner checks the exported JSONL against the session result. A possible cross-record match means a wrong non-boolean value occurs as the correct value for that field on another row in the same chunk. This catches some swaps. It cannot rule out influence from neighboring rows.

Timing starts immediately before the command and ends when Pi acknowledges completion, including validation and export. Pi startup and the subsequent RPC history read are excluded. All runs used three parallel slots unless marked serial. Token totals and US dollar estimates come from Pi's model usage records. They may differ from a provider invoice. The trials used synthetic data, one run per condition, with no checkpoint reuse except in the edit experiment.

## Prompt experiments

The pilot asked for an active shipping tag, quantity and packed flag from short notes with obsolete figures. We compared the same 25 records at sizes 1, 2, 5, 10 and 25. Each model saw 125 row instances per variant. The first two variants also tried auto, excluded here for a matched comparison. Format and schema failures were eligible for one same-model retry.

| Prompt | Nano exact | Nano all-null errors | Sonnet exact | Sonnet retry calls |
|---|---:|---:|---:|---:|
| Task before records | 108/125 | 17 | 125/125 | 5 |
| Also repeat required keys | 111/125 | 14 | 125/125 | 3 |
| Put the task after the data and explicitly read text inside fields | 125/125 | 0 | 125/125 | 0 |

All-null answers passed the nullable schema. This explains why retrying schema failures alone missed the Nano errors. The last variant changed both wording and placement, so these runs cannot separate their effects. The remaining experiments used that variant.

## Scale

The scale test reused the pilot generator for 500 shipping records, including the original 25. Every condition scored 500/500 with no missing keys, detected cross-record mistakes or retries. The 6,000 outputs represent repeated measurements on the same 500 inputs.

| Model | Chunk size | Calls | Seconds | Reported tokens | Estimated USD |
|---|---:|---:|---:|---:|---:|
| Nano | 1 | 500 | 208.4 | 186,697 | 0.0953 |
| Nano | 2 | 250 | 141.9 | 121,734 | 0.0703 |
| Nano | 5 | 100 | 91.8 | 76,969 | 0.0480 |
| Nano | 10 | 50 | 66.9 | 59,620 | 0.0376 |
| Nano | 25 | 20 | 50.4 | 49,239 | 0.0313 |
| Nano | auto | 50 | 70.2 | 59,582 | 0.0375 |
| Sonnet | 1 | 500 | 123.7 | 124,833 | 0.4017 |
| Sonnet | 2 | 250 | 82.0 | 86,583 | 0.3072 |
| Sonnet | 5 | 100 | 55.7 | 63,788 | 0.2520 |
| Sonnet | 10 | 50 | 47.7 | 56,703 | 0.2388 |
| Sonnet | 25 | 20 | 39.7 | 51,956 | 0.2259 |
| Sonnet | auto | 50 | 45.6 | 56,705 | 0.2388 |

Size 25 cut calls by 96% compared with one record per request. Nano finished 4.14× as fast and Sonnet 3.11× as fast. Estimated cost fell 67% on Nano and 44% on Sonnet. Both providers used ten records per auto chunk. The small timing differences between auto and ten illustrate run-to-run variability.

For short, uniform records that can safely share context, try 25 with a schema. For a small job, check how many chunks can run in parallel. On the 25-row prompt trial, size ten used all three slots and finished faster than a single 25-row request on both models. Use one record per request for isolation. Auto limits chunks to ten, reserves space for output and estimates context from input bytes and model metadata. It cannot guarantee a fit or optimize for every output shape.

During the scale run, local reporting, retry handling and comparison metadata were refined. The model-facing task, schema and record grouping for the fixed sizes stayed the same. Early replies omit the later `keyField` metadata.

## Other records and checks

### Event notices

A second task extracted room, seats available and cancellation status from 30 JSONL notices. Six formats included pending information, superseded details, a misleading instruction and a nested archive. The schema allowed nulls. This is a different task from the shipping benchmark.

| Model | Prompt and data | 1 | 5 | 10 | 25 | Auto |
|---|---|---:|---:|---:|---:|---:|
| Nano | Original | 22 | 29 | 30 | 25 | 26 |
| Nano | Clarified instructions | 30 | — | 30 | 25 | — |
| Nano | Notice only | 26 | — | 28 | 30 | — |
| Nano | Both changes | 30 | — | 30 | 30 | — |
| Sonnet | Original | 15 | 26 | 28 | 29 | 30 |
| Sonnet | Clarified instructions | 29 | — | 30 | 30 | — |
| Sonnet | Notice only | 25 | — | 29 | 29 | — |
| Sonnet | Both changes | 29 | — | 30 | 30 | — |

Entries are exact rows out of 30. Dashes mark untested combinations. The clarified task specified how to handle archived details, pending status and capacity. The notice-only condition selected `--column notice` so the model never received the archive or key. These refinements were designed after inspecting the original errors. Auto and size ten used the same grouping and sometimes gave different answers.

Nano at size 25 assigned four neighboring records' values to the wrong IDs on the original task. All passed schema validation. A separate uncertain-review run at size ten used three worker calls plus ten reviews per model and finished at 29/30 for each. Those were fresh generations, so comparing totals alone cannot isolate the review effect.

We then replayed the 300 original results offline. Requiring a non-null room to occur in the row's source caught 4 of 40 errors. Checking the notice alone caught 27, with zero false rejections on 260 correct rows. The rule accepted explicit null using `allowNull`. Wrong interpretations of status and missing values can pass a literal check. The check flagged answers for a possible retry. It did not correct them during replay.

### Fresh records

The last test used 100 previously unseen rows from the same six event templates in a different order. It combined the clarified task, `--column notice`, a nullable literal source check on room and a same-model retry for invalid rows. This tests new values and grouping within the same task. It does not establish performance on real customer data.

| Model | Size | Exact | Failed | Possible cross-record matches | Retry calls | Total calls | Seconds | Tokens | Estimated USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Nano | 10 | 100/100 | 0 | 0 | 0 | 10 | 21.9 | 13,267 | 0.0105 |
| Sonnet | 10 | 100/100 | 0 | 0 | 0 | 10 | 17.7 | 12,673 | 0.0691 |
| Sonnet | 25 | 100/100 | 0 | 0 | 0 | 4 | 17.7 | 11,064 | 0.0631 |
| Nano | 25 | 100/100 | 0 | 0 | 0 | 4 | 27.3 | 11,305 | 0.0097 |

### Concurrency

Each command processed 25 shipping rows in five chunks of five through the final answer and JSONL export. Both models got 25/25 with both settings. With one slot then three slots, Nano took 13.35 s then 5.42 s (2.46×) and Sonnet took 8.31 s then 3.29 s (2.52×). This pair keeps the number of calls fixed. It measures the effect of concurrency separately from grouping.

### Incremental updates

Each model first ran six calls on 30 keyed records. A second command reversed the retained rows, changed one record, added two and removed two. It reused 27 records, sent the three pending records in one call, and correctly labeled all changes and removals. Changing the chunk limit to one and setting `--max-calls 0` then reproduced the full comparison from the checkpoint. All 30 active rows matched at every stage. Nano took 6.18 s cold and 1.94 s for the update. Sonnet took 3.17 s and 1.11 s. Both cached runs took under 0.01 s in this local test.

## Reproduce

From the repository root, run `python3 -B benchmark/analyze_records.py` to regrade the [saved replies and usage](../../benchmark/records) offline. Run `PI_FAN_STRESS=1 npm test` to exercise the installed package through the local fixture provider with 5,000 input records. That test uses 200 requests at size 25 and checks every returned score in order.

Run `python3 -B benchmark/record_evidence.py` to replay the per-row source check offline.

The following live commands require Pi and the configured model providers used by [the existing runner](../../benchmark/portable_workers.py). They make billable requests. Each prints one line per completed command. Use separate output files to retain the checked-in observations.

```sh
python3 -B benchmark/record_study.py --variant pilot --sizes 5 10 25 2 1 auto
python3 -B benchmark/record_study.py --variant revised --sizes 5 10 25 2 1 auto
python3 -B benchmark/record_study.py --fixed-order --sizes 1 2 5 10 25
python3 -B benchmark/record_study.py --n 500 --sizes 25 10 5 2 1 auto
python3 -B benchmark/record_study.py --serial --sizes 5
python3 -B benchmark/record_study.py --sizes 5
python3 -B benchmark/record_study.py --n 30 --variant events --sizes 1 5 10 25 auto
python3 -B benchmark/record_study.py --n 30 --variant events --sizes 10 --review uncertain
python3 -B benchmark/record_changes.py
python3 -B benchmark/record_study.py --n 30 --variant events --sizes 1 10 25 --focus
python3 -B benchmark/record_study.py --n 30 --variant events --sizes 1 10 25 --column
python3 -B benchmark/record_study.py --n 30 --variant events --sizes 1 10 25 --focus --column
python3 -B benchmark/record_study.py --variant holdout --sizes 10 25
```
