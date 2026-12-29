# Extracting facts from incomplete documents

This development study follows the [shipping manifest tests](batch-each.md). It asks whether the two models can tell when an answer is absent or disputed. The [18 synthetic documents and answer keys](../../benchmark/batch_documents.py) include six sets of meeting minutes, six email threads and six deployment logs. The fixtures were written before the first run. Each contains deliberately distracting details. For example, one record confirms a date for the preview while leaving the launch date undecided.

Each run uses Pi's actual `/fan --batch --each` command with JSON output, the same six files per category, one attached file per worker and sharing disabled. Workers were instructed to use only their file. Their read-only tools were still available. The serial and parallel settings allow one and three concurrent workers respectively. GPT-5.4 Nano ran serial first and Claude Sonnet 5 ran parallel first. Time covers the command through the final answer and excludes Pi startup.

## Results

Nano's perfect shipping manifest score did not carry over to incomplete documents. The extra instructions improved field accuracy for both models on this sample. Nano still filled four of nine absent values. Sonnet left one whole file unusable because its response failed JSON parsing.

| Model and instructions | Slots | Exact files / 18 | Fields / 36 | Unsupported values | Seconds | Calls | Tokens | Est. cost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Nano baseline | 1 | 11 | 25 | 4 | 33.72 | 18 | 17,747 | $0.0084 |
| Nano baseline | 3 | 11 | 25 | 5 | 15.19 | 18 | 17,856 | $0.0086 |
| Nano with check | 3 | 15 | 32 | 4 | 11.89 | 18 | 17,288 | $0.0069 |
| Sonnet baseline | 1 | 15 | 31 | 1 | 37.40 | 19 | 32,439 | $0.0322 |
| Sonnet baseline | 3 | 16 | 33 | 1 | 13.67 | 19 | 32,336 | $0.0390 |
| Sonnet with check | 3 | 17 | 34 | 0 | 13.07 | 18 | 32,266 | $0.0348 |

Totals sum three separate commands per row. Three slots reduced the total baseline time by a factor of 2.22 for Nano and 2.74 for Sonnet. Across all 18 runs the providers reported 149,932 tokens in 110 calls, with an estimated cost of $0.13 at configured rates.

### Where the errors occurred

- On the parallel baseline, Nano returned exact objects for 6/6 logs, 3/6 minutes and 2/6 emails. Sonnet returned 4/6 logs, 6/6 minutes and 6/6 emails.
- Five of Nano's seven additional correct fields in the follow-up were punctuation fixes. The remaining two were a room replacement and a disputed deadline. Nano still supplied a cleanup deadline and the preview's owner and date for launch questions, and used the literal string `TBD` for an unknown room.
- Sonnet resolved both log failures in the follow-up but lost a previously correct minutes answer to a JSON parsing failure. No unsupported fields were observed in the 17 valid responses.

The results support testing evidence checks on fresh prose before changing defaults. JSON validation alone cannot identify a date copied from the wrong event.

## Scoring

For each model and setting, 18 documents require 36 fields. Of those, 21 have a supported value, nine are absent and six have unresolved conflicts. A missing or disputed answer requires an explicit JSON null. A guessed value counts as unsupported, even when the text supplies the same value for a different subject. An omitted key or failed worker earns no field credit. Exact document credit requires both fields and no extra keys. The scorer retains case and punctuation. It separately counts extra trailing periods for diagnosis.

The follow-up prompt explicitly asks workers to discard out-of-scope evidence before comparing candidate values and exclude sentence punctuation. We chose it after seeing the first minutes results. It runs with three slots on the same files, reversing model order within each category. Each configuration has one run per category. These are paired observations on synthetic examples, with no independent validation of the follow-up prompt.

## Reproduction

[Saved answers and usage](../../benchmark/batch_documents.jsonl) include the model, number of slots and whether the extra eligibility instructions were enabled (`check`). The offline analysis reads these records. The last two commands make paid calls with the configured profiles.

```sh
python3 -B benchmark/analyze_batch_documents.py
python3 -B -m unittest discover -s benchmark -p test_batch_documents.py
python3 -B benchmark/batch_documents.py
python3 -B benchmark/batch_documents.py --check
```
