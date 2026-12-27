# End-to-end worker sharing

We tested how the Auto, Always and Never settings affected the final answer on two tasks from the original pilot. Both use the same [CLI fixture](../../manual-test/count-lines.js). One task assigns source behavior and test coverage separately. The other asks workers to compare the source, tests and README and invites useful discoveries. Neither requires a board post.

## Design

For each model and task we ran three rounds. Each mode appeared once in each position. The independent task started in Never, Always, Auto order, the overlap task in reverse. Each new round moved the first mode to the end. Both backends ran concurrently, with one active trial per backend. Each trial used the same model for the planner, both workers, any follow-ups and synthesis. Pi ran with a fresh profile and copies of the three fixture files. The model servers could reuse caches. Two workers and two parallel slots were configured. Each trial planned its own assignments.

The harness saves the mode with `/fan-sharing`, sends the identical request for each mode of a given task and records the command until completion. Elapsed time includes planning, workers and final synthesis. Startup, settings commands and grading are excluded. The extension uses its original Auto boolean prompt. A temporary copy logs tool events, peer note delivery and provider usage. The experiment does not instruct either model to use a specific tool.

We scored the final answers by hand using the [eight checks for each workload](#grading-key). Each correct item earns one point. Contradictions and omissions earn zero. A generic error placeholder does not establish the exact mixed-argument stderr message. Each row in the results names missed checks by number. The totals measure coverage of requested facts. With two prompts and three repetitions per condition the differences are descriptive.

A board counts as enabled when at least one group received the tool. Lookups omit the update argument. Posts count tool invocations with an update. Deliveries count peer notes added to model requests. A repeated read is a read invocation after the same fixture filename has appeared during that run, including follow-ups and reads by the same worker. The measure cannot determine whether rereading was necessary. Tokens are provider-reported totals, including cached tokens. Costs use configured model prices where available.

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

## Reproduction

Run from the repository root with Pi, the local MiniCPM server on port 8081 and the configured Sonnet LiteLLM profile. The Sonnet command incurs provider usage. Use separate terminals for the two backends. The runner resumes a valid prefix in the output file. Use new files for a new experiment.

```sh
node --test manual-test/count-lines.test.js
python3 -B benchmark/auto_workers.py local local-runs.jsonl
python3 -B benchmark/auto_workers.py sonnet sonnet-runs.jsonl
python3 -B benchmark/analyze_auto_workers.py --reduce local-runs.jsonl sonnet-runs.jsonl > ungraded.jsonl
```

Add a `missed` array of rubric item numbers to each reduced trial, using an empty array for full credit. Run `python3 -B benchmark/analyze_auto_workers.py graded.jsonl` on the graded file. With no arguments the analyzer uses the [saved trials and scores](../../benchmark/auto_workers.jsonl). Full tool arguments stay out of the saved dataset.

## Results

All 36 commands completed. Each row below covers six runs, three per task. The time column is the sum of command durations. Calls include planning, investigation, follow-ups, recovery and synthesis. Sonnet prices are estimates from the configured profile. No price was assigned to local inference.

| Model | Mode | Checks /48 | Total s | Tokens | Calls | Repeated reads | Board enabled /6 | Lookups | Est. USD |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| MiniCPM5 15B Q5 | Never | 42 | 846.05 | 129,826 | 66 | 37 | 0 | 0 | — |
| MiniCPM5 15B Q5 | Always | 42 | 684.99 | 115,978 | 59 | 23 | 6 | 0 | — |
| MiniCPM5 15B Q5 | Auto | 37 | 1,261.68 | 239,384 | 101 | 50 | 3 | 3 | — |
| Sonnet 5 | Never | 41 | 140.67 | 171,877 | 82 | 15 | 0 | 0 | 0.299 |
| Sonnet 5 | Always | 41 | 144.05 | 202,305 | 87 | 12 | 6 | 6 | 0.320 |
| Sonnet 5 | Auto | 39 | 130.58 | 182,490 | 81 | 8 | 6 | 6 | 0.277 |

There were **zero posts and zero peer-note deliveries** across 21 runs with an available board. All 15 lookups came from overlap runs. The experiment measures how the available tool and planning setting affected these runs. It cannot estimate the benefit of a worker receiving a useful finding. In particular, MiniCPM never called the board in Always, so its faster time there cannot be credited to exchanging findings.

### Breakdown by task

Each entry gives checks out of 24, median elapsed seconds per run and total tokens across three repetitions.

| Model | Task | Never | Always | Auto |
|---|---|---|---|---|
| MiniCPM | Independent | 24 · 81.40 · 41,919 | 24 · 77.83 · 47,074 | 20 · 138.14 · 67,607 |
| MiniCPM | Overlap | 18 · 226.14 · 87,907 | 18 · 128.48 · 68,904 | 17 · 304.98 · 171,777 |
| Sonnet | Independent | 24 · 22.73 · 86,647 | 24 · 24.77 · 103,510 | 23 · 22.73 · 89,910 |
| Sonnet | Overlap | 17 · 24.82 · 85,230 | 17 · 26.16 · 98,795 | 16 · 24.30 · 92,580 |

We scored the synthesis separately from appended recovery notes. On overlap, describing the first-argument rule and classifying mixed arguments as failures could earn checks 3 and 4. Repeating the source expression with an unexpanded first argument did not earn the exact stderr check. Answers often omitted the second line of help or the README gap. Scores do not cover all incidental claims, line-number accuracy or compliance with the 120-word request.

### Interpretation

- Auto matched the expected board availability on 6/6 MiniCPM and 3/6 Sonnet trials. Sonnet enabled the board on every Auto trial. Correctly predicting board availability did not guarantee better answers.
- Every run had one planning call. MiniCPM Auto made 35 follow-up calls versus zero in Never and Always. Its total call count rose by 35 relative to Never. Other differences in worker, synthesis and recovery calls canceled in aggregate. One independent Auto trial used eight follow-up calls with sharing disabled. The slower times cannot be attributed solely to board overhead.
- Four MiniCPM calls reported zero tokens on overlap, twice in Never and once in each other mode. Reported usage may undercount those runs. Sonnet reported tokens on every call. Raw token totals include cache reads, so a larger total can coincide with a lower estimated price.
- Keep Never as the default. Always and Never tied on rubric coverage, while Auto lost coverage for both models. The next useful test would arrange a verified discovery early enough for another worker to use it, then check deliveries, avoided reads and answer quality. These two tiny tasks do not establish how the board performs on larger projects.
