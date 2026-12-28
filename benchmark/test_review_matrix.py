import json
from pathlib import Path
import subprocess
import unittest

from mixed import SONNET, LOCAL
from review_gap import fixture, inject
from review_matrix import config, PAIRS
from sonnet import setup
from team_board import local_setup


class MatrixTest(unittest.TestCase):
    def test_providers(self):
        self.assertEqual(len(set(PAIRS.values())), 4)
        providers = {SONNET: setup, LOCAL: local_setup}
        for key,(parent,worker) in PAIRS.items():
            settings = config(key)
            self.assertIs(settings["model_setup"], providers[parent])
            self.assertIs(settings["worker_setup"] or settings["model_setup"], providers[worker])

    def test_only_one_gap(self):
        plan, full = fixture(False)
        fixed, missing = fixture(True)
        self.assertEqual(plan, fixed)
        self.assertEqual(full[:5], missing[:5])
        self.assertIn("Cover empty input", full[-1]["answer"])
        self.assertNotIn("Cover empty input", json.dumps([plan,missing]))
        self.assertTrue(json.loads(missing[-1]["answer"])["gap"])
        self.assertEqual(json.loads(full[-1]["answer"])["first"], json.loads(missing[-1]["answer"])["first"])

    def test_replay_allows_live_recovery(self):
        src = inject(Path("index.js").read_text(),fixture(True)[1])
        self.assertIn("if (!followupInput)",src)
        self.assertIn("eligible: !r.error",src)
        self.assertIn("await dispatchBatch()",src)
        subprocess.run(["node","--input-type=module","--check"], input=src, text=True, check=True)
