import { createHash } from "node:crypto";
import { existsSync, mkdirSync, realpathSync } from "node:fs";
import { join } from "node:path";
import { DatabaseSync } from "node:sqlite";

function digest(parts) {
  return createHash("sha256").update(JSON.stringify(parts)).digest("hex");
}

// Fingerprint the exact request after attachment loading. Never store prompts or model settings.
export function resumeKey(system, input, model, retryModel, verification) {
  const parts = [1, system, input, model, retryModel];
  if (verification) parts.push(verification);
  return digest(parts);
}

export function openResume(agentDir, cwd, name, readOnly = false) {
  if (!/^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$/.test(name))
    throw new Error("Use a checkpoint name of 1–64 letters, digits, underscores or hyphens, starting with a letter or digit.");
  const scope = digest([realpathSync(cwd), name]);
  const dir = join(agentDir, "pi-fan", "checkpoints");
  const path = join(dir, "batches.sqlite");
  if (readOnly && !existsSync(path)) return { load() {}, close() {} };
  if (!readOnly) mkdirSync(dir, { recursive: true, mode: 0o700 });
  const db = new DatabaseSync(path, { readOnly });
  try {
    db.exec("PRAGMA busy_timeout = 3000");
    if (!readOnly) db.exec(`
      CREATE TABLE IF NOT EXISTS results (
        scope TEXT, request TEXT, payload TEXT NOT NULL, checksum TEXT NOT NULL,
        PRIMARY KEY (scope, request)
      ) WITHOUT ROWID`);
    const get = db.prepare("SELECT payload, checksum FROM results WHERE scope = ? AND request = ?");
    const put = !readOnly && db.prepare("INSERT OR REPLACE INTO results VALUES (?, ?, ?, ?)");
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
        const prefix = "review:" + key + "/";
        db.prepare("DELETE FROM results WHERE scope = ? AND (request = ? OR substr(request,1,?) = ?)").run(scope, key, prefix.length, prefix);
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

// Reserve a first request for every uncached assignment before spending any spare calls.
export function callBudget(limit, tasks) {
  const pending = new Set(tasks);
  let remaining = limit;
  if (pending.size > limit) throw new Error("Insufficient call budget.");
  return {
    get used() { return limit - remaining; },
    get spare() { return remaining - pending.size; },
    take(number) {
      if (!pending.delete(number) && remaining <= pending.size)
        throw new Error("Batch --max-calls limit reached.");
      remaining--;
    }
  };
}
