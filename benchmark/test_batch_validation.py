"""Offline checks for the batch comparison. Does not use model credentials."""
import csv
from datetime import datetime, timedelta
import json
import unittest

from batch_validation import fixture, jobs, metrics, OUT, MODES, NANO, SONNET
from domain_runs import rescore


class BatchFixtures(unittest.TestCase):
    def test_zone_lookup(self):
        case, _ = fixture("zones")
        def rows(filename):
            return [line.split("\t") for line in case.files[filename].splitlines()
                    if line and not line.startswith("#")]
        countries = dict(rows("iso3166.tab"))
        for code, _, zone, *_ in rows("zone.tab"):
            key = zone.split("/")[-1].upper()
            if key + "CODE" in case.answers:
                self.assertEqual(case.answers[key + "CODE"][0], code)
                self.assertEqual(case.answers[key + "NAME"][0], countries[code])
        known = {r[2].split("/")[-1].upper() for r in rows("zone.tab")}
        self.assertTrue(all(key[:-4] in known for key in case.answers))

    def test_train_times(self):
        case, _ = fixture("rail")
        for line in ("North", "South", "East"):
            trains = csv.DictReader(case.files[line + ".csv"].splitlines())
            depart, train = min((datetime.strptime(r["depart"], "%H:%M") +
                                 timedelta(minutes=int(r["delay"])), r["id"])
                                for r in trains if r["day"] == "SAT" and r["status"] == "active")
            self.assertEqual(case.answers[line.upper() + "ID"][0], train)
            self.assertEqual(case.answers[line.upper() + "TIME"][0], depart.strftime("%H:%M"))

    def test_missing_card(self):
        case, _ = fixture("exhibits")
        self.assertNotIn("Clay.txt", case.files)
        self.assertIn("Clay.txt", case.files["Clay.md"])
        def grade(answer):
            return rescore(case, answer)["CLAYART"]
        self.assertTrue(grade("CLAYART | UNKNOWN | Clay.md")["cited"])
        self.assertFalse(grade("CLAYART | Lee | Clay-draft.md")["correct"])
        self.assertFalse(grade("CLAYART | UNKNOWN | Clay.txt")["cited"])

    def test_task_boundaries(self):
        for name in ("rail", "zones", "exhibits"):
            case, tasks = fixture(name)
            self.assertEqual(len(tasks), 3)
            for key, (_, refs, _) in case.answers.items():
                self.assertEqual(sum(key in task for task in tasks), 1)
                self.assertTrue(refs <= case.files.keys())
            self.assertEqual(len(case.answers), 6)
            self.assertTrue(all(sum(key in task for key in case.answers) == 2 for task in tasks))

    def test_matrix(self):
        expected = {(name, model, mode) for name in ("exhibits", "rail", "zones")
                    for model in (NANO, SONNET) for mode in MODES}
        self.assertEqual(set(jobs()), expected)
        self.assertEqual(len(list(jobs())), len(expected))

    def test_controlled_zone_inputs(self):
        case, _ = fixture("localzones")
        source, _ = fixture("zones")
        self.assertEqual(case.files["lookup-A.tsv"], source.files["zone.tab"])
        self.assertEqual(case.files["lookup-B.tsv"], source.files["iso3166.tab"])
        self.assertEqual({k: a[0] for k,a in case.answers.items()},
                         {k: a[0] for k,a in source.answers.items()})

    def test_saved_runs(self):
        def read(name):
            rows = list(map(json.loads, OUT.with_name(name).read_text().splitlines()))
            for r in rows:
                correct, cited, seconds, calls, tokens, cost, posts, deliveries = metrics(r)
                self.assertTrue(0 <= cited <= correct <= 6)
                self.assertTrue(min(seconds, calls, tokens, cost) > 0)
                if r["mode"] != "share":
                    self.assertEqual((posts, deliveries), (0, 0))
                if r["case"] == "localzones":
                    self.assertTrue(set(r["paths"]) <= {".", "lookup-A.tsv", "lookup-B.tsv"})
                if r.get("task_first"):
                    self.assertNotIn("\x1b", r["answer"])
            return rows

        for file, queue in (("runs.jsonl", jobs()), ("localzones.jsonl", jobs(local=True)),
                            ("candidate.jsonl", jobs(candidate=True)), ("recheck.jsonl", jobs(recheck=True))):
            rows = read(file)
            self.assertEqual([(r["case"],r["model"],r["mode"]) for r in rows], list(queue))
            self.assertTrue(all(r.get("task_first", False) == (file in ("candidate.jsonl", "recheck.jsonl")) for r in rows))
        self.assertEqual([r["task_first"] for r in read("order.jsonl")], [True, False, False, True])
        self.assertEqual(len(read("diagnostic.jsonl")), 1)
        evidence = read("evidence.jsonl")
        self.assertEqual(len(evidence), 6)
        self.assertTrue(all(r["reminder"] and r["task_first"] for r in evidence))
