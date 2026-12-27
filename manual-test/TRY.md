# Try a patch with pi-fan

From the pi-fan repository root, start Pi inside this folder. Load the checkout explicitly so you use the patch feature under development.

```sh
cd manual-test
node --test count-lines.test.js
pi --no-extensions -e ../index.js
```

In Pi, submit these commands one at a time. Three assignments give the orchestrator room to split implementation, tests, and documentation.

```text
/fan-workers 3
/fan-parallel 2
/fan Add a --json option to count-lines.js that prints one JSON object with a numeric lines field followed by a newline. Preserve the existing plain output and unknown-option behavior. Update --help, add CLI tests in count-lines.test.js for normal and empty input in JSON mode, and document a runnable example in README.md.
```

Inspect the combined diff. Before applying, run this in a second terminal in the same folder. It should still exit with status 1 and print `Unknown argument: --json` to standard error.

```sh
printf 'alpha\nbeta\n' | node count-lines.js --json
```

Type `/fan-apply` in the same Pi session if the preview looks right. Then check the result:

```sh
node --test count-lines.test.js
printf 'alpha\nbeta\n' | node count-lines.js --json
# {"lines":2}
printf '' | node count-lines.js --json
# {"lines":0}
printf 'alpha\nbeta\n' | node count-lines.js
# 2
```

From the same fixture directory, run the independent mixed-flag check after applying the patch:

```sh
node --test ../benchmark/count-lines-options.test.js
```

It runs `--json --bogus` once and scores the exit status and stderr diagnostic separately. Record the two subtest results alongside the generated tests for each model run.

The worker count and parallel limit are saved to your Pi profile. You can skip the two settings commands to use your current preferences.

## Try a staged run

Start with the original fixture. Give the orchestrator four assignments and two parallel slots, then try:

```text
/fan-workers 4
/fan-parallel 2
/fan Use three stages to add --json to count-lines.js. First inspect the CLI and settle the output contract, including empty input. Then have one worker propose the implementation and help text while another proposes CLI tests in parallel. Finally use the checked diff to document a matching example in README.md. Preserve the existing plain output.
```

Type `/fd` during the run to see which stage is active and which assignments are waiting. Expand the final worker details to inspect the handoffs, then review the diff before using `/fan-apply`.

## Try automatic worker sharing

Check your current preference with `/fan-sharing`. Run these commands individually and use `/fd` during each investigation to see the board status.

```text
/fan-workers 2
/fan-sharing auto
/fan Compare the help behavior in count-lines.js with the tests and README. Identify any missing coverage.
/fan --no-share Independently check the help behavior and test coverage.
/fan --share Compare the help behavior with the documented examples and tests.
/fan-sharing
```

The first decision depends on the planner. The second run should have sharing off and the third should have it on when both workers are in the same stage. The final command should still report auto. Restore your previous preference with `/fan-sharing never` or `/fan-sharing always` if needed.
