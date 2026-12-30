# Verifying and exporting structured batches

The strongest result was predictable reuse. Changing a saved JSONL export to CSV required zero calls across 84 rows. Schema retries helped Sonnet recover missing field names. Local checks caught deliberately inconsistent records, but both models also returned plausible errors that satisfied every check.

## Four synthetic workloads

Each model processed 10 loading logs, 10 ticket reports, 10 inventories and 12 receipts. The receipts require computing credits and rounding tax to cents. We scored exact typed objects against fixed references, counting rejected rows as incorrect. “Wrong accepted” counts incorrect answers delivered without a row error.

| Primary | Method | Exact / 42 | Rejected | Wrong accepted | Calls | Tokens | Seconds | Est. USD |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GPT-5.4 Nano | Nullable schema | 39 | 0 | 3 | 42 | 19,721 | 23.25 | 0.01170 |
| Nano | Constrained schema | 39 | 0 | 3 | 42 | 20,739 | 24.39 | 0.01267 |
| Nano | Checks, retry Nano | 39 | 0 | 3 | 42 | 20,983 | 24.24 | 0.01298 |
| Nano | Checks, retry Sonnet | 39 | 0 | 3 | 42 | 20,082 | 23.58 | 0.01185 |
| Claude Sonnet 5 | Nullable schema | 31 | 10 | 1 | 42 | 11,262 | 24.07 | 0.04597 |
| Sonnet | Constrained schema | 32 | 9 | 1 | 42 | 11,511 | 26.03 | 0.04846 |
| Sonnet | Checks, retry Sonnet | 40 | 0 | 2 | 52 | 13,888 | 28.99 | 0.05683 |
| Sonnet | Checks, retry Nano | 38 | 0 | 4 | 51 | 15,393 | 27.98 | 0.04904 |

The constrained schema excludes nulls and adds bounds on amounts and label lengths. Checks also require a literal source label, valid ranges, and count within capacity or tax within net and an exact integer sum. All 19 retries across the two Sonnet-primary runs came from schema failures on tickets, often `event_id` in place of `label`. Same-model retries recovered 9 exact rows from 10 failures. Nano recovered 6 of 9. The two routes had different initial responses. Nano as primary never triggered a retry here. The extra local rules caught no additional errors in these four workloads.

For example, the loading log includes “Signed P-8”. Both that phrase and the correct code “P-8” pass a substring check. Another source includes draft ID AB and current ID A-B. Either appears verbatim. An internally consistent answer can use the wrong ID or quantities.

## Reuse and timing

Each same-model run saved its results. Exporting again with `--resume` in a fresh Pi process reused 42/42 rows per model in about 0.03 seconds per model across four batches. It also reproduced the original five incorrect rows. After editing two files per workload, each model reused 34/42 answers. Nano made 8 calls in 8.86 seconds and finished with 36/42 exact. Sonnet made 10 calls including two retries in 8.93 seconds and finished with 39/42 exact.

On the ten loading logs with the nullable schema and JSONL, Nano took 12.83 seconds with one slot and 5.05 with three, scoring 10/10 both times. Sonnet took 18.04 seconds with one slot and 6.08 with three, scoring 9/10 and 10/10 respectively. Every run returned ten labeled rows. These are single pairs.

## Controlled failures

A temporary extension copy changed six first answers after inference on the receipt set. We kept the original responses and left retries untouched. Each of four model combinations caught a fabricated label, a bad sum, tax above net, a blank label, and a negative amount. Each retried exactly five rows and got all five correct. The sixth replacement used a real label and plausible but incorrect amounts. It passed in all four runs. The six untouched rows passed and were correct in each run. This demonstrates the retry path under controlled conditions. The injected error rate has no predictive value for ordinary inputs.

## Prompt experiment

A temporary suffix repeated the required field names after the attachments. With the constrained schema and no retries, Sonnet went from 32/42 to 41/42 exact and eliminated the nine rejected rows. Nano went from 39/42 to 38/42. On 20 additional museum and flight records per model, Sonnet went from 17 to 18 exact and Nano from 19 to 18. All 80 additional answers passed the schema. The combined score was unchanged at 36/40. The default prompt remains unchanged.

## Local ID catalogs

After inspecting the pilot, we simulated a known list of IDs with a local `enum` on the source label. The lists include draft and superseded IDs. We repeated the first three workloads with same-model retries. A generic error caught two out-of-catalog strings and both retries failed. We then added a retry hint to copy only the literal value and preserve internal punctuation, without showing the catalog. Of three out-of-catalog strings, one was corrected from “Adult evening aa.” to “aa”. Both conditions finished at 55/60 exact, two rejected and three wrong accepted. This is an exploratory check using catalogs constructed after seeing the records. The hint remains limited to failures combining `source` and `enum`.

Across all 82 commands, including repeated inputs, edits and controlled failures, the archive contains 856 rows, 769 calls, 284,717 reported tokens and an estimated $0.53. No correct first attempt was rejected in these trials. The fixtures were designed to satisfy their rules. On real data, an incomplete catalog or an optional field marked for verification can reject a correct answer.

## Reproduction

Each command ran in a new Pi RPC process in a temporary profile and project with three parallel slots unless specified. Workers saw synthetic attachments and instructions via `--files-only`. They received the schema. Local verification rules stayed out of the prompt except for the error description on a retry. The runner compared each on-disk export to the ordered session results. It recorded raw attempts using instrumentation in a temporary copy. Each comparison uses one run per model and workload per condition. We varied ordering in the main runs and reversed the prompt comparison order between providers on the additional records. Repeated files, provider variability and small samples limit generalization.

Elapsed time starts at command dispatch and ends after Pi returns the answer, including the export. It excludes Pi startup and subsequent history retrieval. Costs use reported usage and the configured rates. Replay the [archived attempts and references](../../benchmark/verification) offline from the project root with Node and Python.

```sh
python3 -B benchmark/analyze_verification.py
python3 -B -m unittest discover -s benchmark -p test_verification.py
```

For paid runs, configure the same providers used by `benchmark/portable_workers.py`. The following commands write fresh measurements outside the archive.

```sh
out=$(mktemp -d)
python3 -B benchmark/verify_study.py > "$out/trials.jsonl"
python3 -B benchmark/verify_study.py settlements > "$out/settlements.jsonl"
python3 -B benchmark/verify_study.py --faults > "$out/faults.jsonl"
python3 -B benchmark/verify_study.py --serial loading > "$out/serial.jsonl"
python3 -B benchmark/verify_study.py --keys tickets loading stock settlements > "$out/keys.jsonl"
python3 -B benchmark/verify_study.py --holdout > "$out/holdout.jsonl"
python3 -B benchmark/verify_study.py --catalog > "$out/catalog.jsonl"
python3 -B benchmark/verify_study.py --guided > "$out/guided.jsonl"
```
