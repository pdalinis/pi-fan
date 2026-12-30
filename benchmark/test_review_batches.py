"""Archive integrity and offline scoring for live batch review trials."""

import unittest
from itertools import product

from analyze_review_batches import analyze, load
from batch_review.cases import GROUPS
from review_batches import METHODS
from review_controls import cases
from routing.score import equal


class ReviewTest(unittest.TestCase):
    def test_live(self):
        for name in ["pilot", "reminder", "holdout"]:
            groups = ["changes", "routes"] if name == "holdout" else GROUPS
            records = load(name)
            self.assertCountEqual([(r["group"], r["method"]) for r in records], product(groups, METHODS))
            for method, counts in analyze(records).items():
                self.assertEqual(counts["rows"], len(groups) * 10)
                self.assertEqual(counts["exact"], counts["first"] + counts["fixed"] - counts["harmed"])
                self.assertEqual(
                    counts["reviews"],
                    counts["corrected"] + counts["confirmed"] + counts["flagged"] + counts["failed"],
                )
                if method in ("nano", "sonnet"):
                    self.assertEqual(counts["reviews"], 0)
                elif method == "full":
                    self.assertEqual(counts["reviews"], counts["rows"] - counts["rejected"])

    def test_paired(self):
        records = load("paired")
        runs = {r["method"]: r for r in records}
        self.assertEqual(len(records), len(runs))
        self.assertEqual(len(records), 10)
        files, truth, proposed = cases()
        self.assertEqual(sum(equal(truth[k], v) for k, v in proposed.items()), 6)
        for method, run in runs.items():
            self.assertEqual([r["file"] for r in run["rows"]], sorted(files))
            if method.endswith("apply") or method == "sample" or method == "seed":
                self.assertFalse(run["usage"])
            if not method.endswith("apply"):
                self.assertTrue(equal({r["file"]: r["data"] for r in run["rows"]}, proposed))
        for model, mode in product(["nano", "sonnet"], ["uncertain", "all"]):
            base = runs[f"{model}-{mode}"]
            applied = runs[f"{model}-{mode}-apply"]
            self.assertEqual(base["review"]["selected"], 7 if mode == "uncertain" else 12)
            self.assertEqual(applied["review"]["reused"], base["review"]["selected"])
            self.assertEqual(base["review"]["suggested"], applied["review"]["corrected"])
            for row, updated in zip(base["rows"], applied["rows"], strict=True):
                self.assertTrue(equal(updated["data"], row.get("review", {}).get("suggested", row["data"])))
                if mode == "uncertain":
                    self.assertEqual("review" in row, row["task"] in [1, 2, 3, 7, 8, 9, 10])
        self.assertEqual(runs["sample"]["review"]["reused"], 3)
