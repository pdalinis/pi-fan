import json
import unittest

from analyze_aligned import decide
from transfer import SETS, plan


class TransferTest(unittest.TestCase):
    def test_assignments(self):
        for name, items in SETS.items():
            tasks = plan(name)["tasks"]
            self.assertEqual(len(tasks), 6)
            for (source, _, question), task in zip(items, tasks):
                self.assertIn(question, task["task"])
                self.assertIn(source, task["task"])

    def test_source_and_citation_checks(self):
        sources = [s for s, _, _ in SETS["usage"]]
        rows = [dict(answer=json.dumps(dict(source=s, first="First.", second="Second.", gap=False)))
                for s in sources]
        self.assertFalse(decide(rows, sources)[1])
        self.assertTrue(decide(rows[::-1], sources)[1])
        for citation in ("README.md", "package.json"):
            modified = [dict(answer=r["answer"].replace("First.", citation)) for r in rows]
            self.assertIsNone(decide(modified, sources)[0])

    def test_literal_path_outside_research_sources(self):
        sources = [s for s, _, _ in SETS["proposals"]]
        rows = [dict(answer=json.dumps(dict(source=s, first="First.", second="Second.", gap=False)))
                for s in sources]
        rows[-1]["answer"] = rows[-1]["answer"].replace("First.", "Owner gets README.md.")
        self.assertFalse(decide(rows, sources)[1])
