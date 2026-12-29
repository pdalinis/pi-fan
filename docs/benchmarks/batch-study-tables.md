# Batch experiments by configuration

See the [study and interpretation](batch-study.md) for task definitions, caveats and the model prompts. N denotes Nano and S denotes Sonnet. Each run has six answer fields. Fully cited fields must also be correct. A sibling match means a value equals the expected answer for another worker's corresponding field. This is a diagnostic for possible record confusion, including coincidental matches.

Across 632 saved trials, the providers reported 4,934 calls, 8,119,886 tokens and an estimated cost of $6.47 at configured rates. Time is median seconds. Other columns are totals.

## Discovery

[Saved answers](../../benchmark/batch_study/discovery.jsonl) · Tasks trains badges · Seeds 11, 23, 37, 53, 67

| Model | Mode | Runs | Correct | Fully cited | Sibling matches | Seconds | Calls | Tokens | Est. USD | Posts | Deliveries |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| N | base | 10 | 53/60 | 53/60 | 0 | 5.94 | 118 | 128,048 | 0.04448 | 0 | 0 |
| N | focus | 10 | 52/60 | 52/60 | 0 | 6.33 | 121 | 134,612 | 0.04722 | 0 | 0 |
| N | check | 10 | 54/60 | 54/60 | 2 | 5.98 | 125 | 142,865 | 0.04982 | 0 | 0 |
| N | base_share | 10 | 59/60 | 59/60 | 0 | 5.61 | 115 | 138,057 | 0.04666 | 0 | 0 |
| S | base | 10 | 60/60 | 53/60 | 0 | 6.10 | 107 | 210,630 | 0.22429 | 0 | 0 |
| S | focus | 10 | 58/60 | 52/60 | 0 | 6.22 | 105 | 205,886 | 0.19160 | 0 | 0 |
| S | check | 10 | 58/60 | 49/60 | 0 | 5.87 | 105 | 206,270 | 0.19511 | 0 | 0 |
| S | base_share | 10 | 60/60 | 57/60 | 0 | 6.00 | 109 | 237,070 | 0.29775 | 0 | 0 |

## Guidance

[Saved answers](../../benchmark/batch_study/guidance.jsonl) · Tasks trains badges · Seeds 83, 97, 113, 127, 149, 167

| Model | Mode | Runs | Correct | Fully cited | Sibling matches | Seconds | Calls | Tokens | Est. USD | Posts | Deliveries |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| N | base | 12 | 63/72 | 62/72 | 2 | 6.25 | 154 | 167,654 | 0.05761 | 0 | 0 |
| N | direct | 12 | 66/72 | 65/72 | 0 | 5.20 | 123 | 132,964 | 0.04781 | 0 | 0 |
| N | fields | 12 | 70/72 | 70/72 | 0 | 6.14 | 149 | 166,276 | 0.05580 | 0 | 0 |
| N | both | 12 | 66/72 | 66/72 | 0 | 5.90 | 120 | 140,434 | 0.05217 | 0 | 0 |
| S | base | 12 | 70/72 | 61/72 | 0 | 5.54 | 127 | 248,924 | 0.21792 | 0 | 0 |
| S | direct | 12 | 72/72 | 61/72 | 0 | 5.75 | 129 | 255,526 | 0.22603 | 0 | 0 |
| S | fields | 12 | 70/72 | 61/72 | 0 | 5.33 | 125 | 244,398 | 0.22074 | 0 | 0 |
| S | both | 12 | 70/72 | 59/72 | 0 | 5.43 | 125 | 246,379 | 0.22960 | 0 | 0 |

## Provided

[Saved answers](../../benchmark/batch_study/provided.jsonl) · Tasks trains badges galleries · Seeds 113, 193, 223, 241, 277

