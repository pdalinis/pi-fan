"""Check archived previews, actual calls, latency measurements and exact answers offline."""

import json
import unittest
from pathlib import Path

from resume_study import NANO, SONNET, data
from routing.score import equal


class BatchLimitsTest(unittest.TestCase):
    def test_live_archive(self):
        archive = Path(__file__).with_name("batch_limits.jsonl")
        records = [json.loads(s) for s in archive.read_text().splitlines()]
        plans = {
            "preview": (False, 8),
            "blocked": (True, 8),
            "refresh-preview": (True, 1),
            "edited-preview": (False, 2),
            "edited-blocked": (True, 2),
        }
        calls = {"parallel": 8, "serial": 8, "edited": 2, "warm": 0, "still-warm": 0, "export": 0}
        self.assertEqual(len(records), 22)
        for model in [NANO, SONNET]:
            samples = [r for r in records if r["model"] == model]
            self.assertCountEqual([r["phase"] for r in samples], [*plans, *calls])
            for r in samples:
                phase = r["phase"]
                with self.subTest(model=model, phase=phase):
                    self.assertLessEqual(r["calls"], r["limit"])
                    self.assertGreater(r["seconds"], 0)
                    if not r["calls"]:
                        self.assertEqual((r["cost"], r["tokens"]), (0, 0))
                    if phase in plans:
                        plan = r["result"]
                        self.assertEqual(r["calls"], 0)
                        self.assertEqual((plan["blocked"], plan["initialCalls"]), plans[phase])
                        self.assertEqual(plan["reused"], 8 - plan["initialCalls"])
                        self.assertEqual(plan["dryRun"], phase.endswith("preview"))
                        rows = plan["rows"]
                    else:
                        self.assertEqual(r["calls"], calls[phase])
                        rows = r["result"]
                    self.assertEqual(len(rows), 8)
                    for i, row in enumerate(rows):
                        self.assertEqual(row["task"], i + 1)
                        self.assertEqual(row["file"], f"parcel-{i:02}.txt")
                        changed = i in (1, 4)
                        if phase in plans:
                            expected = "run"
                            if phase == "refresh-preview":
                                expected = "refresh" if i == 2 else "reuse"
                            elif phase.startswith("edited") and not changed:
                                expected = "reuse"
                            self.assertEqual(row["action"], expected)
                            self.assertNotIn("data", row)
                        else:
                            self.assertIsNone(row["error"])
                            rev = int(phase in ("edited", "export") and changed)
                            self.assertTrue(equal(data(i, rev), row["data"]))
