# Self-contained file batches

When every assignment already has the full source, what does the worker gain from keeping read, search and directory tools? We ran GPT-5.4 Nano and Claude Sonnet 5 after the [quotation study](batch-quotes.md) recorded extra calls even on tiny documents.

## Tool comparison

The [paired experiment](../../benchmark/quote_tools.py) used 32 previously seen synthetic documents from the museum, roster, pass and trial sets. Each command ran eight workers with three parallel slots, one attached document per worker and sharing disabled. We held the original system and user instructions fixed and removed lookup tools in one condition. Each model ran once per condition with plain JSON fields, then again with supporting quotations. The order of tool availability alternated across sets and models.

| Worker and output | Lookups available | Exact / 32 | Seconds | Tool uses | Model calls | Tokens | Est. cost |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Nano plain | Yes | 25 | 20.03 | 0 | 32 | 30,213 | $0.0119 |
| Nano plain | No | 25 | 23.68 | 0 | 32 | 13,409 | $0.0086 |
| Nano quoted | Yes | 24 | 35.33 | 2 | 34 | 38,996 | $0.0196 |
| Nano quoted | No | 27 | 31.69 | 0 | 32 | 18,127 | $0.0130 |
| Sonnet plain | Yes | 28 | 24.52 | 7 | 39 | 69,637 | $0.0677 |
| Sonnet plain | No | 31 | 15.54 | 0 | 32 | 10,066 | $0.0317 |
| Sonnet quoted | Yes | 25 | 31.86 | 24 | 56 | 107,211 | $0.1098 |
| Sonnet quoted | No | 32 | 19.42 | 0 | 32 | 13,598 | $0.0514 |

The reported tokens include provider-reported cache usage. Even an unused tool can add input tokens because the model receives its schema. Tool invocations can add another round trip. With Nano and plain fields, workers never invoked tools in either condition. Both conditions used 32 calls but removing the tools reduced reported tokens by 56%.

## Testing the command

The command comparison used 18 [new workshop lists, packing slips and published programs](../../benchmark/files_only_cases.py). It invoked the feature directly. The restricted arm also tells the worker to use only attachments and avoid inferring missing answers. This tests the full option, including its prompt change.

Each model ran the same three six-file commands with lookup tools at three slots and with `--files-only` at one and three slots. We reversed condition order between models and alternated order across tasks. A separate recovery experiment gave unusable parallel restricted results to the other model. The retry and quotation checks exist only in the benchmark harness.

| Worker | Lookup tools | Slots | Exact / 18 | Seconds | Calls | Tokens | Est. cost |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Nano | Enabled | 3 | 14 | 11.35 | 18 | 16,940 | $0.0068 |
| Nano | Disabled | 3 | 16 | 9.83 | 18 | 6,865 | $0.0040 |
| Nano | Disabled | 1 | 16 | 27.14 | 18 | 6,687 | $0.0038 |
| Sonnet | Enabled | 3 | 16 | 14.57 | 23 | 40,990 | $0.0417 |
| Sonnet | Disabled | 3 | 17 | 11.01 | 18 | 5,775 | $0.0198 |
| Sonnet | Disabled | 1 | 17 | 27.44 | 18 | 5,833 | $0.0204 |

With three slots, the restricted command used 59% fewer tokens for Nano and 86% fewer for Sonnet than equivalent batches with lookups. No restricted response needed a format retry. Comparing three slots with one within the restricted condition, the total speedup was 2.76× for Nano and 2.49× for Sonnet. Exact file counts stayed the same.

Both models copied a 450g weight from a superseded slip when the highest eligible version had no weight. Nano also picked a workshop tutor from conflicting final lists. Those answers passed structural checks.

## Interpretation

Exact credit requires both fields, including explicit nulls for missing or disputed values. Time is the sum of Pi command durations through the final answers, excluding startup. Costs use configured rates. The same files appear across configurations. These are small, single-run comparisons. Request timing, cached inputs and output variation can affect the results.

`--files-only` requires the read permission before Pi-fan loads attached text. The workers have no lookup or sharing tools. The option cannot prevent unsupported inferences. Attachments still go to the worker provider. Leave lookup tools enabled for tasks that depend on other files.

## Reproduction

The saved results predate the [missing-value wording experiment](batch-quotes.md#empty-answers). The original wording was retained after that experiment.

[Tool comparison archive](../../benchmark/quote_tools.jsonl) · [Command archive](../../benchmark/files_only.jsonl) · [Offline analysis](../../benchmark/analyze_files_only.py)

Run the first two commands offline. The remaining three make paid calls using the configured Nano and Sonnet profiles.

```sh
python3 -B benchmark/analyze_files_only.py
python3 -B -m unittest discover -s benchmark -p test_files_only.py
python3 -B benchmark/quote_tools.py --mode flat museum roster pass trial
python3 -B benchmark/quote_tools.py --mode quote museum roster pass trial
python3 -B benchmark/files_only.py
```
