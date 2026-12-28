# Direct assembly on new questions

We kept the [plain reporting prompt](../../benchmark/aligned.py) and the under-250-word rule from the [previous experiment](aligned.md). Two new sets have six questions each. The first concerns implementation and tests. The second covers package metadata and documented behavior. The latter asks about the board but does not enable it. These runs test parent routing, not communication between workers.

Local MiniCPM5 15B Q5 ran six isolated workers with three concurrent slots per set. Each worker received its primary source and one question. The current parent reviewed the same frozen reports with follow-ups disabled. Direct assembly preserves both findings, normalizes whitespace and adds numbering, punctuation and file paths. It sends missing, malformed, incomplete, overlong or incorrectly cited reports to review. Citation checks cover expected source paths and common inline reference patterns. They do not verify facts.

## Grading key

Score one point per check in the returned answer. Record unsupported details separately. A word count of 250 fails. Check the direct candidate even if the validator rejects it.

| Question | First check | Second check |
|---|---|---|
| Object extraction | First opening through last closing brace | Outside square brackets disqualify |
| Proposal fields | Nonblank string rationale | Array of edits |
| Git status | Diff exit 1 accepted | Other nonzero exits throw |
| Temporary directory | Under system temporary directory | Cleanup even on exception |
| Ownership | Earliest linked task owns edits | Other members become findings-only |
| Linked files test | Owner gets count-lines.js and README.md | Empty-input test task unchanged |
| Package | @pdalinis/pi-fan | Node 22.19.0 or later |
| Extension | ES modules | ./index.js |
| Board scope | Off by default | Same stage and batch |
| Note limits | Aim for 320 characters or fewer | Cut at 1,024 Unicode code points |
| Delivery | Latest change on next model call | Cannot reopen a finished task |
| History | Estimated 80% of capacity | Recent excerpts prioritized |

Source checks use [patches.js](../../patches.js), [its tests](../../test/patches.test.js), [package.json](../../package.json) and the [README](../../README.md).

## Results

| Set | Direct candidate | Parent answer | Selected | Always review | Routed | Calls saved | Tokens saved |
|---|---|---|---|---:|---:|---:|---:|
| Implementation and tests | Invalid JSON | 276 words, 12/12 | Parent | 248.80 s | 248.80 s | 0 | 0 |
| Package and documentation | 158 words, 12/12 | 158 words, 12/12 | Direct | 120.31 s | 108.14 s | 1 | 1,715 |

Routing covered all 24 checks and met the length limit once, matching always reviewing. Total estimated time went from 369.11 to 356.94 seconds (3.3% saved), calls from 47 to 46 and reported tokens including cached input from 118,762 to 117,047 (1.4% saved). These estimates add measured worker and selected parent stages, excluding planning and delivery. Both model reviews ran for comparison. Each set has one sample, so the differences do not establish typical savings.

The first worker embedded a regular expression containing invalid JSON escapes. The 212-word diagnostic in the [results](../../benchmark/transfer_results.json) contains only five reports and was never eligible for delivery. Escaping only the two offending backslashes in an offline diagnostic produced a complete 280-word candidate, still over budget. The parent recovered the two missing checks from raw text. Its explanation that any other outside characters are allowed needs qualification. An extra opening brace before the intended object or closing brace after it changes the selected substring. The parent passed the factual checks but exceeded the requested length. No unsupported factual claims were found in either documentation answer.

A separate diagnostic with a short valid substitute for the malformed report exposed a false positive. The validator treated README.md as an inline citation even though it was a required answer about file ownership. We restricted filename matching to the source basenames used in each set and added a regression test. Both observed routes and the two earlier aligned routes stayed the same. A source name that is also a required literal answer can still cause unnecessary review.

Keep this routing policy experimental. The clearest next target is a fallback that respects the final word limit when a worker returns invalid JSON or excessive detail.

## Reproduction

From the project root, rerun the offline analysis and checks.

```sh
python3 -B benchmark/analyze_transfer.py
python3 -B -m unittest discover -s benchmark
node --test test/patches.test.js benchmark/hybrid.test.js benchmark/selective.test.js
```

To replace the traces using the local model on port 8081, run the following and grade the new answers against the key.

```sh
python3 -B benchmark/transfer.py
python3 -B benchmark/analyze_transfer.py > benchmark/transfer_results.json
```
