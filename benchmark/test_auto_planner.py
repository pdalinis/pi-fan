import unittest
from unittest.mock import patch

from pathlib import Path

from auto_planner import CASES, FRESH, revised, measure
from analyze_auto_planner import coordination_metrics, report, summarize


class AutoPlannerTest(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(case=name, model="test", expected=label, decision=label,
                          correct=True, eligible=not name.startswith("serial-"),
                          effective=label, calls=1, seconds=1, tokens=10)
                     for name, label, _ in CASES]

    def test_balanced(self):
        self.assertEqual(len(CASES), 20)
        self.assertEqual(sum(label for _, label, _ in CASES), 10)
        self.assertEqual(summarize(self.rows)["correct"], 20)

    def test_fresh_suite(self):
        self.assertEqual(len(FRESH), 10)
        self.assertEqual(sum(label for _, label, _ in FRESH), 5)
        self.assertEqual(len({name for name, _, _ in CASES + FRESH}), 30)
        fresh = [dict(self.rows[0], case=name, expected=label, decision=label,
                      effective=label, eligible=not name.startswith("serial-"))
                 for name, label, _ in FRESH]
        results = report(self.rows + fresh)
        self.assertEqual(results["combined"]["correct"], 30)
        self.assertEqual(results["fresh"]["correct"], 10)
        self.assertEqual(results["original"]["correct"], 20)
        with self.assertRaises(ValueError):
            report(self.rows + fresh[:-1])
        fresh[0]["prompt"] = "revised"
        with self.assertRaises(ValueError):
            report(self.rows + fresh)

    def test_replay_revised(self):
        source = Path("index.js").read_text()
        candidate = revised(source)
        self.assertIn("Choose stages before setting", candidate)
        self.assertEqual(sum(a != b for a, b in zip(source.splitlines(), candidate.splitlines())), 1)

    def test_missing_decision_and_staging(self):
        self.rows[0].update(eligible=False, effective=False)
        self.rows[1].update(decision=None, correct=False)
        result = summarize(self.rows)
        self.assertEqual(result["correct"], 19)
        self.assertEqual(result["missing"], ["separate"])
        self.assertEqual(result["blocked_by_staging"], ["cli"])
        self.assertEqual(result["board_matches"], 19)

    def test_relationship_is_separate_from_validity_and_order(self):
        rows = [
            dict(case="serial-check", expected=False, stages=[2, 1], eligible=False,
                 coordination=dict(relationship="handoff", workers=[1, 2]), decision=False),
            dict(case="wire", expected=True, stages=[1, 2], eligible=False,
                 coordination=dict(relationship="exchange", workers=[1, 1]), decision=None),
        ]
        metrics = coordination_metrics(rows)
        self.assertEqual(metrics["relationship_matches"], 2)
        self.assertEqual(metrics["repeated_worker_ids"], 1)
        self.assertEqual(metrics["inferred_pair_matches"], 1)
        self.assertEqual(metrics["invalid_handoff_order"], ["serial-check"])
        self.assertEqual(metrics["expected_exchange_staged_apart"], ["wire"])
        rows[1]["eligible"] = True
        with self.assertRaises(ValueError):
            coordination_metrics(rows)

    def test_reject_duplicates(self):
        with self.assertRaises(ValueError):
            summarize(self.rows[1:] + self.rows[-1:])

    @patch("auto_planner.trial")
    def test_only_planning_calls(self, trial):
        trial.return_value = dict(details=dict(mode="auto", stages=[1, 1], share=False),
                                  events=[dict(purpose="worker")])
        with self.assertRaises(AssertionError):
            measure(*CASES[0], None)
