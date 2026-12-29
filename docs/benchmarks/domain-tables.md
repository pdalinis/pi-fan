# Research outside codebases — detailed results

See the [interpretation and methods](domains.md) for scope, prompt variants and limitations. S denotes Sonnet 5 and N denotes GPT-5.4 Nano. A single letter denotes ordinary read-only Pi. A pair identifies the parent and worker configuration. Direct runs skip the parent calls. Each row totals all runs except for median elapsed seconds. A complete source score requires both the exact value and every required filename on that line.

Saved 394 runs, 2,364 answer slots, 8,156 metered calls, 21,437,333 reported tokens and an estimated $26.36. These are repeated tasks and include development trials. Failed attempts before a usable result were not metered here.

## Matched comparisons

Each comparison matches domain, seed and input hash. The speed ratio is the median of each baseline time divided by its alternative time. A complete request has all six values correct. A fully cited request also has every required filename for all six. The fresh Sonnet repeats are included in the structured Sonnet total.

| Comparison | Baseline | Alternative | Alternative faster | Speed ratio | Complete baseline | Complete alternative | Fully cited baseline | Fully cited alternative |
|---|---|---|---:|---:|---:|---:|---:|---:|
| Live Sonnet, serial vs parallel | SS-serial | SS-never | 19/20 | 1.64 | 18/20 | 18/20 | 10/20 | 12/20 |
| Live Sonnet, ordinary vs parallel | S-pi | SS-never | 0/20 | 0.22 | 18/20 | 18/20 | 5/20 | 12/20 |
| Sonnet, structured requests | S-pi | SS-direct | 20/20 | 2.01 | 18/20 | 20/20 | 18/20 | 20/20 |
| Sonnet, fresh repeats only | S-pi | SS-direct | 10/10 | 2.05 | 10/10 | 10/10 | 10/10 | 10/10 |
| Nano, structured requests | N-pi | SN-direct | 8/10 | 1.23 | 10/10 | 10/10 | 9/10 | 10/10 |
| Same requests, direct Nano vs direct Sonnet | SN-direct | SS-direct | 10/10 | 1.29 | 10/10 | 10/10 | 10/10 | 10/10 |
| Sonnet, knowledge checklist with vs without follow-ups | SS-cover | SS-once | 5/5 | 2.07 | 5/5 | 5/5 | 5/5 | 5/5 |

## Where the model calls went

The same 20 live Sonnet requests in each configuration. Follow-up counts include calls to use tools while investigating a gap. Synthesis includes the first review and any final combination of findings.

| Configuration | Purpose | Runs using it | Calls | Tokens | Est. USD |
|---|---|---:|---:|---:|---:|
| S-pi | pi | 20 | 85 | 259,257 | 0.35864 |
| SS-serial | planning | 20 | 20 | 40,433 | 0.21266 |
| SS-serial | worker | 20 | 277 | 1,008,514 | 1.08693 |
| SS-serial | follow-up | 19 | 159 | 483,075 | 0.64168 |
| SS-serial | synthesis | 20 | 40 | 96,664 | 0.32332 |
| SS-never | planning | 20 | 20 | 40,407 | 0.21240 |
| SS-never | worker | 20 | 278 | 895,036 | 0.98125 |
| SS-never | follow-up | 19 | 205 | 573,745 | 0.79960 |
| SS-never | synthesis | 20 | 39 | 102,768 | 0.34822 |
| SS-auto | planning | 20 | 20 | 40,720 | 0.21137 |
| SS-auto | worker | 20 | 284 | 887,010 | 0.93465 |
| SS-auto | follow-up | 20 | 205 | 550,146 | 0.69991 |
| SS-auto | synthesis | 20 | 40 | 94,717 | 0.31432 |
| SS-always | planning | 20 | 20 | 40,644 | 0.21477 |
| SS-always | worker | 20 | 280 | 889,930 | 0.99063 |
| SS-always | retry | 1 | 4 | 10,873 | 0.01173 |
| SS-always | follow-up | 19 | 199 | 566,181 | 0.68252 |
| SS-always | synthesis | 20 | 39 | 93,061 | 0.30363 |

## When incident leads arrived

