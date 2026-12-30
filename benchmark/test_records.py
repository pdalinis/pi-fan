"""Integrity checks on archived live record benchmarks."""

from itertools import product
from unittest import TestCase

from analyze_records import ROOT, load, score
from record_changes import check
from record_evidence import replay
from record_study import NANO, SONNET


class RecordTest(TestCase):
    def test_samples(self):
        models = [NANO, SONNET]
        for name, n, sizes in [
            ("pilot", 25, "1 2 5 10 25 auto"),
            ("revised", 25, "1 2 5 10 25 auto"),
            ("tasklast", 25, "1 2 5 10 25"),
            ("scale", 500, "1 2 5 10 25 auto"),
            ("parallel", 25, "5"),
            ("events", 30, "1 5 10 25 auto"),
            ("review", 30, "10"),
            ("focus", 30, "1 10 25"),
            ("column", 30, "1 10 25"),
            ("both", 30, "1 10 25"),
            ("holdout", 100, "10 25"),
        ]:
            runs = load(ROOT / (name + ".jsonl"))
            modes = [True, False] if name == "parallel" else [False]
            self.assertCountEqual(
                [(r["model"], r["size"], r["serial"]) for r in runs], product(models, sizes.split(), modes)
            )
            for run in runs:
                self.assertEqual(run["n"], n)
                self.assertEqual(
                    run.get("variant") == "events", name in ["review", "events", "focus", "column", "both"]
                )
                self.assertEqual(run.get("review") == "uncertain", name == "review")
                self.assertEqual(run.get("variant") == "holdout", name == "holdout")
                self.assertEqual(bool(run.get("focus")), name in ["both", "focus", "holdout"])
                self.assertEqual(bool(run.get("column")), name in ["both", "column", "holdout"])
                result = score(run)
                self.assertLessEqual(result["exact"] + result["failed"], n)
                self.assertGreater(result["seconds"], 0)
                self.assertGreater(result["tokens"], 0)
                self.assertEqual([m["model"] for m in run["usage"]], [run["model"]])

    def test_evidence(self):
        outcomes = replay()
        for counts in outcomes.values():
            self.assertEqual(sum(counts.values()), 300)
            self.assertEqual(counts["correct", "rejected"], 0)
        self.assertEqual(outcomes["full"]["wrong", "rejected"], 4)
        self.assertEqual(outcomes["notice"]["wrong", "rejected"], 27)

    def test_changes(self):
        runs = load(ROOT / "changes.jsonl")
        self.assertEqual([r["model"] for r in runs], [NANO] * 3 + [SONNET] * 3)
        for triplet in (runs[:3], runs[3:]):
            check(triplet)

    def test_cross_record_detection(self):
        run = load(ROOT / "tasklast.jsonl")[-1]
        run["rows"][0]["data"]["tag"] = run["rows"][1]["data"]["tag"]
        self.assertEqual(score(run)["cross"], 1)
        run["rows"][0]["data"]["tag"] = "unrelated"
        self.assertEqual(score(run)["cross"], 0)
        run["rows"].reverse()
        with self.assertRaises(AssertionError):
            score(run)
