# Configuration B with a local parent and Sonnet workers

Two fresh runs used local MiniCPM5 15B Q5 for planning and synthesis and LiteLLM claude-sonnet-5 for workers. Per-call traces and Pi model totals agree on all 56 worker calls and four parent calls. Each run used a temporary profile, six workers, three parallel slots, a 32,768-token context and a 4,096-token output cap. Sharing was disabled. The project-relative checks, reporting rules and [grading key](transfer.md#grading-key) match the saved [A](integrated.md) and [D](sonnet.md) trials.

| Task | Time | Calls | Tools | Tokens | Estimated API cost | Words | Facts |
|---|---:|---:|---:|---:|---:|---:|---:|
| Documentation | 107.64 s | 33 | 29 | 113,244 | $0.1374 | 141 | 12/12 |
| Implementation | 59.88 s | 27 | 19 | 57,806 | $0.0884 | 145 | 12/12 |

| Configuration | Seconds | Model calls | Tool calls | Cached input | Total tokens | Estimated API cost | Required facts |
|---|---:|---:|---:|---:|---:|---:|---:|
| A · All local | 505.63 | 44 | 41 | 32,902 | 97,783 | $0 | 24/24 |
| B · Local parent, Sonnet workers | 167.52 | 60 | 48 | 98,100 | 171,050 | $0.226 | 24/24 |
| D · All Sonnet | 65.79 | 43 | 24 | 37,838 | 105,154 | $0.224 | 24/24 |

The mixed runs took 66.9% less time than A and 2.55 times as long as D. They saved about $0.037 on implementation versus D but added about $0.039 on documentation. Costs use Pi's configured rates and exclude local compute. These are estimates from one run per task and configuration, with fresh plans and varying caches. The small net cost difference does not establish a pricing advantage.

On documentation the local parent asked every worker to research both package.json and README.md, with several assignments also asking about implementation details. Sonnet's earlier plan divided the files by question. Configuration B made 29 tool calls versus 10 in D. Cached reads account for 60,262 of B's 65,896 additional reported tokens across both tasks.

Both mixed batches went to review because the reports did not meet the JSON requirement. There were no retries or follow-ups. The parent covered every requested fact within the length limit, but cited README line 14 for the extension entry point instead of line 23 and described the group merging in assignPatchOwners as union-find. The code merges overlapping sets directly.

## Reproduction

Inspect the [answers and per-model breakdown](../../benchmark/mixed_results.json) or run `python3 -B benchmark/analyze_mixed.py` offline. To replace the B traces, `python3 -B benchmark/mixed.py` requires the local server on port 8081 and Pi's configured LiteLLM account. It sends assignments and worker-selected file contents to the provider and can incur charges. Regrade new answers manually.
