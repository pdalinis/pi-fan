"""Run the bounded live benchmark with Pi's configured LiteLLM Sonnet model."""
import json
import os
from pathlib import Path
import sys

from integrated_patch import bounded
from team_board import trial
from transfer import SETS

MODEL_ID = "claude-sonnet-5"


def setup(model_id=MODEL_ID, provider_name="litellm"):
    profile = Path(os.environ.get("PI_CODING_AGENT_DIR", Path.home() / ".pi/agent"))
    auth = json.loads((profile / "auth.json").read_text())["litellm"]
    models = json.loads((profile / "models-store.json").read_text())["litellm"]["models"]
    item = next(m for m in models if m["id"] == model_id)
    assert item["baseUrl"].rstrip("/") == auth["env"]["LITELLM_BASE_URL"].rstrip("/") + "/v1"
    assert item["api"] == "openai-completions" and auth["type"] == "api_key"
    model = {k: item[k] for k in ("id","name","reasoning","input","cost","compat")}
    model.update(contextWindow=32768, maxTokens=4096)
    provider = dict(api=item["api"], baseUrl=item["baseUrl"], apiKey="$PI_BENCH_AUTH", models=[model])
    return provider_name, model_id, provider, {"PI_BENCH_AUTH":auth["key"]}


if __name__ == "__main__":
    for case in sys.argv[1:] or ["usage", "proposals"]:
        assert case in SETS
        row = trial(case, False, parallel=3, live_review=True, transform=bounded, model_setup=setup)
        row["mode"] = "sonnet"
        d = row["details"]
        assert d["orchestrator"].endswith(MODEL_ID)
        assert all(w["model"] == d["orchestrator"] for w in d["workers"])
        print(case, row["seconds"], d["summary"], flush=True)
        if d["warning"] or not d["workers"]:
            print(row["answer"].removeprefix(d["question"])[:260], file=sys.stderr)
            raise SystemExit(1)
        Path(f"benchmark/live_{case}_sonnet.jsonl").write_text(json.dumps(row) + "\n")
