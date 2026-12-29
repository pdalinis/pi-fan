"""Offline grade and generator checks for batch iteration."""
import csv
from datetime import datetime, timedelta
import json
from pathlib import Path
import unittest
from batch_study import BUILDERS, PROMPTS, digest, score, transform, command, named_sources, source_style
from analyze_batch_study import extra_values, load, paired, verify


class BatchStudy(unittest.TestCase):
    def test_assignment_scoring(self):
        for name, build in BUILDERS.items():
            seed = 701 if name == 'archives' else 3
            case, tasks = build(seed)
            keys = list(case.answers)
            self.assertEqual(len(keys), 2 * len(tasks))
            rows = []
            for i, k in enumerate(keys):
                value, refs, _ = case.answers[k]
                self.assertTrue(refs <= case.files.keys())
                self.assertIn(k, tasks[i//2])
                rows.append(f"{k} | {value} | " + ", ".join(sorted(refs)))
            parts = ["\n".join(rows[i:i+2]) for i in range(0, len(keys), 2)]
            row = dict(domain=name, seed=seed, digest=digest(case,tasks), parts=parts, mode="base",
                       seconds=2, calls=3, role="N", counts=[4,1,0,5], posts=0, deliveries=0)
            self.assertEqual(score(row)[:2], [len(keys)] * 2)
            self.assertEqual(score(dict(row, parts=parts[1:]+parts[:1]))[:2], [0, 0])
            self.assertEqual(score(dict(row, parts=[parts[0]+"\n"+parts[0]]+parts[1:]))[0], len(keys)-2)

    def test_wrong_record(self):
        case, tasks = BUILDERS["trains"](67)
        row = dict(domain="trains", seed=67, digest=digest(case,tasks),
                   parts=["", "", "SOUTHID | 224 | South.csv\nSOUTHTIME | 07:29 | South.csv"],
                   mode="check", seconds=1, calls=1, role="N", counts=[1,0,0,1], posts=0, deliveries=0)
        self.assertEqual(score(row)[:3], [0, 0, 2])

    def test_departures(self):
        for seed in range(300):
            case, _ = BUILDERS["trains"](seed)
            for name, text in case.files.items():
                if not name.endswith(".csv"):
                    continue
                line = name.removesuffix(".csv").upper()
                departures = []
                for r in csv.DictReader(text.splitlines()):
                    if r["day"]=="SAT" and r["status"]=="ACTIVE":
                        when = datetime.strptime(r["listed"], "%H:%M") + timedelta(minutes=int(r["delay"]))
                        departures.append((when, int(r["id"])))
                when, winner = sorted(departures)[0]
                self.assertEqual(str(winner), case.answers[line+"ID"][0])
                self.assertEqual(when.strftime("%H:%M"), case.answers[line+"TIME"][0])

    def test_badge_chain(self):
        for seed in range(300):
            case, tasks = BUILDERS["badges"](seed)
            rows = list(csv.DictReader(case.files["badges.csv"].splitlines()))
            for task in tasks:
                badge = task.split()[2]
                record = max((r for r in rows if r["badge"]==badge), key=lambda r:int(r["revision"]))
                filename = record["source"]
                desk, locker = [s.split()[1] for s in case.files[filename].splitlines()]
                self.assertEqual(filename, case.answers[desk.upper()+"FILE"][0])
                self.assertEqual(locker, case.answers[desk.upper()+"LOCKER"][0])

    def test_prompt_overrides(self):
        source = Path("index.js").read_text()
        for prompt in PROMPTS.values():
            candidate = transform(source,prompt)
            self.assertIn(json.dumps(prompt),candidate)
            self.assertIn("checkPatch(preview)",candidate)

    def test_format_audit(self):
        row = dict(domain="trains", seed=67, parts=["NORTHID=224; NORTHTIME=07:29", "", ""])
        self.assertEqual(extra_values(row), ["NORTHID", "NORTHTIME"])
        self.assertEqual(extra_values(dict(row, parts=["NORTHID=2240; NORTHTIME=07:29 and 07:30", "", ""])), [])
        self.assertEqual(extra_values(dict(row, parts=["", "NORTHID=224", ""])), [])
        self.assertEqual(extra_values(dict(row, parts=["NORTHID=224; NORTHID=225", "", ""])), [])

    def test_sources_are_selected_from_assignment(self):
        case, tasks = BUILDERS["trains"](67)
        sources = named_sources(case, tasks)
        self.assertEqual(sources[0], ["policy.md", "North.csv"])
        self.assertEqual(sources[2], ["policy.md", "South.csv"])
        request = command(tasks, sources)
        self.assertEqual(request.count('--file "policy.md"'), 1)
        self.assertIn('--task --file "South.csv" Apply', request)
        for seed in (701,719,743):
            case,tasks = BUILDERS["archives"](seed)
            for files in named_sources(case,tasks):
                self.assertEqual(len(files),1)
                self.assertLessEqual(len(case.files[files[0]].encode()), 16384)

    def test_rental_totals(self):
        for seed in range(300):
            case, _ = BUILDERS["rentals"](seed)
            for path, text in case.files.items():
                if not path.endswith(".json"):
                    continue
                doc = json.loads(text)
                valid = {q["id"]:q["daily"]+q["cleaning"] for q in doc["quotes"]
                         if not (q["retired"] or q["test"])}
                key = doc["branch"].upper()
                self.assertEqual(case.answers[key+"COST"][0], str(min(valid.values())))
                self.assertEqual(case.answers[key+"UNIT"][0], min(valid,key=valid.get))

    def test_alternate_presentations(self):
        src = Path("index.js").read_text()
        for variant in ("rank","exact","text"):
            self.assertNotEqual(source_style(src,variant),src)
        self.assertEqual(source_style(src,"attach"),src)

    def test_matched_speeds(self):
        for study, baseline, expected in (("file","base",(31,30)), ("holdout","pi",(19,19))):
            rows = load(study)
            selected = [{(r["domain"], r["seed"], r["role"]) for r in rows
                         if r["mode"] == mode and r["score"][0] == 6} for mode in (baseline,"attach")]
            matched = [r for r in rows if (r["domain"], r["seed"], r["role"]) in selected[0] & selected[1]]
            self.assertEqual(paired(matched,baseline,"attach")[:2], expected)
            with self.assertRaises(AssertionError):
                paired(matched + [next(r for r in matched if r["mode"]=="attach")],baseline,"attach")

    def test_archive(self):
        verify()