Each plan assigned two workers to use a release or cause code. The counts below classify each of those workers by its first board delivery relative to its first explicit read of `engine.log`. Search can also reveal the code. A delivery alone does not prove the recipient used it.

| Configuration | Recipients | No delivery | After reading | Before reading | Delivered without a read |
|---|---:|---:|---:|---:|---:|
| SS-handoff | 10 | 10 | 0 | 0 | 0 |
| SS-post | 10 | 9 | 0 | 0 | 1 |
| SS-split | 10 | 10 | 0 | 0 | 0 |
| SS-narrow | 10 | 10 | 0 | 0 | 0 |
| SS-narrowpost | 10 | 5 | 3 | 1 | 1 |
| SS-narrowstage | 10 | 10 | 0 | 0 | 0 |

## assignments

| Configuration | Runs | Correct | With full sources | Median s | Calls | Tokens | Est. USD | Board runs | Posts | Deliveries | Repeat reads |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| SN-direct | 1 | 6/6 | 6/6 | 11.30 | 10 | 13,174 | 0.00666 | 0 | 0 | 0 | 2 |
| SN-explicit | 1 | 6/6 | 6/6 | 49.96 | 26 | 47,101 | 0.04226 | 0 | 0 | 0 | 17 |
| SS-direct | 1 | 6/6 | 0/6 | 7.96 | 10 | 20,434 | 0.02746 | 0 | 0 | 0 | 2 |
| SS-explicit | 1 | 6/6 | 6/6 | 28.15 | 24 | 52,465 | 0.08389 | 0 | 0 | 0 | 11 |
| SS-explicitboard | 1 | 6/6 | 6/6 | 25.85 | 26 | 61,711 | 0.09424 | 1 | 0 | 0 | 11 |

[Raw inventory results](../../benchmark/domains/assignments.jsonl) · Seeds 11

## bid_repeat

| Configuration | Runs | Correct | With full sources | Median s | Calls | Tokens | Est. USD | Board runs | Posts | Deliveries | Repeat reads |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| S-pi | 5 | 30/30 | 30/30 | 25.47 | 35 | 150,408 | 0.22672 | 0 | 0 | 0 | 0 |
| SS-direct | 5 | 30/30 | 30/30 | 12.70 | 78 | 199,293 | 0.26662 | 0 | 0 | 0 | 0 |

[Raw named_bids results](../../benchmark/domains/bid_repeat.jsonl) · Seeds 163, 181, 211, 251, 269

## bids

| Configuration | Runs | Correct | With full sources | Median s | Calls | Tokens | Est. USD | Board runs | Posts | Deliveries | Repeat reads |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| S-pi | 5 | 24/30 | 24/30 | 24.13 | 35 | 150,141 | 0.22673 | 0 | 0 | 0 | 0 |
| SS-auto | 5 | 21/30 | 21/30 | 49.30 | 163 | 522,893 | 0.82377 | 5 | 0 | 0 | 207 |
| SS-direct | 5 | 30/30 | 30/30 | 11.68 | 75 | 193,741 | 0.26467 | 0 | 0 | 0 | 0 |
| SS-separate | 5 | 30/30 | 30/30 | 33.76 | 79 | 200,949 | 0.26011 | 0 | 0 | 0 | 0 |

[Raw named_bids results](../../benchmark/domains/bids.jsonl) · Seeds 61, 79, 97, 113, 137

## bids_nano

| Configuration | Runs | Correct | With full sources | Median s | Calls | Tokens | Est. USD | Board runs | Posts | Deliveries | Repeat reads |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| N-pi | 5 | 30/30 | 24/30 | 24.22 | 48 | 155,310 | 0.03642 | 0 | 0 | 0 | 30 |
| SN-direct | 5 | 30/30 | 30/30 | 15.10 | 81 | 147,305 | 0.05644 | 0 | 0 | 0 | 25 |

[Raw named_bids results](../../benchmark/domains/bids_nano.jsonl) · Seeds 61, 79, 97, 113, 137

## coverage

