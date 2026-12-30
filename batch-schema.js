// Deliberately small JSON Schema subset. Reject unknown keywords at load time.
const object = value => value !== null && typeof value === "object" && !Array.isArray(value);
const supported = {
  string: value => typeof value === "string",
  boolean: value => typeof value === "boolean",
  number: Number.isFinite,
  integer: Number.isInteger,
  null: value => value === null,
  array: Array.isArray,
  object
};

function fail(message) {
  throw new Error("Invalid batch schema: " + message);
}

function compile(rule, depth) {
  if (!object(rule) || depth > 8) fail("expected a rule object at depth 8 or less.");
  const types = Array.isArray(rule.type) ? rule.type : [rule.type];
  if (!types.length || new Set(types).size !== types.length ||
      !types.every(t => typeof t === "string" && Object.hasOwn(supported, t))) {
    fail("each rule needs a supported type or list of distinct types.");
  }
  const allowed = new Set(["type", "enum"]);
  if (types.some(t => t === "number" || t === "integer")) {
    for (const key of ["minimum", "maximum"]) {
      allowed.add(key);
      if (key in rule && !Number.isFinite(rule[key])) fail(key + " must be a finite number.");
    }
    if (rule.minimum > rule.maximum) fail("minimum exceeds maximum.");
  }
  for (const [type, key] of [["string", "minLength"], ["string", "maxLength"], ["array", "minItems"], ["array", "maxItems"]]) {
    if (!types.includes(type)) continue;
    allowed.add(key);
    if (key in rule && (!Number.isSafeInteger(rule[key]) || rule[key] < 0))
      fail(key + " must be a nonnegative integer.");
  }
  if (rule.minLength > rule.maxLength || rule.minItems > rule.maxItems) fail("minimum size exceeds maximum.");
  const props = new Map();
  let item;
  if (types.includes("object")) {
    for (const key of ["required", "properties", "additionalProperties"]) allowed.add(key);
    if (!object(rule.properties)) fail("object rules require properties.");
    for (const [name, child] of Object.entries(rule.properties)) props.set(name, compile(child, depth + 1));
    if (rule.required !== undefined && (!Array.isArray(rule.required) ||
        new Set(rule.required).size !== rule.required.length || !rule.required.every(k => props.has(k)))) {
      fail("required must list distinct declared fields.");
    }
    if (rule.additionalProperties !== undefined && typeof rule.additionalProperties !== "boolean")
      fail("additionalProperties must be boolean.");
  }
  if (types.includes("array")) {
    allowed.add("items");
    item = compile(rule.items, depth + 1);
  }
  for (const key of Object.keys(rule)) {
    if (!allowed.has(key)) fail("unsupported keyword " + JSON.stringify(key));
  }
  if (rule.enum !== undefined && (!Array.isArray(rule.enum) || !rule.enum.length ||
      new Set(rule.enum).size !== rule.enum.length ||
      rule.enum.some(v => (typeof v === "object" && v !== null) || !types.some(t => supported[t](v))))) {
    fail("enum must list distinct scalar values of the declared types.");
  }

  // Return the first error without embedding arbitrary worker output in a retry.
  return (value, path) => {
    if (!types.some(t => supported[t](value))) return path + " must be " + types.join(" or ");
    if (rule.enum && !rule.enum.includes(value)) return path + " must match its enum";
    if (typeof value === "number") {
      if (value < rule.minimum) return path + " must be at least " + rule.minimum;
      if (value > rule.maximum) return path + " must be at most " + rule.maximum;
    }
    if (typeof value === "string" && (rule.minLength !== undefined || rule.maxLength !== undefined)) {
      const length = Array.from(value).length;
      if (length < rule.minLength) return path + " needs at least " + rule.minLength + " characters";
      if (length > rule.maxLength) return path + " allows at most " + rule.maxLength + " characters";
    }
    if (Array.isArray(value)) {
      if (value.length < rule.minItems) return path + " needs at least " + rule.minItems + " items";
      if (value.length > rule.maxItems) return path + " allows at most " + rule.maxItems + " items";
      for (const [i, entry] of value.entries()) {
        const problem = item(entry, path + "[" + i + "]");
        if (problem) return problem;
      }
    } else if (object(value)) {
      for (const k of rule.required ?? []) {
        if (!Object.hasOwn(value, k)) return path + " is missing " + JSON.stringify(k);
      }
      for (const [k, entry] of Object.entries(value)) {
        if (!props.has(k)) {
          if (rule.additionalProperties === false) return path + " has undeclared fields";
          continue;
        }
        const problem = props.get(k)(entry, path + "[" + JSON.stringify(k) + "]");
        if (problem) return problem;
      }
    }
  };
}

