# Structured batches, selective retries and worker routing

The question was whether a mix of GPT-5.4 Nano and Claude Sonnet 5 could match Sonnet's exact document accuracy at close to Nano's estimated inference cost. We also tested two narrower features, local validation of structured output and one optional retry for a failed assignment.

## Design

All inputs are synthetic. The [first 30 documents](../../benchmark/routing/cases.py) cover kiln records, tours and rentals. We designed two routing rules from that pilot before trying them on [30 new files](../../benchmark/routing/held.py) about screenings, parcels and bean orders. A [final set of 40 files](../../benchmark/routing/challenge.py) adds nested concert programs, lease terms, measurements and magazine corrections. Each set has a separate answer key. The model only sees its assignment, document and any output schema.

Pi ran ten assignments per command with three slots, sharing disabled, and `--files-only`, except where specified. We timed each command from dispatch through the final answer. Command totals exclude Pi startup and offline processing between batches. Costs use configured provider rates. Tokens include reported cache usage. Models and run order alternate across conditions. More complex cases and provider caching can change the timing.

A file earns credit only when its entire object matches the key, with correct keys, types, values and list order. Missing keys, malformed JSON and validation errors fail the file. The field score gives partial credit for correctly returned fields. Invalid responses with no data get zero field credit. A definite answer where the key requires null counts as unsupported. For example, both zero and false can be correct values. They must not substitute for each other.

## Routing rules

- **Plain** asks for JSON with a description of the fields. **Schema** supplies the same request plus a machine-readable contract and validates it locally.
- **Same model** and **switch model** allow one extra attempt if the response is unusable. Only a format failure triggers the experimental switch. A run with the option enabled but no failures is an independent repeat of the baseline.
- **Selective review** starts with the saved Nano schema answers. A second Sonnet batch redoes assignments flagged by [source and answer checks](../../benchmark/routing/policies.py) without seeing the original answers. A flag on an already correct file counts as a false escalation. Review totals include the first run. Those shared runs count only once in the overall paid totals.
- **Mixed** assigns array outputs, apparent identifier mismatches and documents containing uncertainty words to Sonnet up front. Other files use Nano. **Capped** ranks near-matching identifiers, uncertainty terms, numerical detail and revisions. It assigns up to two files per ten to Sonnet. The limit counts assignments, so token cost can exceed 20% of the all-Sonnet total.
- **Checklist** adds [brief extraction guidance](../../benchmark/route_guidance.py) to the same schema prompt. The routing rules and guidance are experimental. They run only in the benchmark harness.

## Pilot and unseen documents

| Method | Pilot exact / 30 | Unseen exact / 30 | Unseen calls | Unseen seconds | Unseen tokens | Unseen estimated cost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Nano plain | 18 | 26 | 30 | 18.76 | 11,196 | $0.0066 |
| Nano schema | 22 | 26 | 30 | 14.25 | 12,529 | $0.0058 |
| Sonnet plain | 27 | 27 | 30 | 15.34 | 9,038 | $0.0325 |
| Sonnet schema | 26 | 27 | 30 | 13.88 | 8,941 | $0.0315 |
| Selective review | 26 | 26 | 37 | 18.75 | 14,536 | $0.0127 |
| Mixed | 27 | 28 | 30 | 13.93 | 10,817 | $0.0177 |

Nano returned seven structurally invalid pilot answers without a schema and zero with one. All seven came from the tour task. Both models had zero structural errors in both conditions on the next 30 documents. No retry was triggered in the two additional cross-model runs on these 30 documents. Sonnet happened to return 29 correct in that repeat versus 27 in the schema run. The difference cannot be attributed to retries.

Selective review flagged 13 pilot files, seven already correct. It fixed four and introduced no regressions. On the unseen set it flagged seven, six already correct. It fixed one and broke one. The broader mixed rule assigned 19 pilot files and 14 unseen files to Sonnet.

Revisiting the first 60 files with Nano gave 45 exact files for the schema control, 49 with a short reminder and 50 with the longer checklist. The longer version was selected for further testing. Those three conditions used 25,949, 27,497 and 28,989 tokens respectively.

## Recovery controls

We deliberately corrupted three first responses in a ten-file kiln batch after model inference. One became invalid JSON, one lacked required fields and one had type errors. We ran both models with same-model and alternate-model corrections. All 12 injected failures recovered exactly. Each command made 13 calls and preserved all seven unaffected assignments. This tests retry mechanics and cannot estimate how often real failures will occur.

In a natural lease example, Sonnet supplied the string `unknown` outside the allowed choices. A Nano retry correctly changed that field to null, but then filled two other fields from an ineligible record. Schema validity cannot establish factual accuracy.

We also repeated four eight-file quotation tasks with lookup tools enabled. Sonnet started every assignment. Retrying on Sonnet repaired five of five natural format failures, taking six additional model calls at an estimated $0.01391. Switching to Nano repaired six of six, taking six additional calls at $0.00329. Both runs returned all 32 field sets correctly. One quote in the switching run triggered the evidence checker. The two runs had different initial failures, so these numbers give no controlled estimate of the savings per repair.

