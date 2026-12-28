import unittest
from assemble import archive, direct, route
from synthesis import instrument
from pathlib import Path


class SynthesisTest(unittest.TestCase):
    def test_routes(self):
        self.assertEqual(route(archive("overlap")), "overlap")
        self.assertEqual(route(archive("partial")), "missing")
        self.assertEqual(route(archive("complete")), "direct")
        self.assertEqual(route(archive("complete"), True), "length")
        self.assertEqual(route([dict(answer="Unresolved conflict between sources")]), "flagged")

    def test_missing_reports_and_order(self):
        results = archive("partial")
        body = direct(results)
        self.assertEqual(body.count("Incomplete. No finished report"), 3)
        self.assertEqual([line for line in body.splitlines() if line.startswith("### ")],
                         [f"### {i}. {r['task']}" for i,r in enumerate(results,1)])

    def test_replay(self):
        for mode in ("current","concise"):
            src = instrument(Path("index.js").read_text(),archive("partial"),mode)
            self.assertNotIn("await attempt(followupInput",src)
            self.assertEqual("const review = await reviewFindings(" in src, mode=="current")
            self.assertIn("eligible: false",src)