export function batchSchema(text) {
  let rule;
  try { rule = JSON.parse(text); } catch { fail("expected valid JSON."); }
  if (rule?.type !== "object") fail("the root must have type object.");
  const check = compile(rule, 0);
  return { required: rule.required ?? [], fields: Object.keys(rule.properties), prompt: JSON.stringify(rule), validate(value) {
    const message = check(value, "$");
    if (message) throw new Error("Batch schema mismatch: " + message);
  } };
}

// Local top-level checks. Only a failed check's description goes into corrective guidance.
export function batchVerification(text, schema) {
  const failRule = message => { throw new Error("Invalid batch verification: " + message); };
  let rules;
  try { rules = JSON.parse(text); } catch { failRule("expected valid JSON."); }
  if (!object(rules) || Object.keys(rules).some(k => !["fields", "compare", "sums", "unique", "consistent"].includes(k)))
    failRule("expected fields, compare, sums, unique or consistent.");
  const { fields = {}, compare = [], sums = [], unique = [], consistent = [] } = rules;
  if (!object(fields) || !Array.isArray(compare) || !Array.isArray(sums) ||
      !Array.isArray(unique) || !Array.isArray(consistent) ||
      (!Object.keys(fields).length && !compare.length && !sums.length && !unique.length && !consistent.length))
    failRule("provide at least one check using the expected object or array format.");
  function checkName(name) {
    if (typeof name !== "string" || !name.trim() || (schema && !schema.fields.includes(name)))
      failRule("expected a nonempty field name declared in the schema.");
  }
  if (new Set(unique).size !== unique.length) failRule("unique needs distinct field names.");
  unique.forEach(checkName);
  const grouped = new Set();
  for (const pair of consistent) {
    if (!object(pair) || Object.keys(pair).length !== 2 || pair.by === pair.field)
      failRule("consistent needs distinct by and field names.");
    checkName(pair.by);
    checkName(pair.field);
    const key = JSON.stringify([pair.by, pair.field]);
    if (grouped.has(key)) failRule("duplicate consistency rule.");
    grouped.add(key);
  }
  const scalars = new Set([...unique, ...consistent.flatMap(({by,field}) => [by,field])]);
  let needsSource = false;
  for (const [name, rule] of Object.entries(fields)) {
    checkName(name);
    if (!object(rule) || !Object.keys(rule).length) failRule("empty field check.");
    if (rule.allowNull && (rule.nonempty || Object.keys(rule).length === 1))
      failRule("allowNull requires a value check and cannot be combined with nonempty.");
    for (const [k,v] of Object.entries(rule)) {
      if (k === "source" || k === "nonempty" || k === "allowNull") {
        if (v !== true) failRule(k + " must be true.");
        if (k === "source") needsSource = true;
      } else if (k === "minimum" || k === "maximum") {
        if (!Number.isFinite(v)) failRule(k + " must be a finite number.");
      } else if (k === "enum") {
        if (!Array.isArray(v) || !v.length || v.some(x => typeof x === "object" || (typeof x === "number" && !Number.isFinite(x))))
          failRule("enum needs non-null scalar choices.");
      } else failRule("unsupported field check " + JSON.stringify(k));
    }
    if (rule.minimum > rule.maximum) failRule("minimum exceeds maximum.");
  }
  const ops = {
    "<": (a,b) => a < b, "<=": (a,b) => a <= b, ">": (a,b) => a > b, ">=": (a,b) => a >= b,
    "==": (a,b) => a === b, "!=": (a,b) => a !== b
  };
  for (const pair of compare) {
    if (!object(pair) || Object.keys(pair).length !== 3 || typeof pair.op !== "string" || !Object.hasOwn(ops, pair.op))
      failRule("each comparison needs left, op and right.");
    checkName(pair.left);
    checkName(pair.right);
  }
  for (const sum of sums) {
    if (!object(sum) || Object.keys(sum).length !== 2 || !Array.isArray(sum.fields) ||
        sum.fields.length < 2 || new Set(sum.fields).size !== sum.fields.length || sum.fields.includes(sum.total))
      failRule("each sum needs distinct fields and a separate total.");
    sum.fields.forEach(checkName);
    checkName(sum.total);
  }
  function mismatch(message) {
    throw new Error("Batch verification failed: " + message);
  }
  return {
    fingerprint: JSON.stringify(rules), needsSource,
    conflicts(rows) {
      const issues = new Map();
      function check(by, field) {
        const groups = new Map();
        for (const row of rows) {
          if (!row.data || row.error) continue;
          const key = row.data[by];
          if (!groups.has(key)) groups.set(key, []);
          groups.get(key).push(row);
        }
        for (const group of groups.values()) {
          if (group.length < 2 || (field && new Set(group.map(r => r.data[field])).size === 1)) continue;
          const tasks = group.map(r => r.task);
          const issue = field ? { type: "inconsistent", by, field, tasks } : { type: "duplicate", field: by, tasks };
          for (const task of tasks) {
            if (!issues.has(task)) issues.set(task, []);
            issues.get(task).push(issue);
          }
        }
      }
      for (const name of unique) check(name);
      for (const { by, field } of consistent) check(by, field);
      return issues;
    },
    validate(data, sources) {
      for (const name of scalars) {
        const value = data[name];
        if (!Object.hasOwn(data, name) || !(Number.isFinite(value) || typeof value === "boolean" ||
            (typeof value === "string" && value.trim())))
          mismatch(JSON.stringify(name) + " needs a nonblank scalar for cross-record checks");
      }
      for (const [key, rule] of Object.entries(fields)) {
        const name = JSON.stringify(key);
        const value = Object.hasOwn(data, key) ? data[key] : undefined;
        if (value === null && rule.allowNull) continue;
        if (value == null || rule.nonempty && (typeof value === "string" && !value.trim() ||
            Array.isArray(value) && !value.length || object(value) && !Object.keys(value).length))
          mismatch(name + " needs a nonempty value");
        if (rule.enum && !rule.enum.includes(value)) {
          const hint = rule.source ? ". Copy only the exact value from the source, excluding surrounding words. Preserve punctuation within the value." : "";
          mismatch(name + " must be an allowed value" + hint);
        }
        if (rule.minimum !== undefined || rule.maximum !== undefined) {
          if (!Number.isFinite(value)) mismatch(name + " must be a number");
          if (value < rule.minimum) mismatch(name + " must be at least " + rule.minimum);
          if (value > rule.maximum) mismatch(name + " must be at most " + rule.maximum);
        }
        if (rule.source && (typeof value !== "string" || !value.trim() || !sources.some(s => s.includes(value))))
          mismatch(name + " must be copied literally from the attached source");
      }
      for (const {fields: terms, total} of sums) {
        if (![total, ...terms].every(k => Object.hasOwn(data,k) && Number.isSafeInteger(data[k])) ||
            terms.reduce((sum,k) => sum + BigInt(data[k]), 0n) !== BigInt(data[total]))
          mismatch("check integer sum " + terms.map(k => JSON.stringify(k)).join(" + ") + " = " + JSON.stringify(total));
      }
      for (const {left, op, right} of compare) {
        const a = data[left], b = data[right];
        const valid = v => Number.isFinite(v) || (["==", "!="].includes(op) && ["string","boolean"].includes(typeof v));
        if (!Object.hasOwn(data,left) || !Object.hasOwn(data,right) || !valid(a) || !valid(b) || !ops[op](a,b))
          mismatch("check " + JSON.stringify(left) + " " + op + " " + JSON.stringify(right));
      }
    }
  };
}

