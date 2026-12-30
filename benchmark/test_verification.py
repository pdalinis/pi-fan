"""Offline checks for archived paid benchmark runs."""

import unittest
from itertools import product

from analyze_verification import analyze, archive
from verification.cases import CASES


class VerificationTests(unittest.TestCase):
    def check_runs(self, files, kinds, methods):
        batches = [batch for name in files for batch in archive(name)]
        providers = {"nano/gpt-5.4-nano", "litellm/claude-sonnet-5"}
        actual = [(b["kind"], b["primary"], b["method"]) for b in batches]
        self.assertCountEqual(actual, product(kinds, providers, methods))
        stats = analyze(batches, files == ["faults"])
        for v in stats.values():
            self.assertEqual(v["files"], v["exact"] + v["invalid"] + v["wrong"])
            self.assertEqual(v["false_reject"], 0)
        return stats

    def test_resume_and_exports(self):
        runs = self.check_runs(
            ["trials", "settlements"],
            [*CASES, "settlements"],
            ["baseline", "enhanced", "same", "alternate", "warm", "edit"],
        )
        for provider in ("nano", "litellm"):
            warm = runs[provider, "warm"]
            self.assertEqual(warm["calls"], 0)
            self.assertEqual(warm["exact"], runs[provider, "same"]["exact"])
            self.assertEqual(runs[provider, "edit"]["reused"], 34)

    def test_injected_defects_and_negative_control(self):
        runs = self.check_runs(["faults"], ["settlements"], ["same", "alternate"])
        for v in runs.values():
            self.assertEqual(v["checks"], 4)
            self.assertEqual(v["retries"], 5)
        for b in archive("faults"):
            self.assertEqual([bool(r["reason"]) for r in b["rows"]], [True] * 5 + [False] * 7)
            self.assertIsNone(b["rows"][5]["error"])

    def test_local_catalog(self):
        for name in ("catalog", "guided"):
            self.check_runs([name], CASES, [name])

    def test_reminder_and_serial(self):
        self.check_runs(["keys"], [*CASES, "settlements"], ["keys"])
        self.check_runs(["holdout"], ["museum", "flights"], ["enhanced", "keys"])
        self.check_runs(["serial"], ["loading"], ["serial"])