| Configuration | Runs | Correct | With full sources | Median s | Calls | Tokens | Est. USD | Board runs | Posts | Deliveries | Repeat reads |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| SN-guided | 5 | 24/30 | 24/30 | 100.41 | 245 | 738,480 | 0.34773 | 5 | 0 | 0 | 176 |
| SS-auto | 5 | 26/30 | 26/30 | 34.40 | 165 | 456,978 | 0.49966 | 5 | 0 | 0 | 29 |
| SS-cover | 5 | 30/30 | 30/30 | 37.89 | 172 | 489,130 | 0.50815 | 5 | 0 | 0 | 31 |
| SS-guided | 5 | 30/30 | 30/30 | 33.12 | 145 | 405,113 | 0.42460 | 5 | 0 | 0 | 23 |

[Raw knowledge results](../../benchmark/domains/coverage.jsonl) · Seeds 11, 29, 47, 61, 79

## docrefs

| Configuration | Runs | Correct | With full sources | Median s | Calls | Tokens | Est. USD | Board runs | Posts | Deliveries | Repeat reads |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| N-pirefs | 3 | 18/18 | 15/18 | 13.71 | 12 | 21,407 | 0.00851 | 0 | 0 | 0 | 12 |
| S-pirefs | 3 | 18/18 | 3/18 | 6.07 | 9 | 20,603 | 0.03156 | 0 | 0 | 0 | 0 |
| SN-cite | 3 | 16/18 | 12/18 | 60.52 | 97 | 150,625 | 0.14767 | 0 | 0 | 0 | 88 |
| SN-citeboard | 3 | 17/18 | 11/18 | 55.83 | 86 | 143,349 | 0.13595 | 3 | 0 | 0 | 76 |
| SN-focus | 3 | 18/18 | 13/18 | 53.51 | 99 | 147,747 | 0.13121 | 0 | 0 | 0 | 85 |
| SN-lead | 3 | 18/18 | 13/18 | 50.67 | 92 | 154,996 | 0.13428 | 3 | 0 | 0 | 87 |
| SS-cite | 3 | 18/18 | 6/18 | 33.06 | 70 | 157,715 | 0.25351 | 0 | 0 | 0 | 57 |
| SS-lead | 3 | 18/18 | 9/18 | 29.61 | 75 | 180,030 | 0.26820 | 3 | 0 | 0 | 78 |

[Raw documents results](../../benchmark/domains/docrefs.jsonl) · Seeds 11, 29, 47

## docs

| Configuration | Runs | Correct | With full sources | Median s | Calls | Tokens | Est. USD | Board runs | Posts | Deliveries | Repeat reads |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| N-pi | 3 | 18/18 | 9/18 | 8.07 | 11 | 18,180 | 0.00677 | 0 | 0 | 0 | 0 |
| NN-auto | 3 | 14/18 | 9/18 | 25.08 | 69 | 101,715 | 0.04180 | 0 | 0 | 0 | 61 |
| NN-never | 3 | 12/18 | 9/18 | 26.68 | 65 | 98,949 | 0.04513 | 0 | 0 | 0 | 78 |
| S-pi | 3 | 18/18 | 0/18 | 5.67 | 9 | 20,114 | 0.03386 | 0 | 0 | 0 | 0 |
| SN-always | 3 | 18/18 | 13/18 | 50.55 | 94 | 161,082 | 0.13749 | 3 | 0 | 0 | 127 |
| SN-auto | 3 | 18/18 | 15/18 | 55.04 | 82 | 150,123 | 0.13597 | 3 | 0 | 0 | 135 |
| SN-never | 3 | 18/18 | 9/18 | 53.74 | 85 | 141,175 | 0.12611 | 0 | 0 | 0 | 124 |
| SN-serial | 3 | 18/18 | 12/18 | 125.27 | 96 | 161,689 | 0.14459 | 0 | 0 | 0 | 163 |
| SS-always | 3 | 18/18 | 8/18 | 26.50 | 68 | 158,446 | 0.21519 | 3 | 0 | 0 | 40 |
| SS-auto | 3 | 18/18 | 12/18 | 27.92 | 73 | 166,709 | 0.23922 | 3 | 0 | 0 | 34 |
| SS-never | 3 | 18/18 | 11/18 | 29.39 | 71 | 157,346 | 0.24655 | 0 | 0 | 0 | 39 |
| SS-serial | 3 | 18/18 | 7/18 | 45.06 | 66 | 145,362 | 0.22479 | 0 | 0 | 0 | 57 |

