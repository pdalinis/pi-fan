import unittest
from collections import Counter

from analyze_auto_workers import MODES, reduce_run, schedule, summarize


class AutoWorkersTest(unittest.TestCase):
    def test_balanced_positions(self):
        runs = list(schedule())
        self.assertEqual(len(set(runs)), 18)
        for case in ("overlap", "independent"):
            modes = [mode for _, workload, mode in runs if workload == case]
            for i in range(3):
                self.assertCountEqual(modes[i::3], MODES)

    def test_reduce_run(self):
        row = dict(backend="local", round=1, case="overlap", mode="always", enabled=True,
                   seconds=15, warning=False, workers=["Done", "Done"], answer="test",
                   metrics={"models": [dict(model="fixture", calls=1, tokens=120)]},
                   events=[dict(purpose="planning", usage={"input": 100, "output": 20, "totalTokens": 120}),
                           dict(tool="team_board", args={}), dict(tool="team_board", args={"update": "lead"}),
                           dict(notes=1), dict(tool="read", args={"path": "./file.js"}),
                           dict(tool="read", args={"path": "file.js"})])
        r = reduce_run(row)
        self.assertEqual([r[k] for k in ("posts", "lookups", "deliveries", "repeated_reads")], [1]*4)
        self.assertEqual(r["tokens"], 120)
        self.assertIsNone(r["cost_usd"])
        row["enabled"] = False
        with self.assertRaises(AssertionError):
            reduce_run(row)

    def test_grading_and_complete_schedule(self):
        rows = [Counter(backend="sonnet", round=n, case=case, mode=mode, model="fixture",
                        missed=[2], seconds=n, cost_usd=0.01) for n, case, mode in schedule()]
        totals = list(summarize(rows))
        self.assertEqual(len(totals), 9)
        self.assertEqual(totals[-1]["checks"], 42)
        self.assertEqual(totals[-1]["median_seconds"], 2)
        self.assertEqual(totals[-1]["cost_usd"], 0.06)
        with self.assertRaises(AssertionError):
            list(summarize(rows[:-1]))
        rows[0]["missed"] = [3, 3]
        with self.assertRaises(AssertionError):
            list(summarize(rows))
