# Can quotations catch unsupported answers?

These experiments follow the [incomplete document study](batch-documents.md). All inputs are synthetic and use the development version of `/fan --batch --each "*.txt" --format json`. Each file has two individually scored fields. The models were GPT-5.4 Nano and Claude Sonnet 5. A disputed or missing fact requires an explicit null. Every test uses three slots, disabled sharing and one attached file per worker.

## Findings

**A verbatim quote was insufficient to establish the right answer.** All 66 quoted Nano responses passed the basic check, including ten with incorrect values. Seven fields gave a definite answer despite unresolved conflicts. A real quote from one of two contradictory records still looks valid in isolation.

| Method | Exact files / 66 | Correct fields / 132 | Seconds | Calls | Tokens | Estimated cost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Nano flat | 55 | 117 | 42.58 | 67 | 63,674 | $0.0261 |
| Nano quote | 56 | 119 | 67.81 | 69 | 78,555 | $0.0399 |
| Sonnet flat | 63 | 126 | 45.15 | 81 | 142,567 | $0.1365 |
| Sonnet quote | 57 | 114 | 58.77 | 108 | 201,381 | $0.2412 |
| Sonnet quote plus Nano retry | 65 | 131 | 70.01 | 117 | 210,164 | $0.2450 |

Sonnet's nine flagged responses consisted of eight JSON parsing failures and a repeated tool call. Retrying with Nano recovered eight files. That improvement comes from retrying failed assignments. The basic quote check never caught a wrong value inside a well-formed response from either model.

Across the second and third sets, the stricter scope check flagged three of Nano's ten incorrect documents, with no false alarms. It caught a placeholder, L-310 for L-31 and Prisms for Prism. Sonnet recovered two and failed to return a JSON object for one. Only the last set was fresh for this change. On that set the scope check flagged one of five incorrect documents.

## Method

The archived runs through the candidate-list experiment use the initial system instruction `Use null for missing values.` New live runs use the checkout's current instruction. The empty-answer comparison below preserves all three variants.

The first 18 files cover bookings, curator records and train notices. A further 24 cover loan receipts, game results and van assignments. On those receipts a model copied real values from loan L-310 when asked about L-31. We designed a stricter check after seeing that example, then tested it on 24 new files with overlapping edition names, pass revisions and observations at different stages of a trial.

- **Flat** asks for two strings or nulls.
- **Quote** asks for each field's value and a contiguous supporting passage. For an unknown, both should be null. The checker accepts a non-null field when the quote occurs verbatim and the value appears in it at word boundaries. It checks the object shape too.
- **Retry** gives the other model the original document and flat request for each file the quote checker rejects. The second model sees no previous answer. Its whole answer replaces the first. The selection has no access to the key.
- **Scope** adds caller-specified required terms per task and rejects a short list of placeholder values. For example, the pass study requires A-70, evening and issued in each supporting passage. These are literal case-insensitive token checks. A quoted term can still be negated. Null fields have no quote to inspect.

Exact document scores compare both extracted values with the key. A structurally invalid response loses both fields. Quotation validity is measured separately. Clock time runs from Pi's command through the final answer, excluding startup. Recheck strategies sum the two command durations, excluding startup and external filtering. Token counts include reported cache usage. Costs use configured provider rates. These are single runs per configuration on repeated fixtures. Differences can reflect model variability and caching.

## Sources and reproduction

[First 18 documents and scoring](../../benchmark/batch_quotes.py) · [Next 24 documents](../../benchmark/quote_holdout.py) · [Harder 24 documents](../../benchmark/quote_challenge.py) · [Saved answers](../../benchmark/batch_quotes.jsonl)

Run these checks offline from the repository root.

```sh
python3 -B benchmark/analyze_batch_quotes.py
python3 -B -m unittest discover -s benchmark -p test_batch_quotes.py
```

These commands use paid model calls. Each of the first three runs also rechecks any Nano quote failures with Sonnet. The last two commands recheck Sonnet failures with Nano and run the stricter check on Nano outputs respectively. Use fresh filenames to preserve prior results.