[Raw documents results](../../benchmark/domains/docs.jsonl) · Seeds 11, 29, 47

## incident

| Configuration | Runs | Correct | With full sources | Median s | Calls | Tokens | Est. USD | Board runs | Posts | Deliveries | Repeat reads |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| S-pi | 3 | 18/18 | 8/18 | 6.54 | 12 | 25,807 | 0.02913 | 0 | 0 | 0 | 0 |
| SS-always | 3 | 18/18 | 9/18 | 37.04 | 80 | 241,645 | 0.34762 | 3 | 0 | 0 | 46 |
| SS-auto | 3 | 18/18 | 8/18 | 31.31 | 82 | 204,838 | 0.26024 | 3 | 0 | 0 | 48 |
| SS-never | 3 | 17/18 | 8/18 | 41.05 | 93 | 229,683 | 0.30175 | 0 | 0 | 0 | 45 |
| SS-serial | 3 | 18/18 | 10/18 | 51.18 | 68 | 165,049 | 0.23827 | 0 | 0 | 0 | 40 |

[Raw incident results](../../benchmark/domains/incident.jsonl) · Seeds 11, 29, 47

## incident_fixed

| Configuration | Runs | Correct | With full sources | Median s | Calls | Tokens | Est. USD | Board runs | Posts | Deliveries | Repeat reads |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| SS-handoff | 5 | 30/30 | 15/30 | 41.28 | 142 | 357,515 | 0.48341 | 0 | 0 | 0 | 96 |
| SS-post | 5 | 30/30 | 16/30 | 32.45 | 152 | 397,369 | 0.45835 | 5 | 5 | 1 | 54 |
| SS-split | 5 | 30/30 | 15/30 | 26.31 | 157 | 365,398 | 0.46455 | 0 | 0 | 0 | 78 |

[Raw incident results](../../benchmark/domains/incident_fixed.jsonl) · Seeds 11, 29, 47, 61, 79

## incident_refs

| Configuration | Runs | Correct | With full sources | Median s | Calls | Tokens | Est. USD | Board runs | Posts | Deliveries | Repeat reads |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| S-pirefs | 3 | 18/18 | 10/18 | 7.48 | 12 | 26,707 | 0.03211 | 0 | 0 | 0 | 0 |
| SS-cite | 3 | 18/18 | 9/18 | 37.18 | 81 | 200,129 | 0.28343 | 0 | 0 | 0 | 50 |
| SS-citeboard | 3 | 18/18 | 8/18 | 41.10 | 93 | 243,034 | 0.31837 | 3 | 0 | 0 | 52 |
| SS-lead | 3 | 18/18 | 9/18 | 34.29 | 82 | 212,209 | 0.28365 | 3 | 0 | 0 | 43 |

[Raw incident results](../../benchmark/domains/incident_refs.jsonl) · Seeds 11, 29, 47

## inventory

| Configuration | Runs | Correct | With full sources | Median s | Calls | Tokens | Est. USD | Board runs | Posts | Deliveries | Repeat reads |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| N-pi | 3 | 18/18 | 18/18 | 14.15 | 10 | 20,580 | 0.00988 | 0 | 0 | 0 | 0 |
| S-pi | 3 | 17/18 | 0/18 | 12.64 | 11 | 29,165 | 0.06837 | 0 | 0 | 0 | 0 |
| SN-ledger | 3 | 15/18 | 15/18 | 57.87 | 66 | 142,992 | 0.16484 | 0 | 0 | 0 | 64 |
| SN-ledgerauto | 3 | 18/18 | 18/18 | 70.82 | 86 | 188,851 | 0.18523 | 3 | 0 | 0 | 54 |
| SN-never | 3 | 14/18 | 14/18 | 66.03 | 69 | 140,375 | 0.15090 | 0 | 0 | 0 | 71 |
| SS-always | 3 | 18/18 | 0/18 | 32.27 | 58 | 166,387 | 0.33685 | 3 | 0 | 0 | 43 |
| SS-auto | 3 | 18/18 | 18/18 | 41.92 | 83 | 227,537 | 0.39501 | 3 | 0 | 0 | 34 |
| SS-ledger | 3 | 18/18 | 12/18 | 48.90 | 59 | 154,399 | 0.32864 | 0 | 0 | 0 | 33 |
| SS-never | 3 | 18/18 | 6/18 | 42.52 | 76 | 195,538 | 0.40766 | 0 | 0 | 0 | 38 |
| SS-serial | 3 | 18/18 | 6/18 | 73.07 | 64 | 167,725 | 0.35862 | 0 | 0 | 0 | 51 |

