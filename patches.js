import { createHash } from "node:crypto";
import { spawnSync } from "node:child_process";
import { lstatSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, isAbsolute, join, relative, resolve, sep } from "node:path";

export { target as projectPath };

function target(root, name) {
  if (typeof name !== "string" || isAbsolute(name) || /[\\\x00-\x1f\x7f]/.test(name) ||
      name.split("/").some(part => !part || part === "." || part === ".." || part.toLowerCase() === ".git")) {
    throw new Error("Expected a project-relative file path: " + name);
  }
  let path = root;
  for (const part of name.split("/")) {
    path = join(path, part);
    const stat = lstatSync(path, { throwIfNoEntry: false });
    if (stat?.isSymbolicLink()) throw new Error("Symlink in project path: " + name);
  }
  return path;
}

// A single literal directory and a filename suffix keep automatic uploads bounded.
export function batchFiles(cwd, pattern) {
  const slash = pattern.lastIndexOf("/");
  const directory = pattern.slice(0, slash + 1);
  const glob = pattern.slice(slash + 1);
  if (!/^\*\.[a-zA-Z0-9_-]+(?:\.[a-zA-Z0-9_-]+)*$/.test(glob) ||
      /[*?[\]]/.test(directory) || directory.startsWith("/") || directory.includes("//")) {
    throw new Error("Use a single directory and a pattern like reports/*.md.");
  }
  const root = realpathSync(cwd);
  const folder = directory ? target(root, directory.slice(0, -1)) : root;
  const names = [];
  for (const entry of readdirSync(folder, { withFileTypes: true })) {
    if (entry.name.startsWith(".") || !entry.isFile() || !entry.name.endsWith(glob.slice(1))) continue;
    const name = directory + entry.name;
    target(root, name);
    names.push(name);
    if (names.length > 50) throw new Error("More than 50 files matched. Narrow the pattern.");
  }
  if (!names.length) throw new Error("No regular files matched " + pattern);
  return names.sort();
}

export function batchObject(answer) {
  let value;
  const fenced = /^\s*```(?:json)?\s*\n([\s\S]*?)\n\s*```\s*$/i.exec(answer);
  try { value = JSON.parse(fenced ? fenced[1] : answer); } catch {}
  if (!value || typeof value !== "object" || Array.isArray(value))
    throw new Error("Worker did not return a JSON object.");
  return value;
}

const batchLimit = 16 * 1024;
const batchLimitMessage = "Batch files exceed 16 KiB per worker. Supply fewer files or use ordinary reads.";

export function snapshot(root, name, limit = Infinity, message = batchLimitMessage) {
  const file = target(root, name);
  const stat = lstatSync(file, { throwIfNoEntry: false });
  if (!stat) return null;
  if (!stat.isFile()) throw new Error("Expected a regular file: " + name);
  if (stat.size > limit) throw new Error(message);
  const bytes = readFileSync(file);
  if (bytes.length > limit) throw new Error(message);
  const text = bytes.toString("utf8");
  if (text.includes("\0") || !Buffer.from(text).equals(bytes)) throw new Error("Expected UTF-8 text: " + name);
  return { text, executable: Boolean(stat.mode & 0o111), hash: createHash("sha256").update(bytes).digest("hex") };
}

// Keep source snapshots local to a single batch. Never include their contents in task or board metadata.
export function batchSources(cwd, paths, cache) {
  const root = realpathSync(cwd);
  const sources = Object.create(null);
  let remaining = batchLimit;
  for (const name of new Set(paths)) {
    if (!cache.has(name)) {
      const source = snapshot(root, name, remaining);
      if (!source) throw new Error("Batch file not found: " + name);
      cache.set(name, source.text);
    }
    const text = cache.get(name);
    remaining -= Buffer.byteLength(text);
    if (remaining < 0) throw new Error(batchLimitMessage);
    sources[name] = text;
  }
  return JSON.stringify(sources);
}

// Supply Pi's read tool with the exact bytes fingerprinted for this attempt.
export function proposalReads(cwd) {
  const root = realpathSync(cwd);
  const hashes = new Map();
  const operations = {
    access: async file => { target(root, relative(cwd, file).split(sep).join("/")); },
    readFile: async file => {
      const name = relative(cwd, file).split(sep).join("/");
      const source = snapshot(root, name);
      if (!source) throw new Error("File not found: " + name);
      hashes.set(name, source.hash);
      return Buffer.from(source.text);
    }
  };
  return { hashes, operations };
}

