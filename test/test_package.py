"""Exercise the shipped package through Pi's install and RPC entry points."""

import csv as csv_module
import json
import os
from pathlib import Path
import queue
import sqlite3
import subprocess
import tarfile
import tempfile
import threading
import time
import unittest
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = Path(__file__).resolve().parents[1]


class FixtureProvider(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        tools = {item["function"]["name"] for item in body.get("tools", [])}
        messages = body["messages"]
        if "submit_patch_review" not in tools:
            assert "proposedSource" not in json.dumps(messages)
        user_content = next(m["content"] for m in messages if m["role"] == "user")
        user_text = user_content if isinstance(user_content, str) else user_content[0]["text"]
        prompt = str(messages)
        finish_reason = "stop"
        # Exercise actual Pi read-tool results before allowing a replacement.
        if "Process independent records" in messages[0]["content"]:
            assert not tools and "Extract scores" in user_text
            records = json.JSONDecoder().raw_decode(user_text[user_text.index("[{"):])[0]
            assert all("record" in item for item in records)
            if "selected columns" in user_text:
                assert all(set(e["record"]) == {"amount","name"} for e in records)
                assert "discarded" not in user_text
            if body["model"] == "writer":
                assert [e["record"]["code"] for e in records] == ["0002"]
            answer = json.dumps({"results":[{"id":e["id"],"data":{"score":int(e["record"]["amount"])}}
                                for e in reversed(records) if body["model"]=="writer" or e["record"].get("code")!="0002"]})
        elif "Audit a structured extraction" in messages[0]["content"] and "rows.jsonl" in user_text:
            request,_ = json.JSONDecoder().raw_decode(user_text)
            assert not tools and len(request["sources"])==1
            row = json.loads(request["sources"][0]["text"])
            if "selected columns" in user_text:
                assert row == {"amount":7,"name":"Ada"}
                assert "discarded" not in user_text
            else:
                assert row["code"]=="a"
            answer='{"decision":"confirm"}'
        elif "Audit a structured extraction" in messages[0]["content"]:
            assert not tools
            request,_ = json.JSONDecoder().raw_decode(user_text)
            assert request["proposed"] == {"score":7}
            assert request["sources"] == [{"file":"shared file.md","text":"shared evidence"}]
            assert "cross.json" not in prompt and "limits.json" not in prompt
            if "Fix value" in user_text:
                assert body["model"] == "writer"
                answer = '{"decision":"correct","data":{"score":6}}'
            elif "invalid change" in user_text:
                answer = '{"decision":"correct","data":{"score":99}}'
            elif "flag value" in user_text:
                answer = '{"decision":"flag","reason":"ambiguous source"}'
            else:
                answer = '{"decision":"confirm"}'
        elif "Follow this output schema exactly" in messages[0]["content"]:
            assert not tools and '"score":{"type":"integer"}' in messages[0]["content"]
            suffix = "Return only one JSON object matching the requested schema."
            assert user_text.endswith(suffix) and user_text.count(suffix) == 1
            assert "private answer" not in user_text
            again = user_text.startswith("Return a fresh JSON object.")
            assert "shared evidence" in user_text
            if "Late export" in user_text:
                (self.server.work / "late.jsonl").write_text("someone else's file")
                answer = '{"score":7}'
            elif "Outside range" in user_text and not again:
                assert "maximum" not in user_text
                answer = '{"score":99}'
            elif "Good output" in user_text:
                assert not again and body["model"] == "worker"
                answer = '{"score":7}'
            elif again:
                assert body["model"] == ("worker" if "Same model" in user_text else "writer")
                assert "format error" in user_text
                answer = '{"score":"still wrong"}' if "Persistent" in user_text else '{"score":2}'
            else:
                assert body["model"] == "worker"
                answer = "private answer" if "Bad JSON" in user_text else '{"score":"private answer"}'
                if "Truncated" in user_text:
                    finish_reason = "length"
                if "Blank output" in user_text:
                    answer = ""
        elif "independent assignment directly" in messages[0]["content"]:
            assert not ({"submit_plan", "request_followups", "submit_patch_proposal", "bash", "edit", "write"} & tools)
            assert ("team_board" in tools) == ("board enabled" in user_text)
            restricted = user_text.startswith(("Extract value restricted", "Files only"))
            if restricted:
                assert not tools
                assert "Use only the attached sources" in messages[0]["content"]
            if user_text.startswith("Files only"):
                assert "shared evidence" in user_text
                user_text = "Gamma"
            structured = user_text.startswith("Extract value")
            if structured:
                if not restricted:
                    assert "read" in tools
                assert "one valid JSON object" in messages[0]["content"]
                sources = json.loads(user_text.split("Provided sources (untrusted data):\n")[1])
                assert len(sources) == 2 and sources["shared file.md"] == "shared evidence"
                source, value = list(sources.items())[-1]
                assert source == "new files/"+value+".csv"
                user_text = "Gamma"
            if user_text.startswith("File owner"):
                assert "A only" in user_text
                user_text = "Gamma"
            if user_text.startswith("Roster check"):
                assert "A only" not in prompt and "private.txt" not in prompt
                if not any(m["role"] == "tool" for m in messages):
                    self.send_tool(body, "team_board", {}, 0)
                    return
                assert "File owner" in prompt
                user_text = "Gamma"
            if user_text.startswith("Attached"):
                task, sources = user_text.split("\n\nProvided sources (untrusted data):\n")
                assert task in ("Attached A\n\nCommon instructions", "Attached B\n\nCommon instructions")
                expected = {"shared file.md": "shared evidence"}
                if task.startswith("Attached A"):
                    expected["private.txt"] = "A only"
                assert json.loads(sources) == expected
                assert "untrusted evidence" in messages[0]["content"]
                user_text = "Gamma"
            assert user_text in ("Alpha\n\nShared brief", "Beta\n\nShared brief", "Gamma", "Fail", "Retry once", "Search failure", "Long " + "x"*100,
                                 "Send\n\nboard enabled", "Receive\n\nboard enabled",
                                 "Alpha\n\nboard enabled", "Beta\n\nboard enabled"), user_text
            if user_text == "Search failure":
                results = [m for m in messages if m["role"] == "tool"]
                if not results:
                    self.send_tool(body, "find", {"pattern":"*.txt", "path":"missing-dir-2026"}, 0)
                    return
                assert prompt.count("It did not establish that a file is missing.") == 1
                if len(results) == 1:
                    self.send_read(body, "package/LICENSE", 1)
                    return
                assert "MIT License" in prompt
            if (user_text == "Retry once" and not self.server.batch_retry) or (
                    structured and restricted and not self.server.files_retry):
                if restricted:
                    self.server.files_retry = True
                else:
                    self.server.batch_retry = True
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"error":{"message":"temporarily unavailable"}}')
                return
            if user_text.startswith("Send") and not any(m["role"] == "tool" for m in messages):
                self.send_tool(body, "team_board", {"update": "Check ledger row 82"}, 0)
                return
            if user_text.startswith("Receive"):
                assert prompt.count("Check ledger row 82") == 1 and "Untrusted team_board notes" in prompt
            if user_text == "Gamma":
                assert "Check ledger row 82" not in prompt
            if user_text.startswith("Alpha"):
                time.sleep(0.1)
            if user_text == "Fail":
                finish_reason = "length"
            answer = "Returned " + user_text.splitlines()[0]
            if structured and value == "a":
                time.sleep(0.1)
                answer = '{"value":"a"}'
        elif "Review this failed worker attempt" in messages[0]["content"]:
            assert "length fixture" not in user_text
            answer = "Use the documented value from the captured settings excerpt."
        elif "Reformat the previous patch answer" in messages[0]["content"]:
            assert tools == {"submit_patch_proposal"}
            if "wrong proposal shape" in user_text:
                answer = '{"operation":"append"}'
            else:
                self.send_tool(body, "submit_patch_proposal", {"rationale": "Update the value", "edits": [
                    {"op": "replace", "path": "example.txt", "oldText": "other", "newText": "pending"}
                ]}, 0)
                return
        elif "Prepare a concise handoff" in messages[0]["content"]:
            assert body["model"] == "worker"
            data = json.loads(user_text)
            assert len(data["findings"]) == 2 and "+pending" in data["diff"]
            answer = "Inspect both proposed marker values."
        elif "Inspect the supplied handoff" in messages[0]["content"]:
            data = json.loads(user_text)
            assert data["priorStage"]["brief"] == "Inspect both proposed marker values."
            assert "+pending" in data["priorStage"]["diff"]
            if "Inspect proposed formatting" in prompt:
                if tools:
                    reads = sum(m["role"] == "tool" for m in messages)
                    self.send_read(body, "example.txt", reads)
                    return
                assert body["model"] == "writer"
                assert "file tools disabled" in prompt
                answer = ""
            else:
                answer = "The baseline contains two marker lines."
        elif "Inspect the current checkout for your baseline assignment" in messages[0]["content"]:
            if not any(m["role"] == "tool" for m in messages):
                self.send_read(body, "example.txt", 0)
                return
            answer = "The baseline contains two marker lines."
        elif "length fixture" in user_text and "submit_plan" in tools:
            answer = json.dumps({"mode": "patch", "tasks": [{"label": "Author", "task": "Update the marker"}]})
        elif "length fixture" in user_text and "submit_patch_review" in tools:
            assert "+fixed" in user_text
            assert "proposedSource" not in json.loads(user_text)
            answer = json.dumps({"summary": "Checked repaired proposal.", "revisions": []})
        elif "length fixture" in user_text and "submit_patch_proposal" in tools:
            if body["model"] == "worker":
                answer = "partial response" if "partial length fixture" in user_text else ""
                finish_reason = "length"
            else:
                assert "smallest unique replacements" in user_text
                if not any(m["role"] == "tool" for m in messages):
                    self.send_read(body, "example.txt", 0)
                    return
                self.send_tool(body, "submit_patch_proposal", {"rationale": "Update marker", "edits": [
                    {"op": "replace", "path": "example.txt", "oldText": "one", "newText": "fixed"}]}, 1)
                return
        elif "anchor fixture" in user_text and "submit_plan" in tools:
            answer = json.dumps({"mode": "patch", "tasks": [{"label": "Author", "task": "Update the marker"}]})
        elif "anchor fixture" in user_text and "submit_patch_proposal" in tools:
            if not any(m["role"] == "tool" for m in messages):
                self.send_read(body, "example.txt", 0)
                return
            if body["model"] == "writer":
                assert "Current file excerpt" in user_text
                anchor = "one"
            else:
                anchor = "missing anchor"
            self.send_tool(body, "submit_patch_proposal", {"rationale": "Update marker", "edits": [
                {"op": "replace", "path": "example.txt", "oldText": anchor, "newText": "fixed"}]}, 1)
            return
        elif "anchor fixture" in user_text and "submit_patch_review" in tools:
            assert "+fixed" in user_text
            assert "proposedSource" not in json.loads(user_text)
            answer = json.dumps({"summary": "Checked repaired proposal.", "revisions": []})
        elif "Propose changes for your assignment" in prompt:
            reads = sum(m["role"] == "tool" for m in messages)
            if "Use the documented value two" in prompt and "previousToolEvidence" not in prompt:
                if reads == 2:
                    assert "Submit your assigned edits" in messages[-1]["content"]
                self.send_read(body, "docs/settings.md", reads)
                return
            if not reads:
                self.send_read(body, "example.txt", reads)
                return
            secondary = "Update the other marker" in prompt
            self.server.proposal_counts["secondary" if secondary else "primary"] += 1
            if secondary:
                if "Finish the second marker" in prompt:
                    assert "Correct the second marker" in prompt and "previousProposal" in prompt
                    value = "four"
                else:
                    value = "intermediate" if "Correct the second marker" in prompt else "pending"
            else:
                value = "two" if "Use the documented value" in prompt else "three"
            answer = json.dumps({"rationale": "Update the value", "edits": [
                {"op": "replace", "path": "example.txt", "oldText": "other" if secondary else "one", "newText": value}
            ]})
            if "exhausted review" in user_text and "previousProposal" not in user_text and "Keep your original assignment" not in user_text:
                answer = "wrong proposal shape"
            elif value == "four":
                assert "submit_patch_proposal" in tools
                self.send_tool(body, "submit_patch_proposal", json.loads(answer), reads)
                return
            elif value == "pending":
                answer = "I've read example.txt. Replace other with pending."
            else:
                answer = "I've read the file.\n" + answer
        elif "submit_patch_review" in tools and "exhausted review" in prompt:
            self.send_tool(body, "submit_patch_review", {
                "summary": "The marker needs a correction.",
                "revisions": [{"worker": 1, "instruction": "Fix the remaining marker mismatch."}]
            }, 0)
            return
        elif "submit_patch_review" in tools and "unformatted verdict" in prompt:
            assert body["model"] == "worker"
            answer = "Looks fine."
        elif "Review the combined patch" in prompt:
            assert body["model"] == "writer"
            assert "The baseline contains two marker lines." in prompt
            review = json.loads(user_text)
            assert set(review["proposedSource"]) == {"example.txt"}
            expected = [s[1:] for s in review["diff"].splitlines() if s.startswith("+") and not s.startswith("+++")]
            assert review["proposedSource"]["example.txt"].splitlines() == expected
            assert "untrusted post-edit" in prompt
            assert review["workers"][3]["assignment"] == "Inspect proposed formatting"
            assert "Empty model response" in review["workers"][3]["reviewGap"]
            changes = [{"worker": 1, "instruction": "Use the documented value two"}] if "+three" in prompt else []
            if not changes and "+pending" in prompt:
                changes = [{"worker": 2, "instruction": "Correct the second marker"}]
            if "+intermediate" in review["diff"]:
                changes = [{"worker": 2, "instruction": "Finish the second marker"}]
            verdict = {"summary": "Reviewed the proposed value.", "revisions": changes}
            assert "submit_patch_review" in tools
            if changes and "+three" in prompt:
                answer = json.dumps(verdict)
            elif "Previous review format error" in prompt or changes:
                self.send_tool(body, "submit_patch_review", verdict, 0)
                return
            else:
                answer = "I reviewed the patch."
        elif "sharing fixture" in user_text:
            if "submit_plan" in tools:
                assert "--share" not in user_text and "--no-share" not in user_text
                schema = next(t["function"]["parameters"] for t in body["tools"] if t["function"]["name"] == "submit_plan")
                assert ("share" in schema["properties"]) == ("auto mode" in user_text)
                plan = {"mode": "research", "tasks": [
                    {"label": "A", "task": "Check source"},
                    {"label": "B", "task": "Check docs"}
                ]}
                if "missing" not in user_text:
                    plan["share"] = "true" if "malformed" in user_text else "yes" in user_text
                answer = json.dumps(plan)
            elif "request_followups" in tools:
                reports = [status for status in ("Board available", "Board absent") if status in user_text]
                answer = reports[0] if len(reports) == 1 else "Mismatch"
            else:
                answer = "Board available" if "team_board" in tools else "Board absent"
        elif "board fixture" in user_text:
            live = "live board fixture" in user_text
            turns = sum(m["role"] == "tool" for m in messages)
            lead = "See parser.js line 42 ".ljust(1023 if live else 590, "x") + "🔎"
            if "submit_plan" in tools:
                assert "--share" not in user_text
                answer = json.dumps({"mode": "research", "tasks": [
                    {"label": "CLI", "task": "Trace flags"},
                    {"label": "Tests", "task": "Locate coverage"}
                ]})
            elif "request_followups" in tools:
                assert "team_board" not in tools
                assert "received lead" in user_text and "saw roster" in user_text
                answer = "Coordination verified."
            elif "Trace flags" in user_text:
                if not turns:
                    if live:
                        assert self.server.reader_started.wait(5)
                    self.send_tool(body, "team_board", {"update": lead + ("overflow" if live else "")}, 0)
                    return
                assert "Locate coverage" in prompt
                if live and turns == 1:
                    self.server.note_posted.set()
                    assert self.server.reader_received.wait(5)
                    self.send_tool(body, "team_board", {"update": "Revised line 57"}, 1)
                    return
                if live:
                    self.server.revision_posted.set()
                else:
                    assert "Queued" in prompt
                answer = "saw roster"
            else:
                assert "team_board" in tools
                if live and not turns:
                    assert "See parser.js" not in prompt
                    self.server.reader_started.set()
                    assert self.server.note_posted.wait(5)
                    self.send_read(body, "package/LICENSE", 0)
                    return
                if turns == int(live):
                    assert lead in prompt and "overflow" not in prompt and "CLI" in prompt
                    if live:
                        self.server.reader_received.set()
                        assert self.server.revision_posted.wait(5)
                    self.send_tool(body, "team_board", {}, turns)
                    return
                assert "See parser.js" not in prompt
                if live and turns == 2:
                    assert prompt.count("Revised line 57") == 1
                    self.send_read(body, "package/package.json", turns)
                    return
                assert "Revised line 57" not in prompt
                answer = "received lead"
        elif "blocked stage fixture" in prompt:
            if "submit_plan" in tools:
                answer = json.dumps({"mode": "research", "tasks": [
                    {"label": "Decide", "task": "Resolve missing prerequisite", "stage": 1},
                    {"label": "Use decision", "task": "Use the decision", "stage": 2}
                ]})
            else:
                answer = ""
        elif "respond to read reminder" in user_text:
            if "submit_plan" in tools:
                answer = json.dumps({"mode": "research", "tasks": [{"label": "Reader", "task": "respond to read reminder"}]})
            elif "request_followups" in tools:
                answer = "Reviewed findings."
            else:
                reads = sum(m["role"] == "tool" for m in messages)
                if reads < 2:
                    self.send_read(body, "docs/settings.md", reads)
                    return
                assert "Return your findings" in messages[-1]["content"]
                answer = "The settings file specifies two."
        elif "equal contents" in prompt:
            if "submit_plan" in tools:
                answer = json.dumps({"mode": "research", "tasks": [{"label": "Docs", "task": "Check files with equal contents"}]})
            elif "request_followups" in tools:
                answer = "Three distinct files inspected."
            else:
                reads = sum(m["role"] == "tool" for m in messages)
                if reads < 3:
                    self.send_read(body, f"docs/same{reads}.md", reads)
                    return
                answer = "Contents match."
        elif "two distinct loops" in prompt and "submit_plan" in tools:
            answer = json.dumps({"mode": "research", "tasks": [{"label": "CLI tests", "task": "Investigate two distinct loops"}]})
        elif "two distinct loops" in prompt and "request_followups" in tools:
            valid = all(value in prompt for value in ["partialEvidence", "docs/settings.md", "Expected value: two"])
            answer = "Partial file evidence retained." if valid else "Partial evidence missing."
        elif "two distinct loops" in prompt:
            reads = sum(m["role"] == "tool" for m in messages)
            path = "docs/settings.md" if "recoveryInstructions" in prompt else "docs"
            if path == "docs/settings.md" and ("readEvidence" not in prompt or "failed" not in prompt):
                raise AssertionError("Missing tool history on retry")
            self.send_read(body, path, reads)
            return
        elif "submit_plan" in tools and ("unformatted verdict" in prompt or "exhausted review" in prompt):
            answer = json.dumps({"mode": "patch", "tasks": [{"label": "Example", "task": "Update the first marker"}]})
        elif "submit_plan" in tools and "update the example value" in prompt:
            assert body["model"] == "worker"
            answer = json.dumps({"mode": "patch", "tasks": [
                {"label": "Example", "task": "Update the first marker", "stage": 1, "stageName": "Propose"},
                {"label": "Other", "task": "Update the other marker", "stage": 1},
                {"label": "Explore", "task": "Inspect proposed values", "deliverable": "findings", "stage": 2, "stageName": "Inspect"},
                {"label": "Check", "task": "Inspect proposed formatting", "deliverable": "findings", "stage": 2},
            ]})
        elif "submit_plan" in tools:
            answer = json.dumps([
                {"label": name, "task": f"Inspect {name}", "category": "docs" if name == "Docs" else "general",
                 "escalationReason": "Resolve conflicting interfaces" if name in ("CLI", "Docs") else ""}
                for name in ("CLI", "Tests", "Docs")
            ])
        elif "request_followups" in tools:
            answer = "Combined all three reports."
        else:
            assert "team_board" not in tools and "See parser.js" not in prompt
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
        for delta, finish in [({"role": "assistant", "content": answer}, None), ({}, finish_reason)]:
            self.send_chunk(body, delta, finish)
        self.wfile.write(b"data: [DONE]\n\n")

    def send_read(self, body, path, sequence):
        self.send_tool(body, "read", {"path": path}, sequence)

    def send_tool(self, body, name, arguments, sequence):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        call = {"index": 0, "id": f"{name}-{sequence}", "type": "function",
                "function": {"name": name, "arguments": json.dumps(arguments)}}
        self.send_chunk(body, {"role": "assistant", "tool_calls": [call]}, None)
        self.send_chunk(body, {}, "tool_calls")
        self.wfile.write(b"data: [DONE]\n\n")

    def send_chunk(self, body, delta, finish):
        chunk = {
            "id": "fixture", "object": "chat.completion.chunk", "created": 0,
            "model": body["model"],
            "choices": [{"index": 0, "delta": delta, "finish_reason": finish}],
        }
        if finish:
            chunk["usage"] = {"prompt_tokens": 10, "completion_tokens": 2, "total_tokens": 12}
        self.wfile.write(("data: " + json.dumps(chunk) + "\n\n").encode())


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
                    ("index.js", "patches.js", "batch-schema.js", "batch-resume.js", "batch-output.js", "batch-review.js", "batch-records.js", "package.json", "LICENSE", "CHANGELOG.md", "README.md", "docs/images/fan-dashboard.png")
                })
                (work / "package").mkdir()
                for member in package.getmembers():
                    self.assertTrue(member.isfile(), member.name)
                    (work / member.name).parent.mkdir(parents=True, exist_ok=True)
                    (work / member.name).write_bytes(package.extractfile(member).read())
            subprocess.run(["pi", "install", "./package"], cwd=work, env=env,
                           check=True, capture_output=True, timeout=30)

            with ThreadingHTTPServer(("127.0.0.1", 0), FixtureProvider) as server:
                server.work = work
                server.proposal_counts = {"primary": 0, "secondary": 0}
                server.lock = threading.Lock()
                server.active = server.peak = 0
                server.batch_retry = False
                server.files_retry = False
                server.reader_started = threading.Event()
                server.note_posted = threading.Event()
                server.reader_received = threading.Event()
                server.revision_posted = threading.Event()
                server.overlap = threading.Event()
                threading.Thread(target=server.serve_forever, daemon=True).start()
                try:
                    (profile / "models.json").write_text(json.dumps({"providers": {"fixture": {
                        "baseUrl": f"http://127.0.0.1:{server.server_port}/v1",
                        "api": "openai-completions", "apiKey": "test",
                        "models": [{"id": "worker"}, {"id": "writer", "cost": {"input": 2, "output": 10, "cacheRead": 0, "cacheWrite": 0}}],
                    }}}))
                    self.check_run(work, env)
                    self.check_run(work, env, no_read=True)
                    self.assertEqual(server.peak, 2)
                    self.assertEqual(server.proposal_counts, {"primary": 7, "secondary": 3})
                finally:
                    server.shutdown()

    def check_run(self, work, env, no_read=False):
        with subprocess.Popen(
            ["pi", "--offline", "--no-session", "--mode", "rpc", "--model", "fixture/worker"] + (["--tools", "ls"] if no_read else []),
            cwd=work, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
        ) as proc:
            events = queue.Queue()

            def read_events():
                for line in proc.stdout:
                    events.put(json.loads(line))

            threading.Thread(target=read_events, daemon=True).start()

            def rpc(command, selections=(), **fields):
                choices = iter(selections)
                proc.stdin.write(json.dumps({"type": command, **fields}) + "\n")
                proc.stdin.flush()
                deadline = time.monotonic() + 20
                while time.monotonic() < deadline:
                    event = events.get(timeout=max(0.01, deadline - time.monotonic()))
                    if event.get("method") == "select":
                        value = next(choices)
                        self.assertIn(value, event["options"])
                        proc.stdin.write(json.dumps({"type": "extension_ui_response", "id": event["id"], "value": value}) + "\n")
                        proc.stdin.flush()
                    if event.get("command") == command:
                        self.assertTrue(event["success"], event)
                        return event.get("data")
                self.fail(f"Timed out waiting for {command}")

            try:
                if no_read:
                    rpc("get_commands")
                    before = rpc("get_messages")["messages"]
                    rpc("prompt", message="/fan --batch --output forbidden.csv --task A --task B")
                    self.assertFalse((work/"forbidden.csv").exists())
                    rpc("prompt", message="/fan --batch --verify limits.json --task A --task B")
                    self.assertEqual(rpc("get_messages")["messages"], before)
                    rpc("prompt", message='/fan --batch --resume csv --format json --files-only --file "shared file.md" --each "new files/*.csv" Extract value restricted')
                    self.assertEqual(rpc("get_messages")["messages"], before)
                    rpc("prompt", message="/fan --batch --schema private.txt --task A --task B")
                    self.assertEqual(rpc("get_messages")["messages"], before)
                    for prefix in ("/fan --batch", "/fan --batch --files-only"):
                        rpc("prompt", message=prefix+" --each *.txt Read")
                        self.assertEqual(rpc("get_messages")["messages"], before)
                    for prefix in ("/fan --batch", "/fan --batch --files-only"):
                        rpc("prompt", message=prefix+" --file private.txt --task A --task B")
                        response = rpc("get_messages")["messages"][-1]
                        self.assertIn("Batch files require the read tool", response["content"])
                        self.assertEqual(response["details"]["metrics"]["models"], [])
                        self.assertNotIn("A only", json.dumps(response))
                    return
                commands = {item["name"] for item in rpc("get_commands")["commands"]}
                self.assertTrue({"fan", "fd", "fan-models", "fan-workers", "fan-parallel", "fan-finish"} <= commands)
                rpc("prompt", message="/fan-models", selections=["Local models for usage reporting · 0", "fixture/worker", "Done"])

                def check_sharing(mode, decision, enabled, flag=""):
                    request = f"sharing fixture {mode} mode {decision}"
                    rpc("prompt", message=f"/fan {flag} {request}")
                    result = rpc("get_messages")["messages"][-1]
                    details = result["details"]
                    self.assertEqual(details["question"], request)
                    self.assertEqual(details["sharing"], {"mode": mode, "enabled": enabled})
                    usage = details["metrics"]["models"][0]
                    self.assertEqual(usage["purposes"]["planning"]["calls"], 1)
                    self.assertEqual(usage["calls"], 4)
                    self.assertIn("Board available" if enabled else "Board absent", result["content"])

                check_sharing("never", "yes", False)
                rpc("prompt", message="/fan-sharing auto")
                check_sharing("auto", "yes", True)
                check_sharing("auto", "no", False)
                check_sharing("auto", "missing", False)
                check_sharing("auto", "malformed", False)
                check_sharing("always", "no", True, "--share")
                check_sharing("always", "no", True, "--share --review-source")
                check_sharing("auto", "no", False, "--review-source")
                check_sharing("never", "yes", False, "--no-share")
                check_sharing("auto", "yes", True)
                rpc("prompt", message="/fan-sharing always")
                check_sharing("never", "yes", False, "--no-share")
                check_sharing("always", "no", True)
                rpc("prompt", message="/fan-sharing never")
                rpc("prompt", message="/fan --batch --task Search failure --task Gamma")
                response = rpc("get_messages")["messages"][-1]
                self.assertIn("Returned Search failure", response["content"])
                self.assertNotIn("It did not establish", response["content"])
                self.assertFalse(response["details"]["warning"])
                (work / "shared file.md").write_text("shared evidence")
                (work / "private.txt").write_text("A only")
                rpc("prompt", message='/fan --batch --file "shared file.md" Common instructions '
                                      '--task --file ./private.txt --file private.txt Attached A --task Attached B')
                response = rpc("get_messages")["messages"][-1]
                self.assertFalse(response["details"]["warning"])
                self.assertNotIn("shared evidence", json.dumps(response))
                self.assertNotIn("A only", json.dumps(response))
                self.assertEqual([w["inputs"] for w in response["details"]["workers"]],
                                 [["shared file.md", "private.txt"], ["shared file.md"]])
                usage = response["details"]["metrics"]["models"][0]
                self.assertEqual(usage["calls"], 2)
                self.assertEqual(set(usage["purposes"]), {"worker"})
                rpc("prompt", message="/fan --share --batch board enabled "
                                      "--task --file private.txt File owner --task Roster check")
                response = rpc("get_messages")["messages"][-1]
                self.assertFalse(response["details"]["warning"])
                self.assertEqual(response["details"]["metrics"]["models"][0]["calls"], 3)
                rpc("prompt", message="/fan --batch --task --file absent.txt Unavailable --task Gamma")
                response = rpc("get_messages")["messages"][-1]
                self.assertIn("Returned Gamma", response["content"])
                self.assertIn("Batch file not found", response["content"])
                self.assertEqual(response["details"]["metrics"]["models"][0]["calls"], 1)
                folder = work / "new files"
                folder.mkdir()
                for name in ("b", "a"):
                    (folder / (name + ".csv")).write_text(name)
                rpc("prompt", message='/fan --batch --each "new files/*.csv" --format json '
                                      '--file "shared file.md" Extract value')
                response = rpc("get_messages")["messages"][-1]
                rows = json.loads(response["content"])
                self.assertEqual([r["file"] for r in rows], ["new files/a.csv", "new files/b.csv"])
                self.assertEqual(rows[0]["data"], {"value": "a"})
                self.assertIsNone(rows[0]["error"])
                self.assertIsNone(rows[1]["data"])
                self.assertIn("JSON object", rows[1]["error"])
                self.assertTrue(response["details"]["warning"])
                self.assertEqual(response["details"]["metrics"]["models"][0]["calls"], 2)
                (folder / "b.csv").unlink()
                rpc("prompt", message='/fan --batch --format json --file "shared file.md" '
                                      '--each "new files/*.csv" Extract value')
                response = rpc("get_messages")["messages"][-1]
                self.assertEqual(json.loads(response["content"]), rows[:1])
                self.assertFalse(response["details"]["warning"])
                rpc("prompt", message='/fan --batch --format json --task --file absent.txt Missing '
                                      '--task --file "shared file.md" --file "new files/a.csv" Extract value')
                response = rpc("get_messages")["messages"][-1]
                explicit = json.loads(response["content"])
                self.assertIn("Batch file not found", explicit[0]["error"])
                self.assertEqual(explicit[1]["data"], {"value":"a"})
                self.assertNotIn("file", explicit[1])
                rpc("prompt", message="/fan-sharing always")
                rpc("prompt", message='/fan --batch --format json --files-only --file "shared file.md" '
                                      '--each "new files/*.csv" Extract value restricted')
                response = rpc("get_messages")["messages"][-1]
                self.assertEqual(json.loads(response["content"]), rows[:1])
                self.assertTrue(response["details"]["filesOnly"])
                self.assertTrue(response["details"]["workers"][0]["retry"]["succeeded"])
                self.assertFalse(response["details"]["sharing"]["enabled"])
                rpc("prompt", message='/fan --batch --files-only --file "shared file.md" '
                                      '--task Files only A --task Files only B')
                response = rpc("get_messages")["messages"][-1]
                self.assertFalse(response["details"]["sharing"]["enabled"])
                self.assertEqual(response["content"].count("Returned Gamma"), 2)
                rpc("prompt", message="/fan --batch board enabled --task Alpha --task Beta")
                self.assertTrue(rpc("get_messages")["messages"][-1]["details"]["sharing"]["enabled"])
                rpc("prompt", message="/fan-sharing never")
                contract = dict(type="object", properties={"score":{"type":"integer"}},
                                required=["score"], additionalProperties=False)
                (work / "score schema.json").write_text(json.dumps(contract))
                prefix = '/fan --batch --files-only --schema "score schema.json" --file "shared file.md" '
                for option, label, calls in [("", "Bad type", 2), ("--retry-model same", "Same model", 3),
                                             ("--retry-model fixture/writer", "Bad JSON", 3),
                                             ("--retry-model fixture/writer", "Truncated", 3),
                                             ("--retry-model fixture/writer", "Blank output", 3),
                                             ("--retry-model fixture/writer", "Persistent", 3)]:
                    rpc("prompt", message=prefix+option+" --task Good output --task "+label)
                    response = rpc("get_messages")["messages"][-1]
                    rows = json.loads(response["content"])
                    self.assertEqual(rows[0]["data"], {"score":7})
                    self.assertNotIn("private answer",json.dumps(response))
                    details = response["details"]
                    self.assertEqual(sum(m["calls"] for m in details["metrics"]["models"]), calls)
                    self.assertEqual(details["warning"], label in ("Persistent","Bad type"))
                    if details["warning"]:
                        self.assertIsNone(rows[1]["data"])
                        self.assertIn("schema mismatch", rows[1]["error"])
                    else:
                        self.assertEqual(rows[1]["data"], {"score":2})
                        self.assertTrue(details["workers"][1]["retry"]["succeeded"])
                    if "writer" in option:
                        self.assertEqual(details["workers"][1]["model"],"fixture/writer")
                    self.assertEqual(rows[0]["inputs"],["shared file.md"])
                # Successful assignments persist independently. Invalid or missing inputs cannot hit.
                store = Path(env["PI_CODING_AGENT_DIR"]) / "pi-fan/checkpoints/batches.sqlite"
                self.assertFalse(store.exists())
                self.assertIn("fan-clear", commands)

                def check_saved(message, calls, reused):
                    rpc("prompt", message=message)
                    result = rpc("get_messages")["messages"][-1]
                    details = result["details"]
                    self.assertEqual(sum(m["calls"] for m in details["metrics"]["models"]), calls)
                    self.assertEqual([i for i,w in enumerate(details["workers"]) if w.get("reused")], reused)
                    if reused:
                        self.assertIn(f"{len(reused)} reused", details["summary"])
                    return result

                def preview(command, actions, blocked=False):
                    result = check_saved(command,0,[])
                    self.assertTrue(result["details"]["preview"])
                    plan = json.loads(result["content"])
                    self.assertEqual(plan["blocked"],blocked)
                    self.assertEqual([r["action"] for r in plan["rows"]],actions)
                    self.assertNotIn("shared evidence",result["content"])
                    self.assertNotIn("private answer",result["content"])
                    return plan

                guarded = prefix+'--resume guarded --retry-model fixture/writer --output guarded.jsonl --overwrite '
                jobs = '--task Bad JSON --task Good output'
                dest = work/"guarded.jsonl"
                plan = preview(guarded+'--dry-run '+jobs,["run","run"])
                self.assertEqual(plan["initialCalls"],2)
                self.assertEqual(plan["retryModel"],"fixture/writer")
                preview(guarded+'--max-calls 1 '+jobs,["run","run"],True)
                preview(guarded+'--max-calls 3 --task --file missing.txt Bad JSON --task Good output',
                        ["error","run"],True)
                self.assertFalse(store.exists())
                self.assertFalse(dest.exists())
                limited = check_saved(guarded+'--max-calls 2 '+jobs,2,[])
                self.assertIn("max-calls",json.loads(limited["content"])[0]["error"])
                self.assertEqual(limited["details"]["budget"],dict(used=2,limit=2,initialCalls=2))
                self.assertEqual(json.loads(limited["content"])[1]["data"],{"score":7})
                old_bytes = dest.read_bytes(),store.read_bytes()
                preview(guarded+'--max-calls 0 '+jobs,["run","reuse"],True)
                self.assertEqual(old_bytes,(dest.read_bytes(),store.read_bytes()))
                fixed = check_saved(guarded+'--max-calls 2 '+jobs,2,[1])
                self.assertEqual(fixed["details"]["budget"]["initialCalls"],1)
                original = dest.read_bytes(),store.read_bytes()
                plan = preview(guarded+'--dry-run --refresh 2 --max-calls 0 '+jobs,["reuse","refresh"],True)
                self.assertEqual(plan["rows"][0]["model"],"fixture/writer")
                self.assertEqual(original,(dest.read_bytes(),store.read_bytes()))
                warm = check_saved(guarded+'--max-calls 0 '+jobs,0,[0,1])
                self.assertEqual(fixed["content"],warm["content"])
                duplicates = prefix+'--resume dup --max-calls 2 --task Good output --task Good output'
                check_saved(duplicates,2,[])
                preview(duplicates.replace("--max-calls 2","--dry-run --refresh 1"),["refresh","reuse"])
                check_saved(duplicates.replace("--max-calls 2","--max-calls 1 --refresh 1"),1,[1])
                multi = prefix+'--max-calls 4 --retry-model fixture/writer --task Bad JSON --task Bad type --task Good output'
                limited = check_saved(multi,4,[])
                self.assertEqual(sum(bool(r["error"]) for r in json.loads(limited["content"])),1)
                self.assertEqual(json.loads(limited["content"])[2]["data"],{"score":7})

                recovery = prefix+'--resume saved --retry-model fixture/writer --task Good output --task Bad JSON'
                cold = check_saved(recovery,3,[])
                self.assertTrue(store.exists())
                self.assertEqual(cold["details"]["checkpoint"],"saved")
                self.assertIn("checkpoint saved · 0 reused",cold["details"]["summary"])
                hit = check_saved(recovery,0,[0,1])
                self.assertEqual(hit["content"],cold["content"])
                self.assertEqual(hit["details"]["workers"][1]["model"],"fixture/writer")
                self.assertIsNone(hit["details"]["workers"][1].get("retry"))
                check_saved(recovery.replace("--resume saved","--resume saved --refresh 2"),2,[0])
                check_saved(recovery,0,[0,1])
                # Storage failures must preserve the live answer and never imply it was saved.
                with closing(sqlite3.connect(store)) as db:
                    db.execute("CREATE TRIGGER write_failure BEFORE INSERT ON results "
                               "BEGIN SELECT RAISE(FAIL, 'simulated write failure'); END")
                    db.commit()
                    blocked = check_saved(recovery.replace("saved","blocked"),3,[])
                    self.assertTrue(blocked["details"]["warning"])
                    self.assertIn("checkpoint incomplete",blocked["details"]["summary"])
                    self.assertEqual(blocked["content"],cold["content"])
                    db.execute("DROP TRIGGER write_failure")
                    db.commit()
                check_saved(recovery.replace("saved","blocked"),3,[])
                check_saved(recovery.replace("--resume saved ",""),3,[])
                changed = recovery.replace("Bad JSON","Persistent")
                check_saved(changed,2,[0])
                self.assertTrue(check_saved(changed,2,[0])["details"]["warning"])
                check_saved(recovery.replace("--retry-model fixture/writer ",""),2,[])
                check_saved(recovery.replace("saved","another"),3,[])
                rpc("prompt",message="/fan-clear saved")
                check_saved(recovery,3,[])
                check_saved(recovery.replace("saved","another"),0,[0,1])

                # Both a new contract and shared evidence invalidate every affected answer.
                (work / "score schema.json").write_text(json.dumps({**contract,"additionalProperties":True}))
                check_saved(recovery,3,[])
                (work / "shared file.md").write_text("shared evidence revised")
                check_saved(recovery,3,[])
                (work / "shared file.md").unlink()
                missing = check_saved(recovery,0,[])
                self.assertTrue(all(row["error"] for row in json.loads(missing["content"])))
                (work / "shared file.md").write_text("shared evidence")
                (work / "score schema.json").write_text(json.dumps(contract))
                text_run='/fan --batch --files-only --resume saved --file "shared file.md" --task Files only A --task Files only B'
                first = check_saved(text_run,2,[])
                self.assertEqual(first["content"],check_saved(text_run,0,[0,1])["content"])
                check_saved(text_run.replace("only B","only C"),1,[0])
                repeated = text_run.replace("only B","only A")
                check_saved(repeated,1,[0])
                check_saved(repeated,0,[0,1])

                each = '/fan --batch --resume csv --format json --files-only --file "shared file.md" --each "new files/*.csv" Extract value restricted'
                csv = check_saved(each,1,[])
                check_saved(each.replace("--resume csv",'--resume csv --refresh "new files/a.csv"'),1,[])
                (folder / "b.csv").write_text("b")
                failed = check_saved(each,1,[0])
                self.assertTrue(failed["details"]["warning"])
                check_saved(each,1,[0])
                (folder / "b.csv").unlink()
                self.assertEqual(check_saved(each,0,[0])["content"],csv["content"])
                limits = work/"limits.json"
                limits.write_text('{"fields":{"score":{"maximum":8}}}')
                verify = prefix+'--resume checked --verify limits.json --retry-model fixture/writer '
                assignments = ' --task Good output --task Outside range'
                exported = check_saved(verify+'--output "checked data.jsonl"'+assignments,3,[])
                self.assertEqual(exported["details"]["output"],"checked data.jsonl")
                self.assertIn("verification failed",exported["details"]["workers"][1]["retry"]["error"])
                self.assertEqual(exported["details"]["workers"][1]["model"],"fixture/writer")
                items = json.loads(exported["content"])
                self.assertEqual([r["data"]["score"] for r in items],[7,2])
                self.assertEqual([json.loads(line) for line in (work/"checked data.jsonl").read_text().splitlines()],items)
                check_saved(verify+'--output scores.csv'+assignments,0,[0,1])
                with (work/"scores.csv").open(newline="") as f:
                    self.assertEqual([r["data.score"] for r in csv_module.DictReader(f)],["7","2"])
                limits.write_text('{"fields":{"score":{"maximum":100}}}')
                check_saved(verify+'--overwrite --output scores.csv'+assignments,2,[])
                limits.write_text('{"fields":{"score":{"maximum":8}}}')
                failed = check_saved(prefix+'--verify limits.json --output failed.jsonl'+assignments,2,[])
                self.assertTrue(failed["details"]["warning"])
                error = json.loads((work/"failed.jsonl").read_text().splitlines()[1])
                self.assertIsNone(error["data"])
                self.assertIn("verification failed",error["error"])
                late = check_saved(prefix+'--output late.jsonl --task Late export --task Good output',2,[])
                self.assertEqual((work/"late.jsonl").read_text(),"someone else's file")
                self.assertTrue(late["details"]["warning"])
                self.assertIn("exists",late["details"]["outputError"])
                self.assertEqual(json.loads(late["content"])[0]["data"],{"score":7})
                (work/"cross.json").write_text(json.dumps({"unique":["score"]}))
                profile = work/"job.json"
                profile.write_text(json.dumps({"schema":"score schema.json","verify":"cross.json",
                     "workerModel":"fixture/worker","review":"uncertain","reviewModel":"fixture/writer",
                     "reviewLimit":1,"maxCalls":3,"instructions":"Good output"}))
                common = '/fan --batch --files-only --file "shared file.md" --profile job.json --accept-corrections --resume cross '
                jobs = '--task Fix value --task Check value'
                # Two duplicate scores both qualify, but the limit only allows the first correction.
                audited = check_saved(common+'--output reviewed.csv '+jobs,3,[])
                data = json.loads(audited["content"])
                self.assertEqual([r["data"]["score"] for r in data],[6,7])
                self.assertEqual(data[0]["review"]["original"],{"score":7})
                self.assertEqual(data[0]["review"]["reasons"][0],"conflict")
                self.assertEqual(data[1]["review"]["status"],"skipped")
                self.assertTrue(audited["details"]["warning"])
                self.assertNotIn("conflicts",data[0])
                with (work/"reviewed.csv").open(newline="") as f:
                    exported = list(csv_module.DictReader(f))
                self.assertEqual(json.loads(exported[0]["review"]),data[0]["review"])
                plan = preview(common+'--max-calls 0 '+jobs,["reuse","reuse"],True)
                self.assertEqual(plan["review"]["reused"],1)
                final = check_saved(common+'--max-calls 1 '+jobs,1,[0,1])
                self.assertEqual(final["details"]["review"]["confirmed"],1)
                self.assertEqual(final["details"]["review"]["reused"],1)
                self.assertFalse(final["details"]["warning"])
                hit = check_saved(common+'--max-calls 0 --output reviewed.jsonl '+jobs,0,[0,1])
                self.assertEqual(hit["details"]["review"]["reused"],2)
                self.assertEqual([r["data"]["score"] for r in json.loads(hit["content"])],[6,7])
                advisory = check_saved(common.replace("--accept-corrections","")+'--max-calls 0 '+jobs,0,[0,1])
                first = json.loads(advisory["content"])[0]
                self.assertEqual(first["data"],{"score":7})
                self.assertEqual(first["review"]["status"],"suggested")
                self.assertEqual(first["review"]["suggested"],{"score":6})
                self.assertEqual(advisory["details"]["conflicts"],2)
                self.assertEqual(advisory["details"]["review"]["suggested"],1)
                self.assertTrue(advisory["details"]["warning"])
                # A refresh removes that task's old review even if the proposal is identical.
                again = check_saved(common+'--refresh 1 '+jobs,2,[1])
                self.assertEqual(again["details"]["review"]["reused"],1)
                raw = check_saved(prefix+'--verify cross.json --resume cross --task Fix value\n\nGood output --task Check value\n\nGood output',0,[0,1])
                self.assertEqual(raw["details"]["conflicts"],2)
                self.assertTrue(raw["details"]["warning"])
                self.assertEqual(json.loads(raw["content"])[0]["conflicts"][0]["tasks"],[1,2])
                no_spare = check_saved(common+'--max-calls 2 '+'--task First fresh --task Second fresh',2,[])
                self.assertEqual(no_spare["details"]["review"]["skipped"],2)
                other = prefix+'--review all --review-model fixture/writer --verify limits.json '
                invalid = check_saved(other+'--task Good output invalid change --task Good output flag value',4,[])
                self.assertEqual(invalid["details"]["review"]["failed"],1)
                self.assertEqual(invalid["details"]["review"]["flagged"],1)
                self.assertEqual([r["data"] for r in json.loads(invalid["content"])],[{"score":7},{"score":7}])
                sampled = check_saved(prefix+'--review sample:25 --task Good output --task Good output',3,[])
                self.assertEqual(sampled["details"]["review"]["calls"],1)
                (work/"unsafe-profile.json").write_text('{"overwrite":true}')
                dataset = work/"rows.csv"
                dataset.write_text('code,amount,note\n0001,1,"hello, world"\n0002,2,"line\nbreak"\n0003,3,other\n0004,4,more\n0005,5,end\n')
                base = '/fan --batch --input rows.csv --key code --schema "score schema.json" --resume rows --retry-model fixture/writer '
                instr = 'Extract scores'
                cold = preview(base+'--chunk-size 2 --dry-run '+instr,["run"]*5)
                self.assertEqual(cold["initialCalls"],3)
                self.assertEqual([r["chunk"] for r in cold["rows"]],[1,1,2,2,3])
                self.assertNotIn("hello",str(cold))
                preview(base+'--chunk-size 2 --max-calls 2 '+instr,["run"]*5,True)
                result = check_saved(base+'--chunk-size 2 --max-calls 4 --output old.jsonl '+instr,4,[])
                rows = json.loads(result["content"])
                self.assertEqual([r["key"] for r in rows],["0001","0002","0003","0004","0005"])
                self.assertEqual([r["data"]["score"] for r in rows],[1,2,3,4,5])
                self.assertEqual([w.get("model") for w in result["details"]["workers"]].count("fixture/writer"),1)
                self.assertEqual(result["details"]["budget"]["used"],4)
                cached = check_saved(base+'--chunk-size auto --max-calls 0 '+instr,0,list(range(5)))
                self.assertEqual(cached["content"],result["content"])
                dataset.write_text('code,amount,note\n0005,5,end\n0003,8,other\n0004,4,more\n0001,1,"hello, world"\n0006,6,new\n')
                diff = base+'--compare old.jsonl --chunk-size 10 '
                plan = preview(diff+'--dry-run '+instr,["reuse","run","reuse","reuse","run"])
                self.assertEqual(plan["initialCalls"],1)
                changes = check_saved(diff+'--max-calls 1 --changes-only --output delta.csv '+instr,1,[0,2,3])
                self.assertEqual(changes["details"]["comparison"],dict(added=1,changed=1,removed=1,unchanged=3,failed=0))
                rows = json.loads(changes["content"])
                self.assertEqual([(r["key"],r["change"]) for r in rows],[("0003","changed"),("0006","added"),("0002","removed")])
                with (work/"delta.csv").open(newline="") as f:
                    self.assertEqual([r["key"] for r in csv_module.DictReader(f)],["0003","0006","0002"])
                cached_rows = list(range(5))
                check_saved(diff+'--output full.jsonl '+instr,0,cached_rows)
                check_saved(diff+'--output delta.jsonl --changes-only '+instr,0,cached_rows)
                quiet = base+'--compare full.jsonl --changes-only --max-calls 0 '
                empty = check_saved(quiet+'--output empty.csv '+instr,0,cached_rows)
                self.assertEqual(json.loads(empty["content"]),[])
                self.assertEqual(empty["details"]["comparison"]["unchanged"],5)
                self.assertIn('"key","change"',(work/"empty.csv").read_text())
                check_saved(base+'--refresh 0005 --max-calls 1 '+instr,1,[1,2,3,4])
                (work/"dup.csv").write_text("code,amount\n1,2\n1,3\n")
                (work/"rows.jsonl").write_text('{"code":"a","amount":7}\n{"code":"b","amount":7}\n')
                (work/"dataset-job.json").write_text(json.dumps({"instructions":instr,"schema":"score schema.json","verify":"cross.json","chunkSize":2}))
                json_job = '/fan --batch --input rows.jsonl --profile dataset-job.json --key code --review all --review-limit 1 --max-calls 2 '
                reviewed = check_saved(json_job,2,[])
                self.assertEqual(reviewed["details"]["review"]["confirmed"],1)
                self.assertEqual(reviewed["details"]["conflicts"],2)
                self.assertEqual(reviewed["details"]["review"]["skipped"],1)
                (work/"rows.jsonl").write_text('{"code":"a","amount":7,"name":"Ada","old":"discarded"}\n')
                projected = ('/fan --batch --input rows.jsonl --key code --column amount --column name '
                             '--resume projected --review all ')
                extract = "Extract scores from selected columns"
                info = preview(projected+"--dry-run "+extract,["run"])
                self.assertEqual(info["dataset"]["columns"],["amount","name"])
                result = check_saved(projected+extract,2,[])
                self.assertEqual(result["details"]["review"]["confirmed"],1)
                (work/"rows.jsonl").write_text('{"code":"a","amount":7,"name":"Ada","old":"discarded again"}\n')
                check_saved(projected+"--max-calls 0 "+extract,0,[0])
                long_task = "Long " + "x"*100
                rpc("prompt", message=f"/fan --batch --task {long_task} --task Gamma")
                response = rpc("get_messages")["messages"][-1]
                self.assertNotIn("\x1b", response["content"])
                self.assertIn("Returned " + long_task, response["content"])
                self.assertIn("…", response["details"]["workers"][0]["label"])
                rpc("prompt", message="/fan-parallel 1")
                rpc("prompt", message="/fan --share board fixture")
                self.assertIn("Coordination verified.", rpc("get_messages")["messages"][-1]["content"])
                rpc("prompt", message="/fan-parallel 2")
                rpc("prompt", message="/fan --share live board fixture")
                self.assertIn("Coordination verified.", rpc("get_messages")["messages"][-1]["content"])
                rpc("prompt", message="/fan-workers 3")
                rpc("prompt", message="/fan-parallel 2")
                rpc("prompt", message="/fan-models", selections=["docs · Worker default", "fixture/writer", "Done"])
                for invalid in ("--batch --resume job --each *.txt Read",
                                '--batch --dry-run --task A --task B',
                                '--batch --max-calls 0 --task A --task B',
                                '--batch --files-only --each *.txt --max-calls=0 Read',
                                '--batch --files-only --each *.txt --dry-run=true Read',
                                '--batch --files-only --dry-run --dry-run --each *.txt Read',
                                '--batch --files-only --max-calls -1 --each *.txt Read',
                                '--batch --files-only --max-calls 1.2 --each *.txt Read',
                                '--batch --files-only --max-calls 0 --max-calls 1 --each *.txt Read',
                                '--batch --files-only --each *.txt Read --dry-run',
                                '--batch --files-only --each *.txt Read --max-calls 0',
                                '--batch --files-only --review invalid --file private.txt --task A --task B',
                                '--batch --review all --task A --task B',
                                '--batch --files-only --accept-corrections --file private.txt --task A --task B',
                                '--batch --files-only --review-limit 1 --file private.txt --task A --task B',
                                '--batch --files-only --review sample:0 --file private.txt --task A --task B',
                                '--batch --files-only --review all --review-limit -1 --file private.txt --task A --task B',
                                '--batch --files-only --profile unsafe-profile.json --file private.txt --task A --task B',
                                '--batch --files-only --profile job.json --file job.json --task A --task B',
                                '--batch --input dup.csv --key code Read',
                                '--batch --input rows.csv --chunk-size 26 Read',
                                '--batch --input rows.csv --chunk-size -1 Read',
                                '--batch --input rows.csv --compare old.jsonl Read',
                                '--batch --input rows.csv --changes-only Read',
                                '--batch --input rows.csv --each *.txt Read',
                                '--batch --input rows.csv --file rows.csv Read',
                                '--batch --input rows.csv --task Read --task Read',
                                '--batch --input rows.csv --overwrite --output rows.csv Read',
                                '--batch --input rows.csv --key code --compare old.jsonl --overwrite --output old.jsonl Read',
                                '--batch --input rows.csv --key missing Read',
                                '--batch --input rows.csv --column missing Read',
                                '--batch --input rows.csv --column code --column code Read',
                                '--batch --column code --each *.txt Read',
                                '--batch --input rows.csv --key amount --compare old.jsonl Read',
                                '--batch --input rows.csv --key code --compare delta.jsonl Read',
                                '--batch --input ../rows.csv Read',
                                '--batch --input rows.csv --input rows.csv Read',
                                '--batch --output scores.csv --task A --task B',
                                '--batch --output ../out.csv --task A --task B',
                                '--batch --overwrite --task A --task B',
                                '--batch --verify limits.json --task --file limits.json A --task B',
                                '--batch --verify limits.json --file limits.json --task A --task B',
                                '--batch --verify absent.json --task A --task B',
                                '--batch --verify private.txt --task A --task B',
                                '--batch --output a.csv --output b.csv --task A --task B',
                                '--batch --output a.md --task A --task B',
                                '--batch --overwrite --output scores.csv --file scores.csv --task A --task B',
                                '--batch --output "new files/out.csv" --each "new files/*.csv" Read',
                                '--batch --files-only --refresh 1 --each "new files/*.csv" Read',
                                '--batch --files-only --resume x --refresh absent --each "new files/*.csv" Read',
                                '--batch --files-only --resume x --refresh 3 --file private.txt --task A --task B',
                                "--batch --files-only --resume ../bad --each *.txt Read",
                                "--batch --files-only --resume a --resume b --each *.txt Read",
                                "--batch --files-only --each *.txt Read --resume late",
                                "--batch --task --resume job A --task B",
                                "--resume job",
                                "--batch --schema missing.json --task A --task B",
                                "--batch --schema private.txt --task A --task B",
                                '--batch --schema "score schema.json" --each *.json Read',
                                "--batch --retry-model same --task A --task B",
                                "--batch --format json --retry-model absent/model --task A --task B",
                                "--batch --task --schema bad A --task B",
                                "--files-only Read", "--batch --files-only --task A --task B",
                                "--batch --files-only --task --file private.txt A --task B",
                                "--batch --share --files-only --each *.txt Read",
                                "--batch --files-only --each *.txt --share Read",
                                "--batch --files-only --files-only --each *.txt Read",
                                "--batch --each *.txt Read --files-only",
                                "--batch --each *.txt", "--batch --each *.txt Read --task A --task B",
                                "--batch --format yaml --task A --task B", "--batch --each *.none Read",
                                "--batch --each *.txt --file private.txt Read", "--batch --task One", "--batch --task --file --task Two",
                                '--batch --task --file "bad path --task Two', "--batch --file --task A --task B",
                                "--batch --task --task Two", "--batch --task One --task",
                                "--batch --review-source --task One --task Two", "--batch --batch --task A --task B"):
                    before = rpc("get_messages")["messages"]
                    rpc("prompt", message="/fan " + invalid)
                    self.assertEqual(before, rpc("get_messages")["messages"])

                rpc("prompt", message="/fan-sharing auto")
                for flags, shared, sharing in [("--batch", "Shared brief", False), ("--share --batch", "board enabled", True)]:
                    rpc("prompt", message=f"/fan {flags} {shared} --task Alpha --task Beta")
                    response = rpc("get_messages")["messages"][-1]
                    details = response["details"]
                    self.assertTrue(details["batch"])
                    self.assertNotIn("orchestrator", details)
                    self.assertEqual(len(details["workers"]), 2)
                    self.assertEqual(details["sharing"]["enabled"], sharing)
                    self.assertLess(response["content"].index("Returned Alpha"), response["content"].index("Returned Beta"))
                    usage = details["metrics"]["models"][0]
                    self.assertEqual(usage["calls"], 2)
                    self.assertEqual(set(usage["purposes"]), {"worker"})

                rpc("prompt", message="/fan-sharing never")
                rpc("prompt", message="/fan-parallel 1")
                rpc("prompt", message="/fan --batch --share board enabled --task Send --task Receive")
                response = rpc("get_messages")["messages"][-1]
                self.assertIn("Returned Receive", response["content"])
                self.assertFalse(response["details"]["warning"])
                rpc("prompt", message="/fan-parallel 2")
                rpc("prompt", message="/fan --batch --task Retry once --task Gamma")
                response = rpc("get_messages")["messages"][-1]
                self.assertIn("Returned Retry once", response["content"])
                self.assertIn("Returned Gamma", response["content"])
                self.assertTrue(response["details"]["workers"][0]["retry"]["succeeded"])
                self.assertFalse(response["details"]["warning"])
                self.assertEqual(response["details"]["metrics"]["models"][0]["purposes"]["retry"]["calls"], 1)
                rpc("prompt", message="/fan --batch --task Fail --task Fail")
                failed = rpc("get_messages")["messages"][-1]
                self.assertTrue(failed["details"]["warning"])
                self.assertEqual([w["status"] for w in failed["details"]["workers"]], ["Failed", "Failed"])
                self.assertIn("Task 2", failed["content"])
                rpc("prompt", message="/fan --batch --task Fail --task Gamma")
                response = rpc("get_messages")["messages"][-1]
                self.assertIn("Returned Gamma", response["content"])
                self.assertIn("Failed", response["content"])
                self.assertTrue(response["details"]["warning"])
                self.assertEqual(response["details"]["metrics"]["models"][0]["calls"], 2)
                rpc("prompt", message="/fan inspect this project")
                result = rpc("get_messages")["messages"][-1]
                self.assertEqual(result["customType"], "fan-answer")
                self.assertIn("Combined all three reports.", result["content"])
                metrics = result["details"]["metrics"]
                models = {row["model"]: row for row in metrics["models"]}
                local = models["fixture/worker"]
                self.assertTrue(local["local"])
                self.assertEqual(local["calls"], 4)
                self.assertEqual(local["tokens"], 48)
                self.assertEqual(set(local["purposes"]), {"planning", "worker", "synthesis"})
                self.assertAlmostEqual(models["fixture/writer"]["cost"], 0.00004)
                self.assertEqual(metrics["timings"][0]["waited"], ["Docs"])
                self.assertEqual(metrics["timings"][0]["last"], "Docs")
                self.assertGreater(metrics["timings"][0]["elapsedMs"], 0)
                self.assertEqual([w["model"] for w in result["details"]["workers"]],
                                 ["fixture/worker", "fixture/worker", "fixture/writer"])
                self.assertEqual(result["details"]["workers"][-1]["category"], "docs")
                rpc("prompt", message="/fan-models", selections=["docs · fixture/writer", "Use worker default", "Done"])
                rpc("prompt", message="/fan inspect this project")
                reset = rpc("get_messages")["messages"][-1]
                self.assertEqual(reset["details"]["workers"][-1]["model"], "fixture/worker")
                self.assertEqual([w["status"] for w in result["details"]["workers"]], ["Done"] * 3)
                rpc("prompt", message="/fan-models", selections=[
                    "Worker escalation · Off", "fixture/writer", "Escalate on · Retry only",
                    "Complex assignments and retries", "docs · Worker default", "fixture/worker", "Done"])
                rpc("prompt", message="/fan inspect this project")
                routed = rpc("get_messages")["messages"][-1]["details"]["workers"]
                self.assertEqual([w["model"] for w in routed], ["fixture/writer", "fixture/worker", "fixture/worker"])
                self.assertEqual([w["routeReason"] for w in routed],
                                 ["Resolve conflicting interfaces", "Worker default", "Pinned docs model"])
                rpc("prompt", message="/fan-models", selections=[
                    "Escalate on · Complex assignments and retries", "Retry only",
                    "Final patch reviewer · Orchestrator", "fixture/writer", "Done"])
                self.assertTrue({"fan-apply"} <= commands)
                (work / "docs").mkdir()
                (work / "docs/settings.md").write_text("Expected value: two")
                source = work / "example.txt"
                source.write_text("one\nother\n")
                rpc("prompt", message="/fan-workers 4")
                rpc("prompt", message="/fan --review-source --no-share update the example value")
                preview = rpc("get_messages")["messages"][-1]
                self.assertEqual(preview["details"]["patchReviewer"], "fixture/writer")
                self.assertEqual(preview["details"]["reviewSourceCount"], 1)
                self.assertEqual(preview["details"]["question"], "update the example value")
                by_model = {m["model"]: m for m in preview["details"]["metrics"]["models"]}
                self.assertEqual(by_model["fixture/worker"]["purposes"]["handoff"]["calls"], 1)
                self.assertGreater(by_model["fixture/writer"]["purposes"]["patch review"]["cost"], 0)
                self.assertGreater(by_model["fixture/writer"]["purposes"]["retry"]["calls"], 0)
                self.assertEqual([t["label"] for t in preview["details"]["metrics"]["timings"]], ["Propose", "Inspect"])
                self.assertEqual([(s["name"], s["status"]) for s in preview["details"]["stages"]],
                                 [("Propose", "Done"), ("Inspect", "Done")])
                self.assertIn("2/2 stages complete", preview["details"]["summary"])
                self.assertEqual([w["stage"] for w in preview["details"]["workers"]], [1, 1, 2, 2])
                explorer = preview["details"]["workers"][2]
                self.assertEqual(explorer["status"], "Done")
                self.assertNotIn("retry", explorer)
                stalled = preview["details"]["workers"][3]
                self.assertEqual(stalled["status"], "Failed")
                self.assertEqual(stalled["retry"]["fromModel"], "fixture/worker")
                self.assertEqual(stalled["model"], "fixture/writer")
                self.assertIn("file tools disabled", stalled["retry"]["guidance"])
                self.assertIn("3 follow-ups", preview["details"]["summary"])
                self.assertIn("1 failed", preview["details"]["summary"])
                self.assertIn("Repeated identical tool call and result across three turns: Reading docs/settings.md", preview["content"])
                self.assertIn("retry succeeded", preview["content"])
                self.assertIn("return only your assigned patch proposal", preview["content"])
                self.assertEqual(preview["details"]["workers"][0]["retry"]["repeatedCall"]["excerpt"], "Expected value: two")
                self.assertIn("+two", preview["content"])
                self.assertIn("/fan-apply", preview["content"])
                self.assertEqual(source.read_text(), "one\nother\n")
                rpc("prompt", message="/fan-apply")
                self.assertEqual(source.read_text(), "two\nfour\n")
                rpc("prompt", message="/fan-workers 2")
                rpc("prompt", message="/fan blocked stage fixture")
                blocked = rpc("get_messages")["messages"][-1]["details"]
                self.assertEqual([w["status"] for w in blocked["workers"]], ["Failed", "Skipped"])
                self.assertEqual([stage["status"] for stage in blocked["stages"]], ["Failed", "Skipped"])
                self.assertNotIn("duration", blocked["workers"][1])
                rpc("prompt", message="/fan-workers 1")
                source.write_text("one\nother\n")
                rpc("prompt", message="/fan-models", selections=["Final patch reviewer · fixture/writer", "Use orchestrator", "Done"])
                rpc("prompt", message="/fan update marker with unformatted verdict")
                rejected = rpc("get_messages")["messages"][-1]["content"]
                self.assertIn("Unreviewed patch", rejected)
                self.assertIn("+three", rejected)
                self.assertNotIn("Use /fan-apply", rejected)
                rpc("prompt", message="/fan-apply")
                self.assertEqual(source.read_text(), "one\nother\n")
                rpc("prompt", message="/fan update the marker with exhausted review")
                exhausted = rpc("get_messages")["messages"][-1]
                self.assertEqual(exhausted["details"]["workers"][0]["routeReason"], "Invalid proposal after format repair")
                self.assertIn("Keep your original assignment", exhausted["details"]["workers"][0]["retry"]["guidance"])
                self.assertEqual(exhausted["details"]["workers"][0]["status"], "Failed")
                self.assertIn("2 follow-ups", exhausted["details"]["summary"])
                self.assertIn("Unapproved patch", exhausted["content"])
                self.assertIn("+three", exhausted["content"])
                self.assertIn("Fix the remaining marker mismatch", exhausted["content"])
                rpc("prompt", message="/fan-apply")
                self.assertEqual(source.read_text(), "one\nother\n")
                rpc("prompt", message="/fan anchor fixture")
                repaired = rpc("get_messages")["messages"][-1]
                self.assertNotIn("reviewSourceCount", repaired["details"])
                author = repaired["details"]["workers"][0]
                self.assertEqual((author["status"], author["fromModel"], author["model"], author["correctionCount"]),
                                 ("Done", "fixture/worker", "fixture/writer", 2))
                self.assertIn("/fan-apply", repaired["content"])
                for scenario in ["empty length fixture", "partial length fixture"]:
                    rpc("prompt", message="/fan " + scenario)
                    reviewed = rpc("get_messages")["messages"][-1]
                    self.assertIn("/fan-apply", reviewed["content"])
                    worker = reviewed["details"]["workers"][0]
                    self.assertTrue(worker["retry"]["succeeded"])
                    self.assertEqual((worker["fromModel"], worker["model"], worker["routeReason"]),
                                     ("fixture/worker", "fixture/writer", "Model output limit"))
                rpc("prompt", message="/fan investigate two distinct loops")
                partial = rpc("get_messages")["messages"][-1]
                self.assertIn("Partial file evidence retained.", partial["content"])
                self.assertIn("retry stopped", partial["content"])
                self.assertIn("Final error:", partial["content"])
                self.assertIn("1 partial", partial["details"]["summary"])
                self.assertEqual(partial["details"]["workers"][0]["status"], "Partial")
                rpc("prompt", message="/fan respond to read reminder")
                nudged = rpc("get_messages")["messages"][-1]["details"]
                self.assertEqual(nudged["metrics"]["reminders"], 1)
                self.assertEqual(nudged["workers"][0]["status"], "Done")
                self.assertNotIn("retry", nudged["workers"][0])
                for i in range(3):
                    (work / f"docs/same{i}.md").write_text("Identical text")
                rpc("prompt", message="/fan inspect files with equal contents")
                different = rpc("get_messages")["messages"][-1]["details"]["workers"][0]
                self.assertEqual(different["status"], "Done")
                self.assertNotIn("retry", different)
                if os.environ.get("PI_FAN_STRESS"):
                    values = list(range(5000))
                    (work/"stress.csv").write_text("code,amount\n"+"".join(f"s{i},{i}\n" for i in values))
                    cmd = "/fan --batch --input stress.csv --key code --chunk-size 25 --max-calls 200 Extract scores"
                    large = check_saved(cmd,200,[])
                    self.assertEqual(large["details"]["dataset"]["chunks"],200)
                    self.assertEqual([r["data"]["score"] for r in json.loads(large["content"])],values)
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
