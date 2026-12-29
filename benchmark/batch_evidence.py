"""Compare task-first batch answers with a reminder about named local files."""
import json
import batch_validation as bench

REMINDER = ("Before declaring a named local file missing, try reading that exact relative path "
            "in the current directory if it is within your assignment. ")


def evidence(source):
    previous = "Verify claims, cite supporting filenames"
    assert source.count(previous) == 1
    return source.replace(previous, REMINDER + previous)


if __name__ == "__main__":
    for model in (bench.SONNET, bench.NANO):
        for mode in ("parallel", "share", "serial"):
            row = bench.run("exhibits", model, mode, task_first=True, transform=evidence)
            row["reminder"] = True
            print(json.dumps(row), flush=True)