// Accept a prose wrapper around one object. Multiple objects, arrays and
// broken JSON must go through format recovery instead of guessing a payload.
export function patchObject(text) {
  const first = text.indexOf("{");
  const last = text.lastIndexOf("}");
  if (first >= 0 && last > first && !/[\[\]]/.test(text.slice(0, first) + text.slice(last + 1))) {
    try { return JSON.parse(text.slice(first, last + 1)); } catch {}
  }
  throw new Error("Expected a single JSON object.");
}

export function parseProposal(text) {
  const proposal = patchObject(text);
  if (typeof proposal?.rationale !== "string" || !proposal.rationale.trim() || !Array.isArray(proposal.edits)) {
    throw new Error("Proposal requires a rationale and an edits array.");
  }
  for (const e of proposal.edits) {
    if (!e || typeof e.path !== "string" || typeof e.newText !== "string" || e.newText.includes("\0") ||
        !(e.op === "create" || (e.op === "replace" && typeof e.oldText === "string" && e.oldText.length))) {
      throw new Error("Invalid edit. Use create or replace with a relative path and exact text.");
    }
  }
  return proposal;
}

function git(args, cwd, input) {
  const env = { ...process.env, LC_ALL: "C" };
  for (const key of Object.keys(env)) if (key.startsWith("GIT_")) delete env[key];
  env.GIT_CONFIG_GLOBAL = process.platform === "win32" ? "NUL" : "/dev/null";
  env.GIT_CONFIG_NOSYSTEM = "1";
  const result = spawnSync("git", args, { cwd, input, env, encoding: "utf8", maxBuffer: 64 * 1024 * 1024 });
  if (result.error) throw result.error;
  const isDiff = args[0] === "diff";
  if (result.status !== 0 && !(isDiff && result.status === 1)) throw new Error(result.stderr.trim() || "Git failed to process the patch.");
  return result.stdout;
}

function scratch(fn) {
  const dir = mkdtempSync(join(tmpdir(), "pi-fan-patch-"));
  try { return fn(dir); } finally { rmSync(dir, { recursive: true, force: true }); }
}

// Workers start from the same checkout. Give overlapping file assignments to
// one author, including tasks linked transitively through multiple files.
export function assignPatchOwners(tasks) {
  const planned = tasks.map(task => ({ ...task, editPaths: task.deliverable === "findings" ? [] :
    [...new Set((task.editPaths ?? []).map(path => path.replace(/^(?:\.\/)+/, "")))] }));
  const groups = [];
  for (const [index, task] of planned.entries()) {
    if (!task.editPaths.length) continue;
    const group = { paths: new Set(task.editPaths), members: [index] };
    for (let i = groups.length - 1; i >= 0; i--) {
      const previous = groups[i];
      if (!task.editPaths.some(path => previous.paths.has(path))) continue;
      for (const path of previous.paths) group.paths.add(path);
      group.members.push(...previous.members);
      groups.splice(i, 1);
    }
    groups.push(group);
  }
  for (const { paths, members } of groups) {
    if (members.length < 2) continue;
    members.sort((a, b) => a - b);
    const owner = planned[members[0]];
    owner.editPaths = [...paths];
    owner.task = "Produce one coordinated proposal covering all of these requirements:\n" +
      members.map(i => "- " + planned[i].task).join("\n");
    for (const index of members.slice(1)) {
      const task = planned[index];
      task.task = "Inspect the current baseline in " + task.editPaths.join(", ") +
        " and report constraints the final reviewer should check for this requirement: " + task.task;
      task.deliverable = "findings";
      task.editPaths = [];
    }
  }
  return planned;
}

