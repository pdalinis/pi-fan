# Can an early file location save another worker a search?

In the [end-to-end pilot](auto-workers.md), workers made no voluntary posts. This follow-up gives one worker an early opportunity to discover an exact file path the other needs.

## Method

The [harness](../../benchmark/early_lead.py) builds three synthetic projects. Each has one active policy alias in a registry, 80 numbered rule files, an incident and an account. The account refers to the policy by alias. A fixed assignment sends the first worker to the registry and the second to the incident and its account. Both must verify the rule. The incident worker is invited to use an available matching path and otherwise find it independently. Neither waits. The final assignment asks for eight facts.

Both workers run concurrently. We used the same model throughout each run. The harness bypasses planning so assignment quality and planner cost are excluded. Elapsed seconds cover worker dispatch through final synthesis, including recovery and follow-ups. Fresh profiles and fixture copies isolate runs. Model servers may reuse caches. Each model saw three trials per condition, one per fixture. The original three conditions rotated order by fixture.

- **Off** uses no board.
- **Voluntary** exposes the existing team board. A worker can post a lead if it chooses.
- **Automatic** replaces the board tool with a [fixture-specific parser](../../benchmark/early_lead.js). After a successful read of the single registry record it offers the alias and project-relative rule path once on the peer's next model request. A grep alone does not trigger delivery. This validates the mapping syntax and leaves verification of the rule to the recipient.
- **Matched** is an exploratory follow-up added after observing early deliveries. The same parser holds the mapping until the recipient successfully reads an account with the matching policy alias. The recipient can continue searching while the mapping is unavailable. These trials ran last on each backend, outside the rotated comparison.

Each final answer gets one point for each correct active alias, rule path, attempt cap, delay, numeric account ID, account policy alias, attempt number and verdict. Round 1 exceeds the cap, round 2 equals it and round 3 falls below it. The score excludes formatting, length and incidental commentary. The [saved measurements](../../benchmark/early_lead.jsonl) include the answers, missed check numbers and the incident worker's ordered actions.

A direct read means a matching lead reached the incident worker before it requested the correct rule, it had already read the account by the time it requested the rule, the rule read succeeded and there was no earlier listing, find, grep or registry read by that worker. This is a conservative timing check. Tool order cannot prove which input the model relied on. We count lookup attempts both before the first target read and across the whole run, including follow-ups. The counts include directory listings and exclude board lookups, which are recorded separately.

## Reproduction

Use the same Pi setup as the end-to-end pilot. Run the two models in separate terminals. Sonnet uses the configured LiteLLM profile and incurs provider usage. Use fresh output paths for new trials. The runner resumes completed rows. For each backend, finish the first three conditions before running the matched variant.

```sh
python3 -B benchmark/early_lead.py local local.jsonl
python3 -B benchmark/early_lead.py local local-matched.jsonl --matched
python3 -B benchmark/early_lead.py sonnet sonnet.jsonl
python3 -B benchmark/early_lead.py sonnet sonnet-matched.jsonl --matched
python3 -B benchmark/analyze_early_lead.py --reduce local.jsonl local-matched.jsonl sonnet.jsonl sonnet-matched.jsonl > ungraded.jsonl
```

Add a sorted `missed` array to each row using the eight checks above. Run `python3 -B benchmark/analyze_early_lead.py graded.jsonl` to summarize. Without arguments the analyzer checks the saved dataset.

## Results

All 24 scored runs completed, and the incident worker successfully read the correct rule in every run. Each row totals three different fixtures. Seconds include synthesis. Tokens include cache reads. Lookups count the incident worker's searches and registry reads across the entire run. Direct reads and deliveries refer only to the incident worker.

| Model | Mode | Checks /24 | Seconds | Calls | Tokens | Leads delivered | Direct reads | Lookups |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| MiniCPM5 15B Q5 | Off | 24 | 140.27 | 26 | 38,076 | 0 | 0 | 9 |
| MiniCPM5 15B Q5 | Voluntary | 24 | 141.64 | 29 | 46,968 | 0 | 0 | 8 |
| MiniCPM5 15B Q5 | Automatic | 23 | 148.99 | 27 | 38,833 | 3 | 0 | 7 |
| MiniCPM5 15B Q5 | Matched | 24 | 156.89 | 28 | 40,391 | 3 | 0 | 9 |
| Sonnet 5 | Off | 24 | 47.62 | 40 | 80,740 | 0 | 0 | 13 |
| Sonnet 5 | Voluntary | 24 | 46.52 | 44 | 97,197 | 0 | 0 | 14 |
| Sonnet 5 | Automatic | 24 | 46.50 | 38 | 74,818 | 2 | 0 | 13 |
| Sonnet 5 | Matched | 24 | 44.42 | 39 | 76,860 | 3 | 1 | 10 |

The only missed fact was MiniCPM's first automatic answer, which used the file stem `a184` for the numeric account ID `184`. Both models correctly judged the cap boundary in every mode. Accuracy on this fixture leaves little room to improve.

- **Voluntary.** Four board lookups, one blank update attempt and no substantive posts. Compared with Off, reported tokens rose 23% for MiniCPM and 20% for Sonnet.
- **Automatic.** Three of five delivered leads arrived before the incident worker read the account. In one Sonnet trial the policy worker found the path with grep, so no successful registry read triggered publication. The automatic lead was a one-turn message and could disappear before the account was known.
- **Matched.** All six leads arrived. MiniCPM had already requested the registry alongside the account in all three trials. In the third Sonnet run the recipient went directly from the lead to the correct rule, then performed four additional lookups including a registry read. In the second Sonnet run delivery came after rule verification. Sonnet's summed time fell 6.7% versus Off, but median time rose from 11.76 to 13.06 seconds. The small sample and later execution order preclude attributing the difference to delivery timing.

An initial configuration inherited a six-worker count. The two unscored starts were interrupted before results were recorded. The harness now derives the count from the fixed tasks and rejects trials with planning calls. Only complete two-worker runs contribute to the tables.

Keep sharing opt-in. Delivery is possible, but these trials give little evidence that automatic leads reliably remove work. A useful follow-up would make verified mappings available during tool selection and measure redundant lookups after verification. Avoid generalizing the fixture-specific parser to arbitrary repositories without testing what data would pass between providers.
