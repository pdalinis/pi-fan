"""Exercise the shipped package through Pi's install and RPC entry points."""

import json
import os
from pathlib import Path
import queue
import subprocess
import tarfile
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = Path(__file__).resolve().parents[1]


class FixtureProvider(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        tools = {item["function"]["name"] for item in body.get("tools", [])}
        if "submit_plan" in tools:
            answer = json.dumps([
                {"label": name, "task": f"Inspect {name}"}
                for name in ("CLI", "Tests", "Docs")
            ])
        elif "request_followups" in tools:
            answer = "Combined all three reports."
        else:
            with self.server.lock:
                self.server.active += 1
                self.server.peak = max(self.server.peak, self.server.active)
                if self.server.active == 2:
                    self.server.overlap.set()
            self.server.overlap.wait(timeout=2)
            time.sleep(0.05)
            with self.server.lock:
                self.server.active -= 1
            answer = "Investigation complete."

        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        for delta, finish in [({"role": "assistant", "content": answer}, None), ({}, "stop")]:
            chunk = {
                "id": "fixture", "object": "chat.completion.chunk", "created": 0,
                "model": body["model"],
                "choices": [{"index": 0, "delta": delta, "finish_reason": finish}],
            }
            self.wfile.write(("data: " + json.dumps(chunk) + "\n\n").encode())
        self.wfile.write(b"data: [DONE]\n\n")


class PackageTest(unittest.TestCase):
    def test_install_and_run(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            profile = work / "profile"
            profile.mkdir()
            env = {
                "PATH": os.environ["PATH"], "HOME": directory,
                "PI_CODING_AGENT_DIR": str(profile), "PI_OFFLINE": "1",
                "npm_config_cache": str(work / "npm-cache"),
            }
            packed = subprocess.check_output(
                ["npm", "pack", "--json", "--pack-destination", directory],
                cwd=ROOT, env=env, text=True, timeout=30,
            )
            archive = work / json.loads(packed)[0]["filename"]
            with tarfile.open(archive) as package:
                self.assertEqual(set(package.getnames()), {
                    "package/" + name for name in
                    ("index.js", "package.json", "LICENSE", "CHANGELOG.md", "README.md", "docs/images/fan-dashboard.png")
                })
                (work / "package").mkdir()
                for member in package.getmembers():
                    self.assertTrue(member.isfile(), member.name)
                    (work / member.name).parent.mkdir(parents=True, exist_ok=True)
                    (work / member.name).write_bytes(package.extractfile(member).read())
            subprocess.run(["pi", "install", "./package"], cwd=work, env=env,
                           check=True, capture_output=True, timeout=30)

            with ThreadingHTTPServer(("127.0.0.1", 0), FixtureProvider) as server:
                server.lock = threading.Lock()
                server.active = server.peak = 0
                server.overlap = threading.Event()
                threading.Thread(target=server.serve_forever, daemon=True).start()
                try:
                    (profile / "models.json").write_text(json.dumps({"providers": {"fixture": {
                        "baseUrl": f"http://127.0.0.1:{server.server_port}/v1",
                        "api": "openai-completions", "apiKey": "test",
                        "models": [{"id": "worker"}],
                    }}}))
                    self.check_run(work, env)
                    self.assertEqual(server.peak, 2)
                finally:
                    server.shutdown()

    def check_run(self, work, env):
        with subprocess.Popen(
            ["pi", "--offline", "--no-session", "--mode", "rpc", "--model", "fixture/worker"],
            cwd=work, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
        ) as proc:
            events = queue.Queue()

            def read_events():
                for line in proc.stdout:
                    events.put(json.loads(line))

            threading.Thread(target=read_events, daemon=True).start()

            def rpc(command, **fields):
                proc.stdin.write(json.dumps({"type": command, **fields}) + "\n")
                proc.stdin.flush()
                deadline = time.monotonic() + 20
                while time.monotonic() < deadline:
                    event = events.get(timeout=max(0.01, deadline - time.monotonic()))
                    if event.get("command") == command:
                        self.assertTrue(event["success"], event)
                        return event.get("data")
                self.fail(f"Timed out waiting for {command}")

            try:
                commands = {item["name"] for item in rpc("get_commands")["commands"]}
                self.assertTrue({"fan", "fd", "fan-models", "fan-workers", "fan-parallel", "fan-finish"} <= commands)
                rpc("prompt", message="/fan-workers 3")
                rpc("prompt", message="/fan-parallel 2")
                rpc("prompt", message="/fan inspect this project")
                result = rpc("get_messages")["messages"][-1]
                self.assertEqual(result["customType"], "fan-answer")
                self.assertIn("Combined all three reports.", result["content"])
                self.assertEqual([w["status"] for w in result["details"]["workers"]], ["Done"] * 3)
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
