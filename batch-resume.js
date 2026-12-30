import { createHash } from "node:crypto";
import { mkdirSync, realpathSync } from "node:fs";
import { join } from "node:path";
import { DatabaseSync } from "node:sqlite";

function digest(parts) {
  return createHash("sha256").update(JSON.stringify(parts)).digest("hex");
}

// Fingerprint the exact request after attachment loading. Never store prompts or model settings.
export function resumeKey(system, input, model, retryModel) {
  return digest([1, system, input, model, retryModel]);
}

export function openResume(agentDir, cwd, name) {
  if (!/^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$/.test(name))
    throw new Error("Use a checkpoint name of 1–64 letters, digits, underscores or hyphens, starting with a letter or digit.");
  const scope = digest([realpathSync(cwd), name]);
  const dir = join(agentDir, "pi-fan", "checkpoints");
  mkdirSync(dir, { recursive: true, mode: 0o700 });
  const db = new DatabaseSync(join(dir, "batches.sqlite"));
  try {
    db.exec(`PRAGMA busy_timeout = 3000;
      CREATE TABLE IF NOT EXISTS results (
        scope TEXT, request TEXT, payload TEXT NOT NULL, checksum TEXT NOT NULL,
        PRIMARY KEY (scope, request)
      ) WITHOUT ROWID`);
    const get = db.prepare("SELECT payload, checksum FROM results WHERE scope = ? AND request = ?");
    const put = db.prepare("INSERT OR REPLACE INTO results VALUES (?, ?, ?, ?)");
    return {
      load(key) {
        const entry = get.get(scope, key);
        if (!entry || digest([scope, key, entry.payload]) !== entry.checksum) return;
        const saved = JSON.parse(entry.payload);
        if (typeof saved.answer === "string" && saved.answer.trim()) return saved;
      },
      save(key, answer, fallback) {
        const payload = JSON.stringify({ answer, fallback });
        put.run(scope, key, payload, digest([scope, key, payload]));
      },
      forget(key) {
        db.prepare("DELETE FROM results WHERE scope = ? AND request = ?").run(scope, key);
      },
      clear() {
        return db.prepare("DELETE FROM results WHERE scope = ?").run(scope).changes;
      },
      close() { db.close(); }
    };
  } catch (error) {
    db.close();
    throw error;
  }
}
