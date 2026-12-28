# Selective Sonnet review of Nano answers

We compared seven ways to finish the same ten all-Nano research runs. Eight drafts came from the [optimization experiments](nano-optimization.md) and two came from a [new six-question set](../../benchmark/nano_new_cases.py) run with brief and plain prompts. Each run used six workers, three slots and sharing off. We made 31 live review calls against the same project files. Each policy reuses the same recorded calls where applicable.

## Results

Totals include the original runs. Seconds are the sum of recorded draft times and sequential API request durations. This replay excludes integration overhead and does not measure an installed escalation feature. Estimated costs use the [same rates](nano-matrix.md) as before.

| Policy | Facts /120 | Seconds | Tokens | Calls | Sonnet calls | USD | Under 250 words |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original drafts | 116 | 231.24 | 337,136 | 108 | 0 | 0.11788 | 9/10 |
| Apply Nano review | 118 | 311.91 | 403,369 | 118 | 0 | 0.14560 | 9/10 |
| Nano flags, Sonnet reviews draft | 116 | 329.30 | 442,674 | 122 | 4 | 0.23436 | 9/10 |
| Nano flags, Sonnet answers independently | 118 | 317.00 | 438,617 | 122 | 4 | 0.21831 | 9/10 |
| Text rule, Sonnet reviews draft | 114 | 251.82 | 397,525 | 115 | 7 | 0.25079 | 10/10 |
| Text rule, Sonnet answers independently | 119 | 244.58 | 391,809 | 115 | 7 | 0.23518 | 10/10 |
| Sonnet reviews every draft | 114 | 264.49 | 420,253 | 118 | 10 | 0.30297 | 10/10 |

The [review prompt](../../benchmark/nano_escalate.py) requested complete replacement lines for material errors. A flagged draft had at least one suggested correction. When Sonnet reviewed a flagged draft its decision superseded Nano's proposed fixes. Independent calls received the original six questions, selected numbers and source files, with the draft withheld. They answered only the selected numbers in one call per draft. All proposed lines replaced the original lines in full.

The [text rule](../../benchmark/nano_direct.py) matches selected JavaScript operators, uncertainty words and incomplete-looking Git commands. It selected 14 of 60 answers across seven drafts. It was designed after seeing the first eight drafts. Both new drafts already had all 12 facts and triggered unnecessary calls. Its measured gain is exploratory and may not transfer to other tasks.

## Manual grading

Each question earns two points under the earlier keys or the new set's inline key. We checked all changed answers against the source. A point measures a requested fact, so additional inaccurate details can remain.

- The drafts lost a point for an inverted rationale condition, one for missing an additional creation conflict and two for omitting the Git subcommand in repeated answers.
- Nano corrected the creation conflict and one incomplete Git command. Two other flags concerned answers already earning both points. Independent Sonnet answers on these same flags earned the same total.
- Sonnet reviewing full drafts missed all four errors. Its only suggested line added backslash handling but dropped both traversal and symlink checks. Applying it cost two points. This is a failure of the whole-line replacement protocol as well as the response.
- Independent Sonnet answers selected by the text rule corrected the four misses. One replacement wrongly described a second occurrence check as using `lastIndexOf`. The code calls `indexOf` again from the next offset, so we deducted that point. Another replacement cited a nonexistent `e.edit.oldText` expression but correctly gave the required type and length. One answer conflated a missing match with ambiguity while identifying the second-match test.

For this sample the extra Nano review was cheapest per recovered point but added about eight seconds per draft. Direct independent answers added about 1.3 seconds per draft and roughly doubled cost. Keep these as experiments pending evaluation on unrelated repositories with the rule fixed in advance.

## Reproduction

Use the local Pi and LiteLLM setup from the preceding comparison. The runners resume saved records by ID. Keep the eight original draft inputs unchanged. For fresh measurements use a separate working copy without the new details and review outputs. Run from the repository root.

```bash
python3 -B benchmark/nano_new_cases.py
python3 -B benchmark/nano_escalate.py
python3 -B benchmark/nano_independent.py
python3 -B benchmark/nano_direct.py
python3 -B benchmark/analyze_nano_escalate.py
```

The last command runs offline. It verifies model IDs, selected questions, token counts and prices, and reconstructs answers for manual grading. Saved outputs include [new drafts](../../benchmark/nano_opt_details.jsonl), [full reviews](../../benchmark/nano_escalate.jsonl), [Nano-selected responses](../../benchmark/nano_independent.jsonl) and [rule-selected responses](../../benchmark/nano_direct.jsonl).
