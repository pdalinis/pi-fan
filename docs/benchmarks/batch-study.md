# Small files in direct batches

**When the user knows which small files matter, sending the files with the assignment can save a round trip.** On 40 matched requests with Nano and Sonnet, three parallel workers supplied with files finished faster than the same batch without attachments 38 times. The median paired speedup was 1.77×. They made 46% fewer model calls, used 40% fewer tokens and cost 35% less at configured rates. This comparison isolates the overall feature, including changes to the worker prompt. It does not measure the time a person spends identifying paths.

[Detailed results and saved answers](batch-study-tables.md) · [Experiment runner](../../benchmark/batch_study.py) · [Analysis](../../benchmark/analyze_batch_study.py)

## Testing the command

Each request had three independent assignments. The comparison used the same tasks, source files and worker model. Serial batches had one slot and parallel batches had three. The test invoked Pi's actual command handler. Version 0.6.0 accepts a repeated `--file` before common instructions or immediately after a `--task` marker. For example, with local train services and a policy file, a user could ask

```text
/fan --batch --file policy.md Cite both files for each answer. --task --file North.csv Find the earliest eligible North train after delays. --task --file South.csv Find the earliest eligible South train after delays.
```

Each worker starts with the policy and its own CSV. It can use enabled tools for further evidence. This is a way to supply relevant context. It does not prevent a worker from opening another file. To protect sensitive files, control filesystem access in the environment where Pi runs.

| Configuration | Correct | Fully cited | Complete requests with all sources | Calls | Tokens | Est. USD |
|---|---:|---:|---:|---:|---:|---:|
| Parallel, no files | 230/240 | 216/240 | 29/40 | 472 | 703,864 | 0.51558 |
| Serial, with files | 229/240 | 227/240 | 33/40 | 254 | 416,657 | 0.33785 |
| Parallel, with files | 235/240 | 233/240 | 34/40 | 256 | 422,102 | 0.33412 |

Parallel execution with files beat serial with files on all 40 requests, with a median paired speedup of 2.39×. Within the 31 pairs where both parallel methods got all six values correct, attachments still finished faster in 30, with a median paired speedup of 1.79×. The per-model results differed. Nano improved from 111 to 119 correct out of 120 when files were provided to parallel workers. Sonnet fell from 119 to 116. Across both models, whole requests with all values correct rose from 34 to 36. Time and cost improvements were clearer than the accuracy difference.

## What led to this experiment

- In **discovery**, we repeated a train selection problem and tested badge lookups with multiple revisions. One self-check run chose North's train for South even though the worker opened both files. The general reminder to verify each field failed to prevent this. Sharing scored 119/120 versus 113/120 with sharing off. No worker posted a note, so shared findings cannot explain the difference.
- In **guidance**, telling workers to use named files directly reduced calls. Asking for separate fields with full source chains scored 140/144 versus 133/144 for the original prompt. Combining both reminders reached 136/144.
- In **provided**, a prototype supplied only files named in the assignment through Pi's read tool. Adding explicit output instructions produced 176/180 correct with 171 fully cited, compared with 171 and 160 for the original batch. This motivated implementing explicit file arguments. A file mentioned in prose alone is never automatically attached by the extension.
- **File** is the 40-request implementation comparison above, using five new input sets for each of four task types and two models. All three modes saw the same sets. Attached sources are serialized by filename. The chosen first version includes instructions about field names, citation chains and untrusted source data.
- In **linked**, we tested telling workers to open linked records before declaring a file unavailable. The new wording scored 178/192 compared with 179/192 for the original attachments. Ordinary Pi scored 189/192. In particular, both models sometimes chose the lowest daily price before adding a mandatory fee. Ordinary Pi got all 48 rental fields right on this set, while the original attachments got 38. A fast batch can return a confidently wrong choice.
- In **ranking**, we tested one explicit calculation reminder and a different representation of the source text. Each raised rental results from 72/96 to 80/96 on a mixture of difficult repeats and fresh inputs. The reminder improved Nano and hurt Sonnet. Labeled lines improved both models in this set. The final comparison tested that representation on a broader set.

## Broader comparison with ordinary Pi

The holdout used three input sets per task and model. The generated examples used fresh seeds. These included previously published reports in addition to the four generated tasks. All methods received the same three assignments. Batch workers received only their own assignment and selected sources. Ordinary Pi had the same files available to its tools. Supplying paths assumes the user has already identified the relevant files.

| Method | Strict correct | Fully cited | Calls | Tokens | Est. USD |
|---|---:|---:|---:|---:|---:|
| Ordinary Pi | 157/180 | 157/180 | 105 | 266,639 | 0.26337 |
| Parallel, JSON attachments | 170/180 | 169/180 | 168 | 309,231 | 0.27495 |
| Parallel, labeled lines | 169/180 | 164/180 | 179 | 324,835 | 0.27950 |

