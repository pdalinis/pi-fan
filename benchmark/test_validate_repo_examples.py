import json
from unittest import TestCase
from unittest.mock import patch

from analyze_example_prompt import BROKEN
from validate_repo_examples import OUT, blocks, check_block, cli, corpus, go_example


class ExampleValidationTest(TestCase):
    def test_extraction(self):
        diff="+++ b/README.md\n@@ -1 +1 @@\n ```go\n+text\n ```\n+\n+```sh\n+$ slugify X\n+x\n+```\n"
        self.assertEqual(list(blocks(diff)),[("sh","$ slugify X\nx")])

    def test_literal_args(self):
        self.assertEqual(cli('$ echo "X Y" | slugify --stdin --fallback "N/A"\nx-y'),
                         (["--stdin","--fallback","N/A"],"X Y\n","x-y"))
        self.assertEqual(cli('$ slugify -- X --fallback Y\nx-fallback-y'),
                         (["--","X","--fallback","Y"],"","x-fallback-y"))

    def test_unsupported(self):
        with patch("validate_repo_examples.subprocess.run") as runner:
            for lang,block in [("go","x := 3"),("bash","$ slugify foo"),("","$ other x\nx"),
                               ("sh","$ slugify foo | other\nfoo"),("python","print(3)")]:
                self.assertEqual(check_block(None,None,lang,block),dict(status="unsupported"))
            runner.assert_not_called()

    def test_capture_intermediate_state(self):
        body,expected=go_example('x := fs.StringSlice("x",nil,"")\n// *x == []string{"a"}\nfs.Set("x","b")\n// *x == []string{"b"}')
        self.assertEqual(expected,['[]string{"a"}','[]string{"b"}'])
        self.assertLess(body.index("fmt.Printf"),body.index("fs.Set"))

    def test_unknown_corpus(self):
        with patch("validate_repo_examples.payload",return_value={"diff":"changed"}), \
             patch("validate_repo_examples.fixture",return_value={"diff":"changed"}):
            with self.assertRaises(ValueError):
                corpus()

    def test_recorded_labels(self):
        rows=list(map(json.loads,OUT.read_text().splitlines()))
        self.assertEqual([r["index"] for r in rows],list(range(16))+list(reversed(range(16))))
        for first,second in zip(rows[:16],reversed(rows[16:]),strict=True):
            self.assertEqual(first["checks"],second["checks"])
            for r in (first,second):
                self.assertEqual(r["status"],"fail" if r["index"] in BROKEN else "pass")
                self.assertTrue(r["checks"])
                for check in r["checks"]:
                    self.assertIn(check["status"],("pass","mismatch","api_error"))
                    if check["status"]!="api_error":
                        self.assertEqual(check["actual"]==check["expected"],check["status"]=="pass")
