import json
from pathlib import Path
import unittest

from analyze_fallback import inspect
from fallback import BUNDLES, PROMPT, inputs
from schema_reports import payload
from synthesis import instrument


class FallbackTest(unittest.TestCase):
    def test_review_only_prompt_changes(self):
        for bundle in BUNDLES:
            _, _, results = inputs(bundle)
            src = Path("index.js").read_text()
            old = instrument(src, results, "current")
            brief = instrument(src, results, "brief_review")
            self.assertIn(json.dumps(PROMPT), brief)
            self.assertEqual(sum(a != b for a, b in zip(old.splitlines(), brief.splitlines(), strict=True)), 1)

    def test_paired_inputs(self):
        for i in range(1, 8):
            schema = payload(i, "schema")
            self.assertTrue(schema.pop("response_format")["json_schema"]["strict"])
            self.assertEqual(payload(i, "prompt"), schema)

    def test_literal_after_json_decoding(self):
        literal = r"/[\[\]]/"
        report = dict(source="patches.js", first="First and last braces.", second=literal, gap=False)
        def check(answer):
            return inspect(dict(question=7, answer=answer))
        self.assertTrue(check(json.dumps(report))["exact_literal"])
        report["second"] = "/[[]]/"
        self.assertFalse(check(json.dumps(report))["exact_literal"])
        self.assertEqual(check(json.dumps(report).replace("/[[]]/", literal))["error"], "invalid JSON")