## Repeated comparison

On the 40 harder files, the broad rule scored 36/40 with 24 Sonnet assignments. Capping Sonnet at two files per ten scored 34/40 with eight Sonnet assignments. Nano scored 31 and Sonnet 35. We repeated the capped and single-model conditions twice with different execution orders. The table includes all three runs of the same 40 files, with 120 model calls per row.

| Strategy | Exact / 120 | Fields / 360 | Tokens | Seconds | Estimated USD |
| --- | ---: | ---: | ---: | ---: | ---: |
| Nano | 94 | 310 | 54,329 | 53.91 | 0.02674 |
| Nano with checklist | 95 | 311 | 61,915 | 57.11 | 0.03018 |
| Capped | 101 | 322 | 50,559 | 53.92 | 0.04570 |
| Sonnet | 101 | 323 | 36,396 | 58.74 | 0.12646 |

The capped run cost 64% less than Sonnet and 71% more than Nano. To separate selection quality from run variation we also replayed decisions on the saved single-model responses. Taking Sonnet's answers for the selected files gained four exact matches over Nano. Choosing two files uniformly at random per ten, keeping those choices across repeats, gained 1.4 on average. Of all possible random selections, 22.5% matched or beat the rule. This comparison describes the saved answers only.

## Concurrency

We ran the same ten concert files with one and three slots and measured through delivery of the final JSON array. Nano took 10.54 and 3.97 seconds respectively with 7/10 exact both times. Sonnet took 10.50 and 4.66 seconds with 8/10 exact both times. All four runs returned ten labeled results with ten calls. This is one timing pair per model.

## Fresh tasks

We kept the capped rule fixed and tested [60 new documents](../../benchmark/routing/transfer.py). Each ordering of the three conditions occurred once across six tasks. Each condition made 60 model calls.

| Strategy | Exact / 60 | Fields / 180 | Tokens | Seconds | Estimated USD |
| --- | ---: | ---: | ---: | ---: | ---: |
| Nano | 41 | 152 | 25,597 | 28.00 | 0.01272 |
| Capped | 44 | 155 | 23,531 | 26.73 | 0.02024 |
| Sonnet | 45 | 156 | 16,595 | 27.29 | 0.05828 |

| Exact files per ten | Nano | Capped | Sonnet |
| --- | ---: | ---: | ---: |
| Journal | 6 | 8 | 9 |
| Routes | 2 | 1 | 0 |
| Stock | 7 | 8 | 8 |
| Menu | 6 | 8 | 9 |
| Ballot | 10 | 10 | 9 |
| Gallery | 10 | 9 | 10 |

On saved single-model outputs, the selector gained three files over Nano. Random selection gained 0.8 on average, with 11.5% of random choices matching or beating the selector. The gains came from journal notices and menus. English keywords and synthetic identifiers may behave differently on other inputs.

### Naming ambiguity

The route key expected “Fern” and “Oak” where “Fern trail” and “Oak bridge” were reasonable readings of the original prompt. We reran those ten files with one added sentence asking workers to omit the words “trail” and “bridge”. The files, schema, routing choices and answer key stayed the same. Nano scored 8/10, capped routing 7/10 and Sonnet 10/10. These follow-up scores are separate from the original comparison. Define naming conventions explicitly when exact spelling matters.

## Recommendation

Offer explicit schema checks and a single opt-in retry with a user-selected model. Keep the selector experimental. It came within one file of Sonnet on the fresh tasks at 65% lower estimated cost, but cost 59% more than Nano. The evidence comes from two models on short synthetic English records with several closely related templates. The repeated runs reuse documents. The small timing differences across routing strategies do not establish a speed advantage.

## Reproduction

The [saved trials](../../benchmark/routing/) contain 157 commands, 1,580 model calls and 796,524 reported tokens, with $1.037 estimated inference cost. This includes controls and the prompt clarification. Recompute results and check assignments, costs, retries and scoring offline from the repository root.

```sh
python3 -B benchmark/analyze_route_study.py
python3 -B -m unittest discover -s benchmark -p test_route_study.py
```

For a new paid run, configure the two provider IDs in [the benchmark profile](../../benchmark/portable_workers.py) and the Pi RPC environment used by [the runner](../../benchmark/team_board.py). Write to a new directory to preserve the original results. Outputs and costs vary between runs.

```sh
out=$(mktemp -d)
python3 -B benchmark/route_study.py > "$out/plain.jsonl"
python3 -B benchmark/route_study.py --schema > "$out/schema.jsonl"
python3 -B benchmark/route_compare.py "$out/schema.jsonl" > "$out/comparisons.jsonl"
cat "$out/plain.jsonl" "$out/schema.jsonl" "$out/comparisons.jsonl" > "$out/pilot.jsonl"
python3 -B benchmark/route_holdout.py > "$out/held.jsonl"
for phase in faults guidance final repeat recovery transfer clarified
do
  python3 -B "benchmark/route_$phase.py" > "$out/$phase.jsonl"
done
```
