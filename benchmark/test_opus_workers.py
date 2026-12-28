"""Offline verification of the paired Opus research round."""
import unittest
from opus_workers import order, OUT, PAIRS, PRICES
from analyze_portable_workers import load

class OpusWorkers(unittest.TestCase):
    def test_matched_three_slot_runs(self):
        jobs=list(order())
        self.assertEqual([job[1] for job in jobs],["E"]*6+["F"]*6)
        for new,old in (("E","C"),("F","D")):
            baseline={(r["case"],r["style"]) for r in load() if r["pair"]==old and r["slots"]==3}
            self.assertEqual({(case,style) for case,key,slots,style in jobs if key==new and slots==3},baseline)

    def test_recorded_roles(self):
        rows=load(OUT,order,PAIRS,PRICES)
        for row in rows:
            self.assertEqual(len(row["workers"]),3)
            self.assertEqual({e["model"] for e in row["usage"]},set(PAIRS[row["pair"]]))
            self.assertTrue({"planning","worker","synthesis"} <= {e["purpose"] for e in row["usage"]})