[Raw inventory results](../../benchmark/domains/inventory.jsonl) · Seeds 11, 29, 47

## inventory_cite

| Configuration | Runs | Correct | With full sources | Median s | Calls | Tokens | Est. USD | Board runs | Posts | Deliveries | Repeat reads |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| S-pirefs | 3 | 17/18 | 17/18 | 14.37 | 11 | 29,996 | 0.06645 | 0 | 0 | 0 | 0 |
| SS-separate | 3 | 18/18 | 0/18 | 23.35 | 34 | 69,663 | 0.08765 | 0 | 0 | 0 | 6 |
| SS-sourced | 3 | 18/18 | 0/18 | 9.11 | 33 | 67,451 | 0.09077 | 0 | 0 | 0 | 6 |

[Raw inventory results](../../benchmark/domains/inventory_cite.jsonl) · Seeds 11, 29, 47

## inventory_more

| Configuration | Runs | Correct | With full sources | Median s | Calls | Tokens | Est. USD | Board runs | Posts | Deliveries | Repeat reads |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| SS-direct | 2 | 12/12 | 0/12 | 8.52 | 22 | 45,013 | 0.05607 | 0 | 0 | 0 | 4 |
| SS-explicit | 2 | 12/12 | 12/12 | 28.75 | 50 | 114,193 | 0.20490 | 0 | 0 | 0 | 22 |
| SS-explicitboard | 2 | 12/12 | 6/12 | 30.15 | 52 | 131,674 | 0.22312 | 2 | 0 | 0 | 22 |

[Raw inventory results](../../benchmark/domains/inventory_more.jsonl) · Seeds 29, 47

## item_repeat

| Configuration | Runs | Correct | With full sources | Median s | Calls | Tokens | Est. USD | Board runs | Posts | Deliveries | Repeat reads |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| S-pi | 5 | 30/30 | 30/30 | 16.51 | 24 | 64,107 | 0.12945 | 0 | 0 | 0 | 0 |
| SS-direct | 5 | 30/30 | 30/30 | 8.10 | 53 | 110,184 | 0.15269 | 0 | 0 | 0 | 10 |

[Raw itemized results](../../benchmark/domains/item_repeat.jsonl) · Seeds 163, 181, 211, 251, 269

## itemized

| Configuration | Runs | Correct | With full sources | Median s | Calls | Tokens | Est. USD | Board runs | Posts | Deliveries | Repeat reads |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| S-pi | 5 | 30/30 | 30/30 | 15.64 | 22 | 59,299 | 0.12122 | 0 | 0 | 0 | 0 |
| SS-direct | 5 | 30/30 | 30/30 | 8.36 | 53 | 110,127 | 0.14689 | 0 | 0 | 0 | 10 |
| SS-separate | 5 | 30/30 | 30/30 | 23.16 | 53 | 110,730 | 0.14555 | 0 | 0 | 0 | 10 |

[Raw itemized results](../../benchmark/domains/itemized.jsonl) · Seeds 11, 29, 47, 61, 79

## items_nano

| Configuration | Runs | Correct | With full sources | Median s | Calls | Tokens | Est. USD | Board runs | Posts | Deliveries | Repeat reads |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| N-pi | 5 | 30/30 | 30/30 | 12.14 | 16 | 32,622 | 0.01589 | 0 | 0 | 0 | 0 |
| SN-direct | 5 | 30/30 | 30/30 | 10.25 | 48 | 66,613 | 0.03432 | 0 | 0 | 0 | 27 |

[Raw itemized results](../../benchmark/domains/items_nano.jsonl) · Seeds 11, 29, 47, 61, 79

## knowledge