export function combineProposals(cwd, proposals, editPaths = [], sourceBudget = 0) {
  const root = realpathSync(cwd);
  const files = new Map();
  const problems = new Map();
  const anchorPaths = new Map();
  for (const [worker, proposal] of proposals.entries()) {
    for (const e of proposal.edits) {
      try {
        const assigned = editPaths[worker] ?? [];
        if (!assigned.includes(e.path)) {
          const owner = editPaths.findIndex(paths => paths.includes(e.path));
          if (owner >= 0) throw new Error(`Omit ${e.path}, assigned to worker ${owner + 1}. Resubmit your assigned edits.`);
          if (assigned.length) throw new Error(`Omit ${e.path}. Your assigned files are ${assigned.join(", ")}. Resubmit your assigned edits.`);
        }
        if (!files.has(e.path)) files.set(e.path, { source: snapshot(root, e.path), ranges: [] });
        const file = files.get(e.path);
        if (e.op === "create") {
          if (file.source || file.created !== undefined) throw new Error("Creation conflicts with an existing file or proposal: " + e.path);
          file.created = e.newText;
          continue;
        }
        if (!file.source || proposal.hashes.get(e.path) !== file.source.hash) {
          throw new Error("Read the current version before proposing changes to " + e.path);
        }
        const text = file.source.text;
        const start = text.indexOf(e.oldText);
        if (start < 0 || text.indexOf(e.oldText, start + 1) !== -1) {
          if (!anchorPaths.has(worker)) anchorPaths.set(worker, new Set());
          anchorPaths.get(worker).add(e.path);
          const offset = start < 0 ? 0 : Math.max(0, start - 160);
          const excerpt = text.slice(offset, offset + 640);
          const issue = start < 0 ? "was not found" : "matches multiple locations";
          throw new Error(`oldText ${issue} in ${e.path}. Re-read that file. Copy a unique verbatim passage, preserving whitespace and Markdown fences, and include it in newText for an insertion. Current file excerpt: ${JSON.stringify(excerpt)}`);
        }
        const end = start + e.oldText.length;
        const overlap = file.ranges.find(r => start < r.end && end > r.start);
        if (overlap) {
          if (start === overlap.start && end === overlap.end && overlap.text === e.newText) continue;
          const line = text.slice(0, Math.max(start, overlap.start)).split("\n").length;
          throw new Error(`Overlapping edits in ${e.path} at line ${line} with worker ${overlap.worker + 1}. Use disjoint exact replacements and retain your other assigned edits.`);
        }
        file.ranges.push({ worker, start, end, text: e.newText });
      } catch (error) {
        if (!problems.has(worker)) problems.set(worker, new Set());
        problems.get(worker).add(error.message);
      }
    }
  }
  if (problems.size) {
    const revisions = new Map(Array.from(problems, ([worker, messages]) => [worker, [...messages].join("\n")]));
    throw Object.assign(new Error([...revisions.values()].join("\n")), { revisions, anchorPaths });
  }
  return scratch(dir => {
    const base = new Map();
    let diff = "";
    let proposedSource;
    // The budget covers the serialized files, including escaped paths and punctuation.
    let remaining = Math.min(4096, sourceBudget) - 2;
    for (const [name, file] of files) {
      const before = file.source?.text;
      let after = file.created ?? before;
      for (const r of file.ranges.sort((a, b) => b.start - a.start)) after = after.slice(0, r.start) + r.text + after.slice(r.end);
      if (after === before) continue;
      // New files already appear in full in the diff.
      if (before !== undefined && remaining > 0 && after.length <= remaining) {
        const size = Buffer.byteLength(JSON.stringify(name)) + 1 + Buffer.byteLength(JSON.stringify(after)) + (proposedSource ? 1 : 0);
        if (size <= remaining) {
          proposedSource ??= Object.create(null);
          proposedSource[name] = after;
          remaining -= size;
        }
      }
      const oldPath = "a/" + name;
      const newPath = "b/" + name;
      for (const [path, contents] of [[oldPath, before], [newPath, after]]) {
        if (contents === undefined) continue;
        mkdirSync(dirname(join(dir, path)), { recursive: true });
        writeFileSync(join(dir, path), contents, { mode: file.source?.executable ? 0o755 : 0o644 });
      }
      diff += git(["diff", "--no-index", "--no-prefix", "--text", "--no-color", "--no-ext-diff", "--no-textconv", "--", before === undefined ? "/dev/null" : oldPath, newPath], dir);
      base.set(name, file.source && { hash: file.source.hash, executable: file.source.executable });
    }
    return { root, base, diff, proposedSource };
  });
}

// A temporary Git directory keeps apply relative to the Pi working directory,
// including when Pi runs in a subdirectory or outside a Git repository.
export function checkPatch(preview, apply = false) {
  scratch(dir => {
    git(["init", "--bare", "--quiet", dir], dir);
    const args = ["--git-dir=" + dir, "--work-tree=" + preview.root, "apply", "--whitespace=nowarn"];
    for (const [name, base] of preview.base) {
      const now = snapshot(preview.root, name);
      if (now?.hash !== base?.hash || now?.executable !== base?.executable) throw new Error("File changed since preview: " + name);
    }
    git([...args, "--check", "-"], preview.root, preview.diff);
    if (apply) git([...args, "-"], preview.root, preview.diff);
  });
}
