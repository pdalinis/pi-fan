import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import review_portable as bench
from analyze_portable import summarize
from portable_schedule import both

class PortableTests(unittest.TestCase):
    def test_labels_hidden_and_resume_checks(self):
        seen=[]
        def review(i,style,data,*,approval_rule,**options):
            self.assertEqual(data,{"question":"Check"})
            seen.append(options.get("reviewer",bench.HOST))
            return dict(index=i,mode=style,inputHash=bench.digest(data),model=seen[-1],calls=1,
                        counts=[0]*4,cost=0,seconds=1,verdict=dict(revisions=[]))
        with tempfile.TemporaryDirectory() as tmp, patch.object(bench,"ROOT",Path(tmp)), patch.object(bench,"review",review):
            cases=[(str(i),bool(i),{"question":"Check"}) for i in range(2)]
            bench.batch("test",cases,both("brief"))
            bench.batch("test",cases,both("brief"),offline=True)
            self.assertEqual(seen,[bench.NANO,bench.HOST,bench.HOST,bench.NANO])
            self.assertEqual(summarize(bench.records("test"))["correct"],2)
            with self.assertRaises(AssertionError):
                bench.batch("test",cases,both("trace"),offline=True)
            with self.assertRaises(ValueError):
                bench.batch("new",cases,both("trace"),offline=True)

    def test_no_credit_for_missing_verdict(self):
        rows=[dict(valid=v,verdict={},calls=1,counts=[0]*4,seconds=1,cost=0) for v in (True,False)]
        self.assertEqual(summarize(rows)["correct"],0)

class PortableFixtures(unittest.TestCase):
    def test_fresh_pairs(self):
        from portable_fresh import fresh
        from portable_outputs import outputs
        for build in (fresh,outputs):
            cases=list(build())
            self.assertEqual(len(cases),48)
            for (i,v,a),(j,w,b) in zip(cases[::2],cases[1::2],strict=True):
                self.assertEqual((v,w),(False,True))
                self.assertNotEqual(a,b)
                self.assertEqual(a["question"],b["question"])
                self.assertNotIn("valid",a)
                if build==fresh:
                    self.assertEqual(a["diff"],b["diff"])
                    self.assertNotEqual(a["proposedSource"],b["proposedSource"])

    def test_worker_order_and_scoring(self):
        from portable_workers import SETS,order,score
        self.assertEqual(len(set(order())),48)
        for case,fixtures in SETS.items():
            right="\n".join(f"{p} {a} {b}" for p,_,_,(a,b),_ in fixtures)
            self.assertEqual(score(case,right),(6,3))
            self.assertEqual(score(case,right.replace(fixtures[0][0],"other")),(6,2))
            self.assertEqual(score(case,"No answer"),(0,0))

    def test_caveats_do_not_count_as_answers(self):
        from analyze_portable_workers import clean,numbered
        lines="1. cache.js bypass immediate\n2. events.js closing warn\n3. theme.js jade compact"
        row=dict(case="client",answer=lines)
        self.assertTrue(clean(row))
        self.assertEqual(numbered(dict(row,answer=lines+"\nUnverified.")),3)
        self.assertFalse(clean(dict(row,answer=lines+"\nUnverified.")))
        self.assertEqual(numbered(dict(row,answer="INCOMPLETE\nINCOMPLETE\nINCOMPLETE\n"+lines)),0)

    def test_matched_decisions(self):
        from analyze_portable import paired
        r=dict(index="a",model="test",inputHash="a",valid=True,verdict=dict(revisions=[]))
        self.assertEqual(paired([dict(r,verdict={})],[r]),dict(gained=1,lost=0))
        with self.assertRaises(AssertionError):
            paired([r],[dict(r,inputHash="b")])

    def test_source_order_preserves_input(self):
        from portable_schedule import source_first
        from portable_fresh import fresh
        old={i:(valid,data) for i,valid,data in fresh()}
        changed=list(source_first())
        self.assertEqual(len(changed),12)
        for i,valid,data in changed:
            self.assertEqual(old[i],(valid,data))
            self.assertEqual(list(data)[-2:],["proposedSource","diff"])
            self.assertEqual(list(old[i][1])[-2:],["diff","proposedSource"])

    def test_campaign_totals(self):
        from verify_portable import totals
        self.assertEqual(totals(),dict(reviews=1867,research=48,calls=3048,
                                       tokens=4285283,usd=7.081283))
