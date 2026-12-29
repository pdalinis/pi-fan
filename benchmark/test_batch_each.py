import json
import unittest
from pathlib import Path

from batch_each import manifests, NANO, SONNET
from batch_check import consistent, score

class FileBatches(unittest.TestCase):
    def test_consistency(self):
        self.assertTrue(consistent(dict(id="A", units=10, products=[2,8])))
        for value in [None, {}, dict(id="A", units=9, products=[2,8]),
                      dict(id="A", units=1, products=[True])]:
            self.assertFalse(consistent(value))

    def test_trials(self):
        archive = Path(__file__).with_name("batch_each.jsonl")
        results = [json.loads(line) for line in archive.read_text().splitlines()]
        self.assertEqual(len([r for r in results if r["phase"]=="initial"]), 10)
        self.assertEqual(len([r for r in results if r["phase"]=="revised"]), 2)
        self.assertEqual({r["phase"] for r in results if r.get("variant")=="combined"}, {"holdout","reverse"})
        audited = {}
        flagged = set()
        for result in results:
            held = result["phase"] in ("holdout", "reverse")
            variant = result.get("variant")
            if variant == "combined":
                self.assertEqual(result["correct"], score(audited, manifests(25, True)[1]))
                self.assertEqual(result["rechecked"], len(flagged))
                continue
            files, expected = manifests(25 if held else result["size"], held)
            rows = result["rows"]
            self.assertIn(result["model"], (NANO, SONNET))
            self.assertEqual([r["task"] for r in rows], list(range(1,len(rows)+1)))
            self.assertEqual([r["file"] for r in rows], sorted(flagged if variant=="recheck" else files))
            values = {r["file"]:r["data"] for r in rows}
            if held:
                self.assertEqual(result["correct"], score(values, expected))
            else:
                self.assertEqual(result["correct"], sum(expected[k]==v for k,v in values.items()))
            if variant == "audit":
                audited = values
                flagged = {k for k,v in values.items() if not consistent(v)}
            if variant == "recheck":
                audited.update(values)