```sh
python3 -B benchmark/batch_quotes.py > pilot.jsonl
python3 -B benchmark/batch_quotes.py museum result dispatch > held.jsonl
python3 -B benchmark/batch_quotes.py roster pass trial > challenge.jsonl
cat pilot.jsonl held.jsonl challenge.jsonl > primary.jsonl
python3 -B benchmark/quote_recheck.py primary.jsonl > retry.jsonl
python3 -B benchmark/quote_scope.py primary.jsonl > scope.jsonl
```

## Can local code resolve conflicts?

In a separate experiment we used [the attached-files-only command](files-only.md) on six previously seen sets of documents. We used the workshop, orchard, program, roster, pass and trial fixtures, 42 files in all. Every worker saw only its file and instructions, with sharing and lookup tools disabled. We rotated three prompts and reversed the order for the second model.

1. Return two plain fields.
2. Return one value and a quote per field.
3. List every eligible value per field with a verbatim quote. The local checker rejects malformed lists, unverified quotations and values missing from their quotes. It deduplicates values exactly. One distinct value wins. No values or competing values produce null.

For all three variants we score the final extracted values. For the single-quote variant the literal match is a diagnostic, following the original study. The list variant requires passing quotation checks before reconciliation. A missing list item can cause an incorrect answer to look unambiguous. A correct null can also arise from an empty list, so we separately count genuine multi-value disagreements.

| Worker and output | Exact / 42 | Fields / 84 | Disputes resolved / 14 | Seconds | Tokens | Est. cost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Nano plain | 32 | 70 | 11 | 27.76 | 16,778 | $0.0099 |
| Nano quoted | 37 | 78 | 11 | 43.20 | 24,197 | $0.0173 |
| Nano lists | 38 | 79 | 12 | 50.69 | 28,203 | $0.0227 |
| Sonnet plain | 41 | 83 | 13 | 24.13 | 13,622 | $0.0453 |
| Sonnet quoted | 41 | 83 | 14 | 28.14 | 18,260 | $0.0712 |
| Sonnet lists | 38 | 77 | 14 | 33.04 | 20,009 | $0.0948 |

Each row used 42 model calls. Every correctly resolved dispute in the list runs had at least two distinct candidates. The more complex format helped Nano in these examples, but cost more than twice as much as plain extraction. Sonnet returned no usable JSON object for three files in the list condition. All three required two empty arrays.

[Candidate-list prompt and reconciliation](../../benchmark/quote_candidates.py) · [Saved outputs](../../benchmark/quote_candidates.jsonl) · [Offline scoring](../../benchmark/analyze_quote_candidates.py)

Run `python3 -B benchmark/analyze_quote_candidates.py` offline. To repeat the paid trials, run `python3 -B benchmark/quote_candidates.py`.

## Empty answers

The candidate-list experiment asked for empty arrays where the system prompt prescribed null. The three Sonnet list failures shared that condition. We repeated both plain and list extraction on the workshop, pass and museum files with each system instruction. The revised instruction requires every requested key, including when all values are missing, and defers to the caller's requested representation. Five of the 22 files require two missing values. These sets were selected after inspecting the failures.

The follow-up wording explicitly said to use JSON null and avoid the string `"null"`. It ran after the first two variants. The table reports exact files out of 22 for each combination.

| Worker and format | Original | Revised | Explicit JSON null |
| --- | ---: | ---: | ---: |
| Nano plain | 20 | 17 | 17 |
| Nano lists | 20 | 20 | 20 |
| Sonnet plain | 22 | 22 | 22 |
| Sonnet lists | 19 | 20 | 19 |

The revised prompt produced three string nulls in Nano's plain answers. Explicit wording reduced that to one and did not improve the exact-file score. We kept the original prompt. The list experiment remains outside the extension. Applications expecting specific types should validate them before using the data.

[Paired prompt test](../../benchmark/quote_empty.py) · [Saved answers](../../benchmark/quote_empty.jsonl) · [Offline analysis](../../benchmark/analyze_quote_empty.py)

Run `python3 -B benchmark/analyze_quote_empty.py` to check the results offline. The paid commands are `python3 -B benchmark/quote_empty.py` for the first two variants and `python3 -B benchmark/quote_empty.py --literal` for the follow-up.
