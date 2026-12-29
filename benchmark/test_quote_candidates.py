import json
from pathlib import Path
import unittest

from analyze_quote_candidates import summarize, validate
from analyze_quote_empty import summaries, verify_empty
from quote_candidates import reconcile


class AlternativesTest(unittest.TestCase):
    def test_distinct_eligible_values(self):
        text = "Group one: Mel. Group two: Pat."
        a = dict(value="Mel",quote="Group one: Mel")
        b = dict(value="Pat",quote="Group two: Pat")
        for items, result in [([],None),([a],"Mel"),([a,a],"Mel"),([a,b],None),([b,a],None)]:
            self.assertEqual(reconcile({"name":items},["name"],text),({"name":result},[]))
        for invalid in [None, {"name":None}, {"name":[{}]}, {"name":[dict(value=None,quote=None)]},
                        {"name":[a,dict(value="Joy",quote="Group one: Joy")]},
                        {"name":[dict(value="Mel",quote="Pat")]}]:
            data, issues = reconcile(invalid,["name"],text)
            self.assertIsNone(data)
            self.assertTrue(issues)

    def test_missing_values(self):
        archive = Path(__file__).with_name("quote_empty.jsonl")
        rows = list(map(json.loads,archive.read_text().splitlines()))
        verify_empty(rows)
        for _, stats in summaries(rows):
            self.assertEqual(stats["size"],22)
            self.assertEqual(stats["empty"],5)
            self.assertLessEqual(stats["empty_ok"],5)

    def test_recompute(self):
        archive = Path(__file__).with_name("quote_candidates.jsonl")
        rows = list(map(json.loads,archive.read_text().splitlines()))
        validate(rows)
        stats = summarize(rows)
        self.assertEqual(stats["size"],252)
        self.assertEqual(504,sum(stats[k] for k in ("correct","absent","conflict","invalid","missed","wrong")))
