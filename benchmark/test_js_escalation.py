"""Offline regression checks for selective patch review."""
import json
import unittest
from review_js_escalation import OUT, STRICT_OUT, route


class EscalationTests(unittest.TestCase):
    def test_approval_skips_second_review(self):
        first=dict(verdict=dict(revisions=[]),calls=1,mode="plain")
        self.assertEqual(route(first,None,"verified"),dict(first,mode="verified"))
        self.assertEqual(first["mode"],"plain")

    def test_charge_both_reviews_use_final_verdict(self):
        first=dict(index=2,valid=False,verdict=dict(revisions=[{}]),calls=1,
                   counts=[1,2,3,4],seconds=2,cost=.125)
        second=dict(first,verdict=dict(revisions=[]),calls=2,counts=[3,1,0,1])
        result=route(first,second,"verified")
        self.assertEqual(result["verdict"],second["verdict"])
        self.assertEqual(result["counts"],[4,3,3,5])
        self.assertEqual((result["calls"],result["seconds"],result["cost"]),(3,4,.25))
        with self.assertRaises(AssertionError):
            route(first,dict(second,index=3),"verified")

    def test_only_requested_revisions_reach_sonnet(self):
        first=map(json.loads,STRICT_OUT.read_text().splitlines())
        later=map(json.loads,OUT.read_text().splitlines())
        self.assertEqual([r["index"] for r in later],
                         [r["index"] for r in first if r["mode"]=="plain" and r["verdict"]["revisions"]])
