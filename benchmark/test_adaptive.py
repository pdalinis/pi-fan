"""Offline checks. No dependency on the CPython version or packages used to produce the archive."""

import unittest
from collections import Counter

from adaptive.policies import choose, direct, estimate, suspicious
from analyze_adaptive import ARCHIVE, BASE, load, summarize, verify


class AdaptiveStudy(unittest.TestCase):
    def test_counterexamples(self):
        self.assertTrue(suspicious("return 10", {"returns": 0, "raises": 0, "exceptions": []}))
        self.assertFalse(
            suspicious("raise BadValue()", {"returns": 0, "raises": 1, "exceptions": ["BadValue"]})
        )
        self.assertTrue(suspicious(">>> example()", {"examples": 0, "outputs": 0, "multiline": 0}))
        self.assertTrue(
            suspicious('{"dependencies":{"a":"1"}}', {"node": None, "types": None, "dependencies": 0})
        )
        self.assertTrue(suspicious("anything", None))

    def test_cost_selection(self):
        files = {"a": "x", "b": "y" * 80, "c": "z", "d": "w"}
        rows = [{"file": k, "data": None} for k in files]
        rates = {"input": 2, "output": 10}
        price = estimate("x", "", {}, rates)
        self.assertEqual(choose(rows, files, "", {}, 0, rates), [])
        self.assertEqual(choose(rows, files, "", {}, price, rates), ["a"])
        self.assertEqual(choose(rows, files, "", {}, price * 3.1, rates), ["a", "c", "d"])
        self.assertEqual(direct(files), ["b"])

    def test_trial_integrity(self):
        for path in ARCHIVE.glob("*.jsonl"):
            records = load(path)
            for original in (False, True):
                subset = [r for r in records if r.get("original", path.stem == "pilot") == original]
                if not subset:
                    continue
                verify(subset)
                raw = summarize(subset)
                guarded = summarize(subset, guard=True)
                for method, stats in raw.items():
                    if method in BASE:
                        before = raw[BASE[method]]
                        for view in (stats, guarded[method]):
                            self.assertEqual(view["exact"], before["exact"] + view["fixed"] - view["broken"])
                            self.assertEqual(view["calls"], before["calls"] + view["reviewed"])
                            self.assertLessEqual(view["broken"], view["false"])
                            self.assertEqual(view["cost"], stats["cost"])

    def test_flag_consistency(self):
        for row in load(ARCHIVE / "confidence.jsonl"):
            for item in row["rows"]:
                self.assertIsInstance(item["flagged"], bool)
                if item["data"] is None:
                    self.assertTrue(item["flagged"])

    def test_splits(self):
        seen = set()
        reference = {}
        for name, methods, count in (
            ("pilot", "AB", 3),
            ("reminder", "AB", 3),
            ("six", "ABCDEF", 6),
            ("prompts", "AABB", 4),
            ("review", "ABCFGH", 6),
            ("meaning", "ABD", 2),
            ("serial", "AB", 1),
            ("confidence", "I", 8),
            ("upfront", "ABGJK", 3),
        ):
            records = load(ARCHIVE / (name + ".jsonl"))
            self.assertEqual(Counter(r["method"] for r in records), Counter(methods * count))
            groups = {r["kind"] for r in records}
            self.assertEqual(len(groups), count)
            for label in groups:
                variants = [r for r in records if r["kind"] == label]
                self.assertCountEqual([r["method"] for r in variants], list(methods))
                if name == "prompts":
                    self.assertCountEqual(
                        [(r["method"], r["original"]) for r in variants],
                        [(m, control) for m in "AB" for control in (True, False)],
                    )
                self.assertTrue(all(r["slots"] == (1 if name == "serial" else 3) for r in variants))
                full = [r for r in variants if r["method"] not in BASE]
                signatures = [[(x["sha"], x["gold"]) for x in r["rows"]] for r in full]
                self.assertTrue(all(sig == signatures[0] for sig in signatures))
                keys = {sha for sha, _ in signatures[0]}
                if name in ("reminder", "serial", "confidence"):
                    self.assertEqual(signatures[0], reference[label])
                else:
                    self.assertTrue(seen.isdisjoint(keys))
                    reference[label] = signatures[0]
                    seen.update(keys)
        self.assertEqual(len(seen), 288)
