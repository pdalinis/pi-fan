"""Offline checks of the recorded comparison. No models or compiler required."""
import json
import unittest
from review_js_diagnostics import OUT, NANO_OUT, STRICT_OUT, RULE_HASH, order, payload
from analyze_js_diagnostics import corrected, runtime_labels, warnings_only


class DiagnosticTests(unittest.TestCase):
    def test_blind(self):
        c=dict(name="mitt",lang="ts",text="const a=1",kind="paired",valid=False)
        d=dict(status="issue",messages=[dict(code=1,line=1,message="mock")])
        full=payload(c,d,"diagnostics")
        self.assertEqual(full.pop("staticReview")["diagnostics"],d["messages"])
        self.assertEqual(full,payload(dict(c,valid=True),d,"plain"))
        self.assertEqual(len(full["workers"]),1)

    def test_recorded_inputs(self):
        rows=list(map(json.loads,OUT.read_text().splitlines()))
        self.assertEqual([(r["index"],r["mode"]) for r in rows],order())
        for a,b in zip(rows[::2],rows[1::2],strict=True):
            self.assertNotEqual(a["inputHash"],b["inputHash"])
            for row in (a,b):
                for revision in row["verdict"]["revisions"]:
                    self.assertEqual(revision["worker"],1)

    def test_nano_parity(self):
        nano=list(map(json.loads,NANO_OUT.read_text().splitlines()))
        sonnet=list(map(json.loads,OUT.read_text().splitlines()))
        self.assertEqual([(r["index"],r["mode"]) for r in nano],order())
        for a,b in zip(nano,sonnet,strict=True):
            self.assertEqual(a["inputHash"],b["inputHash"])
            self.assertEqual(a["model"],"nano/gpt-5.4-nano")
            self.assertEqual(b["model"],"litellm/claude-sonnet-5")

    def test_strict_inputs(self):
        strict=list(map(json.loads,STRICT_OUT.read_text().splitlines()))
        nano=list(map(json.loads,NANO_OUT.read_text().splitlines()))
        self.assertEqual([(r["index"],r["mode"]) for r in strict],order())
        for a,b in zip(strict,nano,strict=True):
            self.assertEqual(a["inputHash"],b["inputHash"])
            self.assertEqual(a["model"],b["model"])
            self.assertEqual(a["ruleHash"],RULE_HASH)

    def test_runtime_labels(self):
        rows=[dict(index=i,valid=True,specific_fix=True) for i in range(31)]
        labels=runtime_labels(rows)
        self.assertEqual([r["index"] for r in labels if not r["valid"]],[3,18])
        self.assertFalse(labels[3]["specific_fix"])
        self.assertTrue(all(r["valid"] for r in rows))

    def test_estimate_preserves_pairs(self):
        rows=[dict(index=i,mode=m,static="issue" if i==0 else "match",valid=True) for i,m in order()]
        estimate=warnings_only(corrected(rows))
        self.assertEqual([r["index"] for r in estimate],list(range(31)))
        self.assertEqual([r["index"] for r in estimate if not r["valid"]],[18])
        self.assertTrue(all(r["valid"] for r in rows))
