"""Reorder, replace and remove shipping records in a persistent isolated Pi profile."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from record_study import NANO, PROMPT, SONNET, call, fixture, inputs, setup
from routing.score import equal


def revision():
    items = [fixture(i) for i in reversed(range(2, 32))]
    changed, answer = fixture(33)
    changed["id"] = "00002"
    items[-1] = (changed, answer)
    return items


def check(runs):
    original = [fixture(i) for i in range(30)]
    changed = revision()
    assert [r["stage"] for r in runs] == ["cold", "update", "cached"]
    for run in runs:
        cold = run["stage"] == "cold"
        expected = original if cold else changed
        active = [r for r in run["rows"] if r.get("change") != "removed"]
        assert [r["key"] for r in active] == [source["id"] for source, _ in expected]
        assert all(equal(row["data"], data) and not row["error"] for row, (_, data) in zip(active, expected))
        assert run["reused"] == {"cold": 0, "update": 27, "cached": 30}[run["stage"]]
        assert sum(m["calls"] for m in run["usage"]) == {"cold": 6, "update": 1, "cached": 0}[run["stage"]]
        if not cold:
            assert run["comparison"] == {"unchanged": 27, "changed": 1, "added": 2, "removed": 2, "failed": 0}
            assert [(r["key"], r["change"]) for r in run["rows"] if r["change"] != "unchanged"] == [
                ("00031", "added"),
                ("00030", "added"),
                ("00002", "changed"),
                ("00000", "removed"),
                ("00001", "removed"),
            ]
    assert runs[1]["rows"] == runs[2]["rows"]


def run(model):
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        env, work = setup(root, model)
        runs = []
        for stage, flags in [
            ("cold", "--chunk-size 5"),
            ("update", "--compare cold.jsonl --chunk-size 10 --max-calls 1"),
            ("cached", "--compare cold.jsonl --chunk-size 1 --max-calls 0"),
        ]:
            records = [fixture(i) for i in range(30)] if stage == "cold" else revision()
            inputs(work / "data.csv", [r for r, _ in records])
            cmd = f"/fan --batch --input data.csv --key id --schema schema.json --resume study --retry-model same --output {stage}.jsonl {flags} {PROMPT}"
            seconds, msg = call(root, model, env, cmd, export=True)
            info = msg["details"]
            rows = json.loads(msg["content"])
            assert rows == [json.loads(line) for line in (work / f"{stage}.jsonl").read_text().splitlines()]
            runs.append(
                {
                    "model": model,
                    "stage": stage,
                    "seconds": seconds,
                    "rows": rows,
                    "usage": info["metrics"]["models"],
                    "comparison": info.get("comparison"),
                    "reused": sum(bool(w.get("reused")) for w in info["workers"]),
                }
            )
            print(json.dumps(runs[-1]), flush=True)
        check(runs)


if __name__ == "__main__":
    for model in [NANO, SONNET]:
        run(model)