// A profile sets defaults only. Attachments, storage and writes always come from the command.
export function applyBatchProfile(common, text) {
  let profile;
  try { profile = JSON.parse(text); } catch { throw new Error("Invalid profile JSON."); }
  if (!object(profile) || !Object.keys(profile).length) throw new Error("Expected a nonempty profile object.");
  const fields = { schema: "schemaPath", verify: "verifyPath", workerModel: "workerModel",
    retryModel: "retryModel", reviewModel: "reviewModel", review: "review", instructions: "text",
    reviewLimit: "reviewLimit", chunkSize: "chunkSize", maxCalls: "maxCalls" };
  for (const [name, value] of Object.entries(profile)) {
    if (!Object.hasOwn(fields, name)) throw new Error("Unsupported profile option: " + name);
    const key = fields[name];
    if (key === "chunkSize") {
      if (value !== "auto" && (!Number.isInteger(value) || value < 1 || value > 25))
        throw new Error("chunkSize must be 1–25 or auto.");
    } else if (key === "maxCalls" || key === "reviewLimit") {
      if (!Number.isSafeInteger(value) || value < 0) throw new Error(name + " must be a nonnegative integer.");
    } else if (typeof value !== "string" || !value.trim()) throw new Error(name + " must be a nonempty string.");
    if (common[key] === undefined || common[key] === "") common[key] = value;
  }
}
