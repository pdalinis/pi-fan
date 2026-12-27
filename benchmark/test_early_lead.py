import json
from pathlib import Path
import tempfile
import unittest

from early_lead import FIXTURES, fixture
from analyze_early_lead import reduce_trial


class EarlyLeadTest(unittest.TestCase):
    def test_mapping_matches_account_and_rule(self):
        for spec in FIXTURES:
            with tempfile.TemporaryDirectory() as folder:
                work = Path(folder)
                fixture(work, spec)
                alias, path = (work / "registry.txt").read_text().strip().split(" -> ")
                event = json.loads((work / "incident.json").read_text())
                account = json.loads((work / event["accountFile"]).read_text())
                rule = json.loads((work / path).read_text())
                self.assertEqual((alias, account["policy"]), (spec[0], spec[0]))
                self.assertEqual((rule["maxAttempts"], rule["delaySeconds"]), spec[2:4])
                self.assertEqual((event["attempt"], account["account"]), spec[4:])

    def test_direct_verification_requires_a_timely_lead_and_successful_read(self):
        lead = dict(worker=2, notes=1, activity=[dict(alias="bronze", path="rules/r37.json")])
        account = dict(worker=2, readOK="accounts/a184.json")
        start = dict(worker=2, tool="read", args=dict(path="rules/r37.json"))
        success = dict(worker=2, readOK="rules/r37.json")
        lookup = dict(worker=2, tool="grep", args=dict(pattern="bronze"))
        def direct(events):
            return reduce_trial(dict(backend="local", mode="automatic", round=1,
                workers=[], seconds=1, answer="", warning=False, events=events,
                metrics=dict(models=[dict(model="test", calls=0, tokens=0)])))["direct"]
        self.assertTrue(direct([account, lead, start, success]))
        self.assertFalse(direct([account, lead, start]))
        self.assertFalse(direct([account, start, lead, success]))
        self.assertFalse(direct([account, lead, lookup, start, success]))
        self.assertFalse(direct([account, start, success]))
