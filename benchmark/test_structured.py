import json
import unittest
from analyze_structured import SOURCES, assemble


def reports(first="A fact", second="Another fact"):
    return [dict(answer=json.dumps(dict(source=s, first=first, second=second, gap=False)))
            for s in SOURCES]


class StructuredTest(unittest.TestCase):
    def test_format(self):
        items = reports()
        items[0]["answer"] = "```json\n" + items[0]["answer"] + "\n```"
        body, errors = assemble(items)
        self.assertEqual(errors, [])
        self.assertEqual(len(body.splitlines()), 6)
        self.assertEqual(body.splitlines()[-1], "6. `test/patches.test.js` A fact. Another fact.")

    def test_no_partial_output(self):
        for bad in ["", "not json", "[]", '{"gap":true,"gap":false}', "{}"]:
            items = reports()
            items[2]["answer"] = bad
            self.assertIsNone(assemble(items)[0])
        self.assertIsNone(assemble(reports()[:-1])[0])
        items = reports()
        items[0]["error"] = "stalled"
        self.assertIsNone(assemble(items)[0])

    def test_fields(self):
        for k, v in [("source", "../patches.js"), ("gap", True), ("gap", 0),
                     ("first", None), ("first", " "), ("second", "A fact"),
                     ("second", "two\nlines"), ("extra", "note")]:
            items = reports()
            items[0]["answer"] = json.dumps({**json.loads(items[0]["answer"]), k:v})
            self.assertIsNone(assemble(items)[0])

    def test_length_policies(self):
        items = reports("one " * 16, "two " * 14)
        self.assertIsNone(assemble(items)[0])
        self.assertIsNotNone(assemble(items, "worker")[0])
        items = reports("one " * 16, "two " * 15)
        self.assertIsNone(assemble(items, "worker")[0])
        self.assertIsNotNone(assemble(items, "total")[0])

    def test_total_includes_number_and_reference(self):
        items = reports("one " * 20, "two " * 20)
        for n in (17, 18):
            items[0] = reports("one " * n, "two " * 20)[0]
            body, errors = assemble(items, "total")
            if n == 17:
                self.assertEqual(len(body.split()), 249)
            else:
                self.assertIsNone(body)
                self.assertEqual(errors, ["answer reaches 250 words"])

    def test_sentence_diagnostic(self):
        items = reports("3. Checks patches.js:209. Test evidence.", "Matches hashes.")
        body, errors = assemble(items, "sentence")
        self.assertFalse(errors)
        self.assertIn("Checks patches.js:209. Matches hashes.", body)
        self.assertNotIn("Test evidence", body)

    def test_compact_references(self):
        items = reports("Checks hash (patches.js:212-213). More context.", "Rejects changes at line 149.")
        body, errors = assemble(items, "compact")
        self.assertEqual(errors, [])
        self.assertIn("`patches.js` Checks hash. Rejects changes.", body)

    def test_compact_can_lose_qualifications(self):
        # Negative control. A length check cannot establish semantic equivalence.
        items = reports("Overlapping edits fail. Identical edits are skipped.", "Checks ranges.")
        body, errors = assemble(items, "compact")
        self.assertEqual(errors, [])
        self.assertNotIn("Identical edits are skipped", body)
        self.assertIn("Identical edits are skipped", assemble(items, "total")[0])
