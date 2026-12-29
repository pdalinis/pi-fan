# File-driven batches

The experiment used synthetic shipping manifests with current, superseded and void entries. Each worker had to extract an ID, multiply cases by units per case for eligible rows and return the total. Each batch used the actual Pi command, read-only tools, no sharing and one attachment per worker. Time covers the command through the final answer. The study used GPT-5.4 Nano and Claude Sonnet 5.

## Initial implementation

| Files | Parallel slots | Nano correct | Nano seconds | Sonnet correct | Sonnet seconds |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 3 | 1 | 3 | 6.76 | 3 | 4.40 |
| 3 | 3 | 3 | 2.81 | 2 | 1.89 |
| 10 | 3 | 10 | 7.33 | 10 | 5.98 |
| 25 | 3 | 25 | 18.46 | 19 | 13.13 |
| 50 | 3 | 50 | 39.68 | 44 | 26.81 |

Each worker made one model call. All batches preserved input order. On the 50-file run Nano used 57,683 tokens and Sonnet used 84,040. Four Sonnet answers failed object parsing and two more gave incorrect values. The smaller batches reuse prefixes of the larger datasets. Only the three-file run compares serial and parallel execution. One run per configuration on one task type is insufficient to rank models generally.

## Revised JSON instructions

The first prompt combined citation and row instructions with an overriding JSON request. The revised prompt asks for JSON directly. The parser also accepts a single JSON object wrapped in a Markdown code fence. Both changes were made together.

On the same 25-file batch, Sonnet went from 19 to 24 correct with no parse failures. Nano remained at 25. The revised runs took 14.01 and 21.64 seconds respectively. Repeated outputs vary and this single repeat cannot isolate the cause of the change.

## Selective verification

A fresh set of 25 manifests used 12–17 rows per file. The baseline returned an ID and total. For the audit variant, workers also reported each contributing product. A local check compared the sum of those products with the reported total. Missing or inconsistent results went to the other model for an independent attempt. The check has no access to the answer key and cannot detect a consistently omitted row. We scored the ID and total against the generator's key.

| Trial | Correct | Seconds | Tokens | Estimated cost |
| --- | ---: | ---: | ---: | ---: |
| Nano baseline | 25/25 | 28.55 | 32,506 | $0.0185 |
| Nano with products | 25/25 | 39.08 | 38,344 | $0.0250 |
| Sonnet baseline | 25/25 | 15.07 | 45,778 | $0.0561 |
| Sonnet with products | 23/25 | 19.04 | 48,254 | $0.0737 |
| Sonnet with products plus two Nano rechecks | 25/25 | 23.81 | 51,249 | $0.0756 |

Nano triggered no rechecks. Both flagged Sonnet answers failed object parsing. Nano recovered both. The combined time sums the two command durations and excludes Pi startup between them. Estimates use the configured model rates. Both baselines already scored 25/25. These runs support keeping the simpler prompt and leaving selective verification in the benchmark harness. They do not establish that the check catches plausible wrong numbers.

## Reproduction

[Saved results](../../benchmark/batch_each.jsonl) include individual responses, timings, tokens and model calls. Costs were collected after the initial trials. [Offline checks](../../benchmark/test_batch_each.py) regenerate expected values, verify ordering, recompute scores and check recheck selection.

The following commands make paid calls with the configured profiles. They use the current prompt. The initial prompt was superseded.

```sh
python3 -B benchmark/batch_each.py 3 10 25 50
python3 -B benchmark/batch_check.py
python3 -B benchmark/batch_check.py --reverse
```