| Configuration | Runs | Correct | With full sources | Median s | Calls | Tokens | Est. USD | Board runs | Posts | Deliveries | Repeat reads |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| N-pi | 3 | 18/18 | 18/18 | 12.60 | 16 | 49,903 | 0.01169 | 0 | 0 | 0 | 0 |
| S-pi | 3 | 18/18 | 18/18 | 11.99 | 20 | 62,651 | 0.07447 | 0 | 0 | 0 | 3 |
| SN-never | 3 | 12/18 | 12/18 | 68.70 | 137 | 389,754 | 0.17942 | 0 | 0 | 0 | 95 |
| SN-search | 3 | 18/18 | 18/18 | 83.91 | 151 | 461,201 | 0.19443 | 0 | 0 | 0 | 90 |
| SN-searchauto | 3 | 18/18 | 18/18 | 75.37 | 99 | 264,101 | 0.14411 | 3 | 0 | 0 | 59 |
| SS-always | 3 | 18/18 | 18/18 | 37.42 | 112 | 312,831 | 0.32504 | 3 | 0 | 0 | 18 |
| SS-auto | 3 | 10/18 | 10/18 | 33.97 | 99 | 284,475 | 0.32029 | 3 | 0 | 0 | 14 |
| SS-never | 3 | 18/18 | 18/18 | 43.94 | 99 | 281,347 | 0.33712 | 0 | 0 | 0 | 26 |
| SS-search | 3 | 14/18 | 14/18 | 38.56 | 93 | 297,271 | 0.35572 | 0 | 0 | 0 | 36 |
| SS-serial | 3 | 18/18 | 18/18 | 78.33 | 101 | 282,086 | 0.33950 | 0 | 0 | 0 | 24 |

[Raw knowledge results](../../benchmark/domains/knowledge.jsonl) · Seeds 11, 29, 47

## narrow

| Configuration | Runs | Correct | With full sources | Median s | Calls | Tokens | Est. USD | Board runs | Posts | Deliveries | Repeat reads |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| SS-narrow | 5 | 30/30 | 12/30 | 28.17 | 115 | 254,568 | 0.35177 | 0 | 0 | 0 | 30 |
| SS-narrowpost | 5 | 30/30 | 10/30 | 27.21 | 120 | 301,947 | 0.33478 | 5 | 6 | 5 | 22 |
| SS-narrowstage | 5 | 30/30 | 13/30 | 37.96 | 117 | 263,210 | 0.36436 | 0 | 0 | 0 | 24 |

[Raw incident results](../../benchmark/domains/narrow.jsonl) · Seeds 11, 29, 47, 61, 79

## one_pass

| Configuration | Runs | Correct | With full sources | Median s | Calls | Tokens | Est. USD | Board runs | Posts | Deliveries | Repeat reads |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| SS-once | 5 | 30/30 | 30/30 | 19.12 | 104 | 281,244 | 0.27786 | 5 | 0 | 0 | 5 |

[Raw knowledge results](../../benchmark/domains/one_pass.jsonl) · Seeds 11, 29, 47, 61, 79

## reports

| Configuration | Runs | Correct | With full sources | Median s | Calls | Tokens | Est. USD | Board runs | Posts | Deliveries | Repeat reads |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| S-pi | 3 | 15/18 | 15/18 | 7.00 | 14 | 77,934 | 0.09165 | 0 | 0 | 0 | 0 |
| SS-always | 3 | 18/18 | 18/18 | 29.67 | 103 | 406,457 | 0.45104 | 3 | 0 | 0 | 19 |
| SS-auto | 3 | 18/18 | 18/18 | 29.74 | 89 | 371,708 | 0.40591 | 3 | 0 | 0 | 16 |
| SS-direct | 3 | 18/18 | 18/18 | 8.84 | 41 | 153,600 | 0.13286 | 0 | 0 | 0 | 1 |
| SS-explicit | 3 | 18/18 | 18/18 | 23.03 | 92 | 294,879 | 0.35437 | 0 | 0 | 0 | 10 |
| SS-guided | 3 | 16/18 | 16/18 | 32.95 | 85 | 316,400 | 0.35060 | 3 | 0 | 0 | 6 |
| SS-never | 3 | 12/18 | 12/18 | 39.38 | 100 | 495,174 | 0.55471 | 0 | 0 | 0 | 16 |
| SS-serial | 3 | 16/18 | 16/18 | 58.17 | 102 | 635,490 | 0.64363 | 0 | 0 | 0 | 28 |