| Model | Mode | Runs | Correct | Fully cited | Sibling matches | Seconds | Calls | Tokens | Est. USD | Posts | Deliveries |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| N | packet | 15 | 82/90 | 80/90 | 0 | 5.39 | 128 | 146,698 | 0.05628 | 0 | 0 |
| N | base | 15 | 81/90 | 79/90 | 2 | 6.87 | 204 | 214,635 | 0.07560 | 0 | 0 |
| N | rows | 15 | 86/90 | 81/90 | 0 | 5.42 | 121 | 151,320 | 0.06181 | 0 | 0 |
| S | packet | 15 | 88/90 | 88/90 | 0 | 4.32 | 108 | 211,123 | 0.20748 | 0 | 0 |
| S | base | 15 | 90/90 | 81/90 | 0 | 5.73 | 166 | 315,683 | 0.29428 | 0 | 0 |
| S | rows | 15 | 90/90 | 90/90 | 0 | 4.54 | 102 | 199,209 | 0.21099 | 0 | 0 |

## File

[Saved answers](../../benchmark/batch_study/file.jsonl) · Tasks trains badges galleries rentals · Seeds 307, 331, 353, 379, 401

| Model | Mode | Runs | Correct | Fully cited | Sibling matches | Seconds | Calls | Tokens | Est. USD | Posts | Deliveries |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| N | attach | 20 | 119/120 | 117/120 | 0 | 4.33 | 141 | 181,791 | 0.06636 | 0 | 0 |
| N | base | 20 | 111/120 | 106/120 | 2 | 6.92 | 265 | 298,395 | 0.10446 | 0 | 0 |
| N | attach_serial | 20 | 113/120 | 111/120 | 0 | 9.98 | 142 | 182,622 | 0.06778 | 0 | 0 |
| S | attach | 20 | 116/120 | 116/120 | 0 | 3.46 | 115 | 240,311 | 0.26776 | 0 | 0 |
| S | base | 20 | 119/120 | 110/120 | 0 | 5.57 | 207 | 405,469 | 0.41111 | 0 | 0 |
| S | attach_serial | 20 | 116/120 | 116/120 | 0 | 7.28 | 112 | 234,035 | 0.27008 | 0 | 0 |

## Linked

[Saved answers](../../benchmark/batch_study/linked.jsonl) · Tasks badges rentals galleries trains · Seeds 431, 463, 491, 509

| Model | Mode | Runs | Correct | Fully cited | Sibling matches | Seconds | Calls | Tokens | Est. USD | Posts | Deliveries |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| N | linked | 16 | 90/96 | 87/96 | 0 | 4.26 | 110 | 145,416 | 0.05535 | 0 | 0 |
| N | attach | 16 | 89/96 | 89/96 | 0 | 4.37 | 125 | 160,571 | 0.06213 | 0 | 0 |
| N | pi | 16 | 95/96 | 95/96 | 1 | 8.70 | 65 | 125,594 | 0.04662 | 0 | 0 |
| S | linked | 16 | 88/96 | 88/96 | 0 | 3.21 | 88 | 183,764 | 0.21375 | 0 | 0 |
| S | attach | 16 | 90/96 | 90/96 | 0 | 3.43 | 93 | 193,833 | 0.21835 | 0 | 0 |
| S | pi | 16 | 94/96 | 94/96 | 0 | 7.14 | 53 | 131,861 | 0.19839 | 0 | 0 |

## Ranking

[Saved answers](../../benchmark/batch_study/ranking.jsonl) · Tasks rentals · Seeds 463, 541, 431, 571, 491, 601, 619, 641

| Model | Mode | Runs | Correct | Fully cited | Sibling matches | Seconds | Calls | Tokens | Est. USD | Posts | Deliveries |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| N | rank | 8 | 46/48 | 46/48 | 0 | 3.22 | 24 | 49,314 | 0.01973 | 0 | 0 |
| N | text | 8 | 40/48 | 40/48 | 0 | 3.08 | 24 | 48,218 | 0.01912 | 0 | 0 |
| N | attach | 8 | 36/48 | 36/48 | 0 | 3.19 | 24 | 47,853 | 0.01869 | 0 | 0 |
| S | rank | 8 | 34/48 | 34/48 | 0 | 2.54 | 24 | 73,607 | 0.12326 | 0 | 0 |
| S | text | 8 | 40/48 | 40/48 | 0 | 2.36 | 24 | 68,850 | 0.11428 | 0 | 0 |
| S | attach | 8 | 36/48 | 36/48 | 0 | 2.48 | 24 | 73,730 | 0.12449 | 0 | 0 |

