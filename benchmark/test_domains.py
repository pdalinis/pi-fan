"""Offline regression tests for research fixtures and the answer grader."""
import unittest
import csv
from pathlib import Path
from domain_cases import BUILDERS
from domain_runs import rescore
from domain_variants import assignments,VARIANTS

class Domains(unittest.TestCase):
    def test_archived_results(self):
        from domain_summary import verify
        self.assertTrue(verify())

    def test_single_pass_scope(self):
        src=Path("index.js").read_text()
        with_review=VARIANTS["cover"][1](src)
        once=VARIANTS["once"][1](src)
        def split(text):
            prefix,review=text.split("async function reviewFindings(")
            body,suffix=review.split("function workerActivity(")
            return prefix,body,suffix
        original,modified=split(with_review),split(once)
        self.assertEqual(original[::2],modified[::2])
        self.assertIn("tools: [tool]",original[1])
        self.assertIn("tools: []",modified[1])
        self.assertIn("requiredKeys: requestedKeys(question)",modified[1])

    def test_pairing(self):
        from domain_summary import compare
        first=dict(domain="inventory",seed=11,inputHash="abc",roles="S",mode="pi",seconds=10)
        second=dict(first,roles="SS",mode="direct",seconds=4)
        self.assertEqual(compare([second,first],"S-pi","SS-direct"),(1,1,2.5))
        for rows in ([first,second,second],[first,dict(second,inputHash="different")],
                     [first,dict(second,seed=12)],[first,dict(second,domain="incident")]):
            with self.assertRaises(AssertionError):
                compare(rows,"S-pi","SS-direct")

    def test_assignments_and_grades(self):
        for name,build in BUILDERS.items():
            for seed in (11,29,47):
                case=build(seed)
                self.assertEqual(case,build(seed))
                self.assertEqual(len(case.answers),6)
                plan=assignments(case.request)
                self.assertEqual(len(plan["tasks"]),3)
                lines=[]
                for key,(target,refs,_) in case.answers.items():
                    self.assertTrue(refs and refs.issubset(case.files))
                    self.assertEqual(sum(key+":" in t["task"] for t in plan["tasks"]),1)
                    lines.append(f"{key} | {target} | "+", ".join(sorted(refs)))
                answer="\n".join(lines)
                self.assertTrue(all(g["cited"] for g in rescore(case,answer).values()),name)
                self.assertFalse(any(g["correct"] for g in rescore(case,answer+"\n"+answer).values()))

    def test_answer_fields(self):
        case=BUILDERS["verification"](11)
        key,(target,refs,_)=next(iter(case.answers.items()))
        line=f"{key.upper()} | {target} | "+", ".join(refs)
        self.assertTrue(rescore(case,line+"\nNote: "+line)[key]["cited"])
        self.assertFalse(rescore(case,f"{key} | bogus | {target}")[key]["correct"])
        self.assertFalse(rescore(case,f"{key} | {target} | irrelevant.csv")[key]["cited"])

    def test_inventory_from_csv(self):
        for seed in (11,29,47,61,79,163,181,211,251,269):
            files=BUILDERS["inventory"](seed).files
            for site in ("lake","ridge","valley"):
                sizes={r["sku"]:int(r["units_per_box"]) for r in csv.DictReader(files[site+".tsv"].splitlines(),delimiter="\t")}
                entries=list(csv.DictReader(files[site+".csv"].splitlines()))
                latest={r["id"]:r for r in sorted(entries,key=lambda r:int(r["revision"]))}
                values={k:sizes[r["sku"]]*int(r["boxes"]) for k,r in latest.items() if r["status"]=="ACTIVE"}
                expected=BUILDERS["inventory"](seed).answers
                self.assertEqual(str(sum(values.values())),expected[site.upper()+"TOTAL"][0])
                self.assertEqual(max(values,key=values.get),expected[site.upper()+"MAX"][0])

    def test_variants(self):
        src=Path("index.js").read_text()
        for mode,(_,transform) in VARIANTS.items():
            variant=transform(src)
            self.assertNotEqual(src,variant,mode)
            self.assertIn("async function reviewPatch",variant)
            self.assertIn("checkPatch(preview)",variant)

    def test_shortlists_from_files(self):
        # Seed 419 draws a duplicate bid identifier before collision handling.
        for seed in (11,29,47,61,79,97,113,137,163,181,211,251,269,419):
            case=BUILDERS["named_bids"](seed)
            self.assertEqual(len(case.files),39)
            for track in ("ceramics","textiles","printing"):
                text=case.files[track+"-brief.md"]
                minimum=int(text.split("at least ")[1].split()[0])
                weekday=text.split("participants on ")[1].split(".")[0]
                eligible=[]
                for path,body in case.files.items():
                    if not path.startswith(track+"-") or path.endswith("-brief.md"):
                        continue
                    heading,*lines=body.splitlines()
                    fields=dict(s.split(": ",1) for s in lines)
                    if (fields["Status"]=="active" and fields["Available day"]==weekday
                            and fields["Step-free"]=="yes" and int(fields["Max attendance"])>=minimum):
                        eligible.append((int(fields["Equipment fee"])+int(fields["Room fee"]),heading[2:]))
                cost,winner=sorted(eligible)[0]
                self.assertEqual(case.answers[track.upper()+"BID"][0],winner)
                self.assertEqual(case.answers[track.upper()+"FEE"][0],str(cost))
