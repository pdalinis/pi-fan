import { randomUUID } from "node:crypto";
import { accessSync, closeSync, constants, openSync, linkSync, lstatSync, realpathSync, renameSync, unlinkSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { projectPath } from "./patches.js";

function csvCell(value) {
  let text = typeof value === "object" && value !== null ? JSON.stringify(value) : String(value ?? "");
  // Prefix formula-like strings even inside quotes. Preserve genuine numeric negatives.
  if (typeof value === "string" && /^(?:[\t\r\n]|\s*[=+@\-＝＋＠－])/.test(text)) text = "'" + text;
  return '"' + text.replaceAll('"', '""') + '"';
}

export function exportText(rows, csv, fields = [], delta = false) {
  if (!csv) return rows.length ? rows.map(row => JSON.stringify(row)).join("\n") + "\n" : "";
  const keys = new Set(fields);
  for (const row of rows) for (const key of Object.keys(row.data ?? {})) keys.add(key);
  const columns = [...keys];
  const line = cells => cells.map(csvCell).join(",") + "\r\n";
  const extra = ["key", "change", "review", "conflicts"].filter(name => (delta && ["key", "change"].includes(name)) || rows.some(row => row[name] !== undefined));
  let result = line(["task", "file", "inputs", "error", ...extra, ...columns.map(k => "data." + k)]);
  for (const row of rows) {
    const data = row.data ?? {};
    result += line([row.task, row.file, row.inputs, row.error, ...extra.map(name => row[name]),
      ...columns.map(k => Object.hasOwn(data, k) ? data[k] : null)]);
  }
  return result;
}

export function batchOutput(cwd, name, overwrite, inputs, each) {
  if (!/\.(csv|jsonl)$/i.test(name)) throw new Error("--output needs a .csv or .jsonl file.");
  const root = realpathSync(cwd);
  const path = projectPath(root, name);
  const dir = dirname(path);
  if (each) {
    const [prefix, suffix] = each.split("*");
    if (name.startsWith(prefix) && !name.slice(prefix.length).includes("/") && name.endsWith(suffix))
      throw new Error("Keep --output outside the --each pattern.");
  }
  function check() {
    projectPath(root, name);
    const dest = lstatSync(path, { throwIfNoEntry: false });
    if (dest && !dest.isFile()) throw new Error("Expected a regular output file.");
    if (dest && !overwrite) throw new Error("Output already exists. Choose another name or add --overwrite.");
    for (const input of inputs) {
      if (input === name) throw new Error("Output cannot replace a batch input.");
      if (dest) {
        const file = lstatSync(projectPath(root, input), { throwIfNoEntry: false });
        if (file && file.ino === dest.ino && file.dev === dest.dev)
          throw new Error("Output cannot replace a batch input.");
      }
    }
    accessSync(dir, constants.W_OK);
    return dest && [dest.dev, dest.ino, dest.size, dest.mtimeMs, dest.ctimeMs].join(":");
  }
  const initial = check();
  return {
    name,
    write(rows, fields, delta) {
      const body = exportText(rows, /\.csv$/i.test(name), fields, delta);
      if (check() !== initial) throw new Error("Output changed while the batch was running.");
      const tmp = join(dir, ".pi-fan-" + randomUUID());
      const fd = openSync(tmp, "wx", 0o600);
      let pending = true;
      try {
        try { writeFileSync(fd, body); } finally { closeSync(fd); }
        if (check() !== initial) throw new Error("Output changed while the batch was running.");
        if (initial) {
          renameSync(tmp, path);
          pending = false;
        } else {
          linkSync(tmp, path);
        }
      } finally {
        if (pending) {
          try { unlinkSync(tmp); } catch (error) { if (error.code !== "ENOENT") throw error; }
        }
      }
    }
  };
}
