import json
import unittest
from pathlib import Path

from batch_documents import CASES, CONFLICT, MISSING, NANO, SONNET, dataset, grade


class DocumentStudy(unittest.TestCase):
    def test_scoring(self):
        _, truth, _, _ = dataset("minutes")
        rows = [dict(file=name, error=None,
                     data={k: None if v in (MISSING, CONFLICT) else v for k, v in fields.items()})
                for name, fields in truth.items()]
        self.assertEqual(grade("minutes", rows), {"exact": 6, "correct": 12})
        rows[0]["data"]["owner"] = None
        rows[1]["data"]["deadline"] = "yesterday"
        rows[2]["data"]["deadline"] = "2027-04-14"
        rows[3]["data"]["deadline"] = "2027-05-02"
        del rows[4]["data"]["owner"]
        rows[5].update(error="no answer", data=None)
        self.assertEqual(grade("minutes", rows), dict(exact=0, correct=5, wrong=1, missed=1,
                                                       missing=1, conflict=1, unreturned=3))

    def test_saved_answers(self):
        runs = [json.loads(line) for line in Path(__file__).with_name("batch_documents.jsonl").read_text().splitlines()]
        self.assertCountEqual([(r["kind"], r["model"], r["slots"], r["check"]) for r in runs],
                              [(k, m, s, c) for k in CASES for m in (NANO, SONNET)
                               for s, c in ((1, False), (3, False), (3, True))])
        for r in runs:
            with self.subTest(case=r["kind"], model=r["model"], slots=r["slots"]):
                files, _, _, _ = dataset(r["kind"])
                self.assertEqual(r["size"], len(files))
                self.assertEqual([row["task"] for row in r["rows"]], list(range(1,len(files)+1)))
                self.assertEqual([row["inputs"] for row in r["rows"]], [[name] for name in sorted(files)])
                self.assertEqual(grade(r["kind"], r["rows"]), r["scores"])
                self.assertGreaterEqual(r["calls"], len(files))
                for metric in ("tokens", "seconds", "cost"):
                    self.assertGreater(r[metric], 0)