[Raw reports results](../../benchmark/domains/reports.jsonl) · Seeds 11, 29, 47

## shortlist

| Configuration | Runs | Correct | With full sources | Median s | Calls | Tokens | Est. USD | Board runs | Posts | Deliveries | Repeat reads |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| S-pi | 3 | 8/18 | 3/18 | 25.38 | 21 | 89,443 | 0.13824 | 0 | 0 | 0 | 0 |
| SS-always | 3 | 10/18 | 5/18 | 32.80 | 81 | 220,870 | 0.33627 | 3 | 0 | 0 | 20 |
| SS-auto | 3 | 9/18 | 9/18 | 42.86 | 74 | 257,243 | 0.38742 | 3 | 0 | 0 | 67 |
| SS-direct | 3 | 9/18 | 6/18 | 12.25 | 45 | 115,747 | 0.15095 | 0 | 0 | 0 | 0 |
| SS-explicit | 3 | 9/18 | 9/18 | 27.93 | 92 | 228,083 | 0.31305 | 0 | 0 | 0 | 40 |
| SS-never | 3 | 9/18 | 6/18 | 52.23 | 85 | 298,622 | 0.51726 | 0 | 0 | 0 | 171 |
| SS-separate | 3 | 9/18 | 5/18 | 36.48 | 49 | 122,184 | 0.16001 | 0 | 0 | 0 | 0 |

[Raw shortlist results](../../benchmark/domains/shortlist.jsonl) · Seeds 11, 29, 47

## verify

| Configuration | Runs | Correct | With full sources | Median s | Calls | Tokens | Est. USD | Board runs | Posts | Deliveries | Repeat reads |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| S-pi | 5 | 30/30 | 0/30 | 8.80 | 19 | 43,586 | 0.06115 | 0 | 0 | 0 | 0 |
| SS-always | 5 | 30/30 | 30/30 | 37.77 | 121 | 314,923 | 0.52753 | 5 | 0 | 0 | 49 |
| SS-auto | 5 | 30/30 | 24/30 | 37.63 | 123 | 317,326 | 0.53959 | 5 | 1 | 0 | 45 |
| SS-cite | 5 | 30/30 | 30/30 | 33.82 | 97 | 232,151 | 0.44089 | 0 | 0 | 0 | 48 |
| SS-never | 5 | 30/30 | 30/30 | 35.86 | 103 | 252,868 | 0.49368 | 0 | 0 | 0 | 60 |
| SS-redundant | 5 | 30/30 | 18/30 | 40.06 | 112 | 279,487 | 0.58142 | 0 | 0 | 0 | 123 |
| SS-serial | 5 | 28/30 | 28/30 | 53.52 | 95 | 232,974 | 0.45977 | 0 | 0 | 0 | 71 |

[Raw verification results](../../benchmark/domains/verify.jsonl) · Seeds 11, 29, 47, 61, 79

## verify_nano

| Configuration | Runs | Correct | With full sources | Median s | Calls | Tokens | Est. USD | Board runs | Posts | Deliveries | Repeat reads |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| N-pi | 3 | 18/18 | 18/18 | 9.30 | 9 | 15,957 | 0.00697 | 0 | 0 | 0 | 0 |
| N-pirefs | 3 | 18/18 | 18/18 | 16.71 | 12 | 24,878 | 0.01259 | 0 | 0 | 0 | 0 |
| SN-never | 3 | 18/18 | 18/18 | 45.39 | 65 | 108,643 | 0.13193 | 0 | 0 | 0 | 85 |
| SN-redundant | 3 | 18/18 | 18/18 | 46.12 | 71 | 120,576 | 0.15543 | 0 | 0 | 0 | 88 |

[Raw verification results](../../benchmark/domains/verify_nano.jsonl) · Seeds 11, 29, 47

## verify_refs

| Configuration | Runs | Correct | With full sources | Median s | Calls | Tokens | Est. USD | Board runs | Posts | Deliveries | Repeat reads |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| S-pirefs | 5 | 30/30 | 18/30 | 8.65 | 20 | 46,949 | 0.06756 | 0 | 0 | 0 | 0 |

[Raw verification results](../../benchmark/domains/verify_refs.jsonl) · Seeds 11, 29, 47, 61, 79
