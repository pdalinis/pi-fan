# Configuration D with Sonnet

Pi recorded litellm/claude-sonnet-5 as the only model in all 43 calls, including planning, workers, follow-up and final synthesis. These are fresh end-to-end runs against the two [grading sets](transfer.md#grading-key). The comparator is the saved [revised MiniCPM benchmark](integrated.md), with the same project-relative file checks, six workers, three slots, sharing disabled, 32,768-token configured context and 4,096-token generation limit. Each task ran once per configuration. The two providers use different infrastructure, tokenizers and caching.

| Task | Model | Seconds | Calls | Tools | Tokens | Words | Facts | Estimated USD |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Documentation | MiniCPM | 162.24 | 20 | 21 | 42,038 | 139 | 12/12 | Local |
| Documentation | Sonnet | 32.58 | 20 | 10 | 47,918 | 104 | 12/12 | 0.0986 |
| Implementation | MiniCPM | 343.39 | 24 | 20 | 55,745 | 280 | 12/12 | Local |
| Implementation | Sonnet | 33.21 | 23 | 14 | 57,236 | 233 | 12/12 | 0.1249 |

Sonnet took 65.79 seconds versus 505.63 seconds. Input excluding cache increased from 51,114 to 57,146 tokens and cache reads from 32,902 to 37,838. Output decreased from 13,767 to 10,170. Total reported tokens increased 7.5%. Costs are estimates from Pi's configured model rates. Neither run reported a provider-billed cost.

All twelve Sonnet workers finished. The documentation worker initially missed the history threshold and recovered on follow-up. Both answers covered all required checks and fit the word budget. One preliminary profile configuration attempt failed authentication before planning and is excluded.

The harness requested a strict schema on nine calls after file reads. No worker delivered a report in the required JSON format. Both cases used parent review, with two synthesis calls each. The trace does not establish where the schema was lost or ignored. Test schema handling through the configured provider separately before relying on direct assembly.

## Reproduction

The [comparison](../../benchmark/sonnet_results.json) can be regenerated offline with `python3 -B benchmark/analyze_sonnet.py`. Running `python3 -B benchmark/sonnet.py` replaces the Sonnet traces and uses the configured LiteLLM account. This sends the benchmark prompts and worker-selected file content to that provider and can incur charges. Grade new answers manually.
