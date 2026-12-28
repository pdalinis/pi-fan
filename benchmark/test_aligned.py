import json
import unittest

from aligned import plan
from analyze_aligned import decide
from test_structured import reports


class AlignedTest(unittest.TestCase):
    def test_plan(self):
        tasks = plan()["tasks"]
        self.assertEqual(len(tasks), 6)
        for i, t in enumerate(tasks, 1):
            self.assertTrue(t["label"].startswith(f"Q{i} "))
            self.assertEqual(t["task"].count("?"), 1)
            self.assertNotRegex(t["task"], r"file:line|numbered|Cite")

    def test_preserves_exception(self):
        text = "Overlapping edits fail. Identical edits are skipped."
        body, errors = decide(reports(text, "Checks ranges."))
        self.assertFalse(errors)
        self.assertEqual(body.count(text), 6)

    def test_routes_to_review(self):
        for text in ["See patches.js:12", "See lines 9-10", "See L21", "word " * 50]:
            self.assertIsNone(decide(reports(text))[0])
        items = reports()
        items[2]["answer"] = json.dumps({**json.loads(items[2]["answer"]), "gap": True})
        self.assertIsNone(decide(items)[0])
        self.assertIsNone(decide(items[:-1])[0])