JSON attachments finished faster than ordinary Pi on 30/30 requests. The median paired speedup was 2.41×. They used 16% more tokens and cost about 4% more. Restricting the comparison to the 19 pairs with all answers correct on both sides, the JSON batch was faster in all 19, with a median paired speedup of 2.53×. This subset is a sensitivity check, selected after seeing the answers. The alternative line-based representation beat JSON on 14/30 requests. Version 0.6.0 keeps JSON.

**The evidence for faster answers is stronger than the evidence for better answers.** Two ordinary Nano responses gave all twelve correct badge values as `KEY=value` pairs. Including those unambiguous labels raised ordinary Pi to 169/180, within one value of the batch. This audit cannot recover every format mismatch. For example, one batch worker gave a correct fraction with a percentage in parentheses, which failed the exact-value check. The saved outputs allow other rubrics to be applied.

| Task | Ordinary Pi, strict | JSON batch, strict | Ordinary Pi median s | JSON batch median s |
|---|---:|---:|---:|---:|
| Trains | 30/36 | 36/36 | 7.35 | 2.80 |
| Badge records | 24/36 | 34/36 | 9.07 | 5.95 |
| Galleries | 34/36 | 36/36 | 7.60 | 4.81 |
| Rentals | 36/36 | 34/36 | 7.64 | 2.74 |
| Published reports | 33/36 | 30/36 | 4.77 | 1.97 |

There were six fields where ordinary Pi returned an answer expected for a different assignment, and none for the JSON batch. This does not prove that wrong-record errors have been eliminated. The test detects only exact matches to another expected value. A calculation error or an out-of-date record can still look plausible. Use an independent calculation for consequential numerical decisions.

### Exact table extraction

In a last repeat on the same published reports, an extra instruction to return only the requested value and copy its key improved Nano from 15/18 to 17/18. Sonnet scored 17/18 with either prompt. This was a small formatting check on known questions. We kept this instruction in the experiment only. For a table with several related columns, identify the row and column explicitly and specify whether to include percentages or other units.

## Method and limitations

The fixtures are generated locally. Train selection applies service rules, delays and tie breaking. Badge lookup follows the highest numeric revision for an exact identifier and rejects similar identifiers. Galleries have an intentionally missing record and misleading draft instructions. Rental quotes use JSON, eligibility rules and a required fee. The final comparison also uses existing project reports, with explicit filenames and two questions per document. Those documents and questions appeared in an earlier project study. They test extraction of table cells, not general understanding of long reports.

For every task the runner keeps reference values separate from the model inputs. The runner builds file arguments from filenames present in the task. It never supplies the expected answer or uses it to select a winning source. Shared files appear in every task and are attached once at the command level. Linked files not explicitly named can be discovered using tools. Pi's read-only tools were enabled, with search binaries available. The models could not execute code. The experiment uses generated data and public project reports only.

Each pair of fields belongs to a specific assignment. The strict score requires a uniquely labeled row and an exact answer in the answer column. Batch credit also requires the assigned worker to have returned the answer. Source credit additionally requires all expected filenames on that row. The check permits extra filenames. A citation is not proof of support. We did not grade free-form reasoning. A separate supplemental audit counts exact `KEY=value` labels when unambiguous. It does not change the strict score. Related fields such as a winning bid and price can fail together.

Across the eight rounds, 632 live trials used 4,934 metered calls and 8,119,886 reported tokens. Estimated charges were $6.47. These totals include the prompt experiments and repeated cases.

Times cover the request through the final answer after Pi initialization. The runner rotates configuration order and paces requests. Hosted model responses, caches and loads can vary. Model calls include tool turns. Costs use the [configured model prices](../../benchmark/analyze_nano_matrix.py). The four token counts per saved row are uncached input, cache read, cache write and output. Times include unsuccessful answers. There is one observation per configuration, model and input in each round. Some rounds intentionally reused earlier cases. These results are exploratory.

## Mode key and reproduction

`base` uses direct workers without attachments. `base_share` enables their board. `focus` narrows the assignment and `check` adds a final self-check. `direct`, `fields` and `both` give file selection guidance, output guidance or both. `packet` and `rows` are prototypes with supplied files, the latter with explicit output instructions. `attach` uses the implemented file option and `attach_serial` limits it to one slot. `linked`, `rank` and `text` test alternate attachment instructions or presentation. `exact` gives extra instructions for exact cells. `pi` is ordinary read-only Pi with the same assignments and tools.

From the repository root, verify hashes and regenerate scores offline with the following commands.

```sh
python3 -B benchmark/analyze_batch_study.py
python3 -B -m unittest discover -s benchmark -p test_batch_study.py
shasum -a 256 -c benchmark/batch_study/SHA256SUMS
```

For a paid repeat using the configured hosted profiles, supply a new output path and a future timezone-aware deadline. Jobs resume from an existing matching prefix. For example, the following runs two configurations for each model against one fresh input.

```sh
python3 -B benchmark/batch_study.py /tmp/batch-sample.jsonl --domains trains --seeds 901 --modes base attach --until "$DEADLINE"
python3 -B benchmark/batch_study.py /tmp/batch-sample.jsonl
```
