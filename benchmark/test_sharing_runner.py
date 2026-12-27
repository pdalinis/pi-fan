"""Exercise each instrumented extension through Pi with a loopback provider."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
import unittest

from auto_planner import revised, structured
from early_lead import PLAN, QUESTION, FIXTURES, fixture, instrument
from sharing_runner import local_setup, trial


class Provider(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        tools = {t["function"]["name"]: t["function"] for t in body.get("tools", [])}
        text = "Complete."
        if "submit_plan" in tools:
            fields = tools["submit_plan"]["parameters"]["properties"]
            decision = {"coordination": {"relationship": "exchange", "workers": [1, 2],
                                         "finding": "Policy file"}} if "coordination" in fields else {"share": True}
            text = json.dumps({**PLAN, **decision})
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        for delta, finish in [({"role": "assistant", "content": text}, None), ({}, "stop")]:
            chunk = dict(id="fixture", object="chat.completion.chunk", created=0, model=body["model"],
                         choices=[dict(index=0, delta=delta, finish_reason=finish)])
            if finish:
                chunk["usage"] = dict(prompt_tokens=10, completion_tokens=2, total_tokens=12)
            self.wfile.write(("data: " + json.dumps(chunk) + "\n\n").encode())
        self.wfile.write(b"data: [DONE]\n\n")


class RunnerTest(unittest.TestCase):
    def test_instrumented_variants(self):
        with ThreadingHTTPServer(("127.0.0.1", 0), Provider) as server:
            def setup():
                name, model, config, credentials = local_setup()
                config["baseUrl"] = f"http://127.0.0.1:{server.server_port}/v1"
                return name, model, config, credentials

            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                for transform in (None, revised, structured):
                    result = trial(QUESTION, planner_only=True, transform=transform, model_setup=setup)
                    self.assertIs(result["details"]["decision"], True)
                    self.assertEqual([e["purpose"] for e in result["events"]], ["planning"])
                result = trial(QUESTION, sharing_mode="auto", model_setup=setup)
                self.assertEqual(result["details"]["sharing"], {"mode": "auto", "enabled": True})
                for mode in ("automatic", "matched"):
                    result = trial(QUESTION, share=True, fixed_plan=PLAN, model_setup=setup,
                                   fixture=lambda work: fixture(work, FIXTURES[0]),
                                   transform=lambda s: instrument(s, mode))
                    self.assertEqual(len(result["details"]["workers"]), 2)
                    self.assertFalse(any(e.get("purpose") == "planning" for e in result["events"]))
                    self.assertFalse(result["details"]["warning"])
            finally:
                server.shutdown()