## Holdout

[Saved answers](../../benchmark/batch_study/holdout.jsonl) · Tasks archives rentals badges galleries trains · Seeds 701, 719, 743

| Model | Mode | Runs | Correct | Fully cited | Sibling matches | Seconds | Calls | Tokens | Est. USD | Posts | Deliveries |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| N | text | 15 | 83/90 | 78/90 | 0 | 3.38 | 100 | 140,417 | 0.04813 | 0 | 0 |
| N | attach | 15 | 83/90 | 83/90 | 0 | 3.54 | 90 | 125,215 | 0.04366 | 0 | 0 |
| N | pi | 15 | 70/90 | 70/90 | 6 | 8.79 | 56 | 124,145 | 0.04417 | 0 | 0 |
| S | text | 15 | 86/90 | 86/90 | 0 | 3.06 | 79 | 184,418 | 0.23137 | 0 | 0 |
| S | attach | 15 | 87/90 | 86/90 | 0 | 3.33 | 78 | 184,016 | 0.23129 | 0 | 0 |
| S | pi | 15 | 87/90 | 87/90 | 0 | 6.55 | 49 | 142,494 | 0.21921 | 0 | 0 |

## Reporting

[Saved answers](../../benchmark/batch_study/reporting.jsonl) · Tasks archives · Seeds 701, 719, 743

| Model | Mode | Runs | Correct | Fully cited | Sibling matches | Seconds | Calls | Tokens | Est. USD | Posts | Deliveries |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| N | exact | 3 | 17/18 | 17/18 | 0 | 3.24 | 9 | 25,425 | 0.00749 | 0 | 0 |
| N | attach | 3 | 15/18 | 15/18 | 0 | 2.33 | 9 | 24,589 | 0.00690 | 0 | 0 |
| S | exact | 3 | 17/18 | 17/18 | 0 | 1.22 | 9 | 39,636 | 0.06097 | 0 | 0 |
| S | attach | 3 | 17/18 | 17/18 | 0 | 1.11 | 9 | 39,636 | 0.06097 | 0 | 0 |

## Paired speed comparisons

Each ratio is the median of the individual baseline times divided by the matched candidate times. Ratios above one indicate a faster candidate. Times include answering the full request, including incorrect responses.

| Trial set | Baseline | Candidate | Candidate faster | Median ratio |
|---|---|---|---:|---:|
| provided | base | rows | 25/30 | 1.34 |
| file | base | attach | 38/40 | 1.77 |
| file | attach_serial | attach | 40/40 | 2.39 |
| linked | pi | attach | 31/32 | 2.26 |
| linked | attach | linked | 20/32 | 1.05 |
| ranking | attach | text | 7/16 | 0.98 |
| ranking | attach | rank | 6/16 | 0.96 |
| holdout | pi | attach | 30/30 | 2.41 |
| holdout | pi | text | 30/30 | 2.39 |
| holdout | attach | text | 14/30 | 0.98 |

## Supplemental format audit

The strict scores above are unchanged. These are additional exact values found as a single unambiguous `KEY=value` in the assigned answer. This check does not grant source credit or resolve unlabeled answers.

| Trial set | Dataset | Seed | Model | Mode | Exact values outside the required format |
|---|---|---:|---|---|---|
| discovery | badges | 11 | N | focus | GOLDFILE, GOLDLOCKER |
| provided | badges | 223 | N | packet | BLUEFILE |
| provided | badges | 277 | N | packet | GREENFILE, GREENLOCKER |
| holdout | badges | 719 | N | pi | REDFILE, REDLOCKER, PURPLEFILE, PURPLELOCKER, GOLDFILE, GOLDLOCKER |
| holdout | badges | 743 | N | pi | REDFILE, REDLOCKER, BLUEFILE, BLUELOCKER, GREENFILE, GREENLOCKER |
