"""Run offline with python3 -B -m unittest discover -s benchmark."""
import unittest

from analyze_route_study import (ARCHIVE, PILOT, HELD, TRANSFER, paired, check_trials, SELECTIONS,
                                 NANO, SONNET, additional, load, reviewed, summary,
                                 verify, verify_faults)
from routing.cases import CASES, dataset
from routing.score import valid, evaluate, equal
from routing.policies import budgeted
from route_recovery import LOOKUP_TASKS, recovery
from batch_quotes import dataset as old_dataset, grade


class StructuredBatches(unittest.TestCase):
    def test_gold_and_independent_type_check(self):
        for kind in CASES:
            task, schema, files, gold = dataset(kind)
            self.assertEqual(list(gold),list(files))
            self.assertEqual(len(gold),10)
            self.assertTrue(all(valid(schema,v) for v in gold.values()))
            self.assertLessEqual(len(budgeted(task,schema,files)),2)
            self.assertFalse(valid(schema,{}))
        self.assertFalse(equal(False,0))
        self.assertFalse(equal([{"minutes":True}],[{"minutes":1}]))
        self.assertFalse(valid(dataset("kiln")[1],dict(batch="0001",pieces=True,cooled=False)))
        self.assertFalse(valid(dataset("lease")[1],dict(unit="0001",months=0,renewal="unknown")))
        self.assertTrue(valid(dataset("lease")[1],dict(unit="0001",months=0,renewal=None)))

    def test_two_stage(self):
        for name,kinds in (("pilot",PILOT),("held",HELD)):
            runs = load(ARCHIVE/(name+".jsonl"))
            verify(runs,kinds)
            base = summary(runs,NANO,"schema")
            post = reviewed(runs)
            self.assertEqual(post["exact"],base["exact"]+post["fixed"]-post["regressions"])
            self.assertEqual(post["files"],30)
            self.assertEqual(post["calls"],base["calls"]+post["sonnet"])
            self.assertLessEqual(post["regressions"],post["false_escalations"])

    def test_controlled_corruption(self):
        runs = load(ARCHIVE/"faults.jsonl")
        verify_faults(runs)
        for r in runs:
            self.assertEqual(evaluate(r["kind"],r["rows"][:3])["exact"],3)
            self.assertTrue(all("before" in row for row in r["rows"][:3]))

    def test_rotations(self):
        guidance,first,repeats,serial = additional()
        for model,method,_ in SELECTIONS:
            stats = summary(first+repeats,model,method)
            self.assertEqual(stats["files"],120)
            self.assertEqual(sum(stats[k] for k in ("correct","omitted","missed","wrong","unsupported")),360)
            if method=="budget":
                self.assertEqual(stats["sonnet"],24)

    def test_transfer(self):
        runs = load(ARCHIVE/"transfer.jsonl")
        check_trials(runs,TRANSFER,[(NANO,"schema",3),(SONNET,"schema",3),(NANO,"budget",3)])
        results = paired([runs],TRANSFER)
        self.assertEqual(summary(runs,NANO,"budget")["sonnet"],12)
        self.assertEqual(results["replayed_gain"],results["selected_sonnet"]-results["selected_base"])
        self.assertTrue(0 <= results["random_match_or_better"] <= 1)

    def test_clarified(self):
        runs = load(ARCHIVE/"clarified.jsonl")
        check_trials(runs,["clarified"],[(NANO,"schema",3),(SONNET,"schema",3),(NANO,"budget",3)])
        original, updated = dataset("routes"), dataset("clarified")
        self.assertEqual(original[1:],updated[1:])
        self.assertEqual(budgeted(*original[:3]),budgeted(*updated[:3]))

    def test_real_retries(self):
        runs = load(ARCHIVE/"recovery.jsonl")
        self.assertCountEqual([(r["kind"],r["method"]) for r in runs],
                              [(k,v) for k in LOOKUP_TASKS for v in ("same","switch")])
        for r in runs:
            files = old_dataset(r["kind"])[2]
            self.assertEqual([row["file"] for row in r["rows"]],sorted(files))
            self.assertEqual(grade(r["kind"],r["rows"],True),r["scores"])
            for key in ("tokens","calls","cost"):
                self.assertAlmostEqual(sum(m[key] for m in r["usage"]),r[key])
            for row in r["rows"]:
                changed = row.get("format_retry") and r["method"]=="switch"
                self.assertEqual(row["model"],NANO if changed else SONNET)
        for method in ("same","switch"):
            stats = recovery(runs,method)
            self.assertLessEqual(stats["exact_repairs"],stats["objects"])
            self.assertLessEqual(stats["objects"],stats["retries"])
            self.assertLessEqual(stats["retries"],stats["retry_calls"])
