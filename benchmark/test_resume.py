"""Recheck saved timing and output records without provider credentials."""

import unittest

from analyze_resume import (
    MODELS,
    ROOT,
    SIZES,
    load,
    totals,
    verify,
    verify_changes,
    verify_contracts,
)


class ResumeBenchmarks(unittest.TestCase):
    def test_live_matrix(self):
        rows = load(ROOT / "trials.jsonl")
        verify(rows)
        warm = totals(r for r in rows if r["phase"] == "warm")
        self.assertEqual(warm["reused"], sum(SIZES) * len(MODELS))
        self.assertEqual(warm["tokens"], 0)
        self.assertEqual(warm["calls"], 0)
        for model in MODELS:
            for n in SIZES:
                trials = {r["phase"]: r for r in rows if r["model"] == model and r["n"] == n}
                self.assertEqual(trials["warm"]["answers"], trials["cold"]["answers"])
                for pct in [25, 50, 90]:
                    saved = trials[f"stop-{pct}"]["saved"]
                    resume = trials[f"restart-{pct}"]
                    self.assertEqual(resume["calls"] - resume["retries"], n - saved)

    def test_invalidation(self):
        verify_changes(load(ROOT / "changes.jsonl"))

    def test_contracts(self):
        verify_contracts(load(ROOT / "contracts.jsonl"))
