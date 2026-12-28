# Worker sharing pilot

Run `python3 benchmark/team_board.py > benchmark/team_board.jsonl` from the repository root with Pi installed and MiniCPM5 15B Q5 on localhost port 8081. The harness runs the current extension in fresh Pi profiles against copies of three files from manual-test. An instrumented temporary copy records tool starts, the number of peer notes included in each request, and model usage. No external provider is needed.

Both conditions use two requested workers, two parallel slots, and the same model for planning, workers and synthesis. Each case uses identical prompt text with only the command flag changed. The planner chooses assignments independently. Time runs from RPC prompt submission through completion of the command, including planning and final review. Startup and grading are excluded. Server caches stay warm between runs. Order reverses for the second pair.

## Grading key

Score the final answer only. Award one point per correct item, zero for missing or contradictory claims. Record additional factual errors separately. Verify against the CLI, tests and README.

| Item | Overlapping investigation | Independent investigation |
| --- | --- | --- |
| 1 | Help requires exactly one argument, --help | Same help condition |
| 2 | Help prints usage and the stdin description | --help x reports Unknown argument: --help on stderr |
| 3 | Other nonempty argument lists reject the first argument | --help x exits 1 |
| 4 | --help extra exits 1 | Empty stdin prints 0 |
| 5 | --help extra reports Unknown argument: --help on stderr | Blank-line input is alpha\\n\\nbeta |
| 6 | README omits the mixed-argument case | Expected count is 3 |
| 7 | Tests cover standalone help and an unknown option | Tests omit help exit status |
| 8 | Tests omit mixed arguments | Tests omit mixed arguments |

The directed case uses the overlapping key. It was added after the first shared trial to elicit a post. Both sides receive the same conditional instruction to post if the tool is available. This is an exploratory check. A wrong claim outside the eight checks is flagged separately. For mixed arguments, credit requires an explicit example or equivalent unambiguous explanation. A generic unknown-argument placeholder alone earns no credit for the specific stderr text.

## Results

Pi 1.10.0 with the working tree at 878b786 plus local changes. The local server had four slots. Each row is a single trial. Stage time measures the workers together, excluding planning and synthesis. Reported total tokens include cached reads. The input column excludes cached tokens. The last column counts board lookups without an update, posts, and requests containing a peer note, in that order.

| Case | Sharing | Checks | Total s | Stage s | Calls | Input | Output | Cache read | Total tokens | Tools | Reads | Board |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Overlap | On | 7/8 | 142.54 | 73.02 | 13 | 7,394 | 4,779 | 18,437 | 30,610 | 20 | 10 | 1/0/0 |
| Overlap | Off | 5/8 | 114.68 | 73.57 | 13 | 5,857 | 3,694 | 21,810 | 31,361 | 20 | 11 | 0/0/0 |
| Independent | Off | 6/8 | 170.07 | 32.09 | 9 | 2,409 | 5,702 | 9,580 | 17,691 | 9 | 4 | 0/0/0 |
| Independent | On | 8/8 | 92.17 | 46.39 | 11 | 2,263 | 3,312 | 14,249 | 19,824 | 11 | 4 | 0/0/0 |
| Directed | On | 7/8 | 376.74 | 252.45 | 38 | 18,228 | 11,284 | 88,558 | 118,070 | 55 | 31 | 2/9/12 |
| Directed | Off | 5/8 | 202.63 | 100.87 | 15 | 6,267 | 6,655 | 19,158 | 32,080 | 20 | 11 | 0/0/0 |

Stage time includes 63.18 seconds of follow-ups for directed sharing. The board column counts post attempts, including oversized arguments. Two aborted calls in directed sharing and one in its baseline reported zero tokens, so totals may undercount work. Pi logged broken pipes on shutdown after results were collected during the first four trials. The harness now drains stdout on shutdown. All six records include the final message and matching usage totals.

## Interpretation

Across three pairs, sharing scored 22/24 versus 16/24. Mean time increased from 162.46 to 203.82 seconds (+25%). Total reported tokens rose from 81,132 to 168,504 (+108%), with cached reads accounting for most of the increase. Calls rose from 37 to 62. This small sample uses one model, one tiny project, and two variants of the same audit. There are no repeat trials per condition. Scores measure requested facts covered, not a general accuracy rate.

- **Overlap.** Both missed item 6. The baseline also missed 4 and 5, and incorrectly listed stdin counting as untested. The shared run checked the roster once. No notes were sent. Stage times were within a second, while synthesis generated 1,751 versus 917 tokens with sharing enabled.
- **Independent.** The baseline missed 2 and 8. Its synthesis hit 4,096 output tokens and ended mid-sentence. Sharing met all checks with zero board calls. The shared worker stage actually took 14.3 seconds longer. The faster final answer came from outside that stage.
- **Directed.** Both missed 6. The baseline also missed 3 and 5 because it never specified which argument appears in the error. It searched the project for team_board three times. Both runs retried after repeated reads. Sharing ended with one partial worker. Six of nine update attempts exceeded 320 characters. The first short post said only that investigation was underway. Twelve requests carried a peer note, including repeated delivery of that status. The later short factual posts produced no visible evidence of uptake in the other worker's answer. The final answer still questioned whether posting was available.

Keep sharing optional. Before enabling it by default, try a single short finding per worker, handle oversized notes without asking the model to rewrite them repeatedly, and skip posts when no peer can use them. Repeat with fixed assignments, multiple seeds and a larger repository. The difference in coverage here cannot be attributed to exchanging findings.

Raw answers, assignments, timing and usage are in [the JSONL trace](../../benchmark/team_board.jsonl). The [runner](../../benchmark/team_board.py) accepts optional case names: overlap, independent, directed.

## Directed retest with one-time delivery

The revised tool suggests 320 characters, accepts longer input and truncates at 1,024 Unicode code points. Each worker gets the latest changed note from each peer once. Run `python3 benchmark/team_board.py directed > benchmark/team_board_v2.jsonl` for this pair. The earlier results above describe the original 320-character validation rule.

| Sharing | Checks | Total s | Stage s | Calls | Input | Output | Cache read | Total tokens | Tools | Reads | Board |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| On | 7/8 | 296.92 | 110.45 | 14 | 6,592 | 9,225 | 20,624 | 36,441 | 20 | 10 | 1/1/0 |
| Off | 3/8 | 337.89 | 187.74 | 25 | 9,319 | 10,261 | 34,059 | 53,639 | 32 | 20 | 0/0/0 |

With sharing, both workers completed without recovery. The answer missed item 6. The sole post was 312 characters and arrived too late for another peer request. The first synthesis call generated 4,096 tokens and a second call generated 1,285. Without sharing, the final answer covered items 4, 7 and 8 but left the conflicting stderr claims unresolved. Recovery diagnostics are excluded from grading. One aborted call reported zero tokens. Stage time includes both follow-ups.

The revised shared run took 41 seconds less than the paired baseline and used 32% fewer reported tokens. Relative to the original shared trial, board calls fell from 11 to 2. This pair shows substantial run-to-run variation even in the unchanged baseline. It cannot establish a causal benefit from either change. The installed-package regression tests separately exercise a 591-character note, truncation at a Unicode boundary, delivery to queued and active workers, and one-time delivery of a replacement.

See the [retest trace](../../benchmark/team_board_v2.jsonl).
