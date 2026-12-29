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
    if (Array.isArray(value)) {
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
  return { prompt: JSON.stringify(rule), validate(value) {
    const message = check(value, "$");
    if (message) throw new Error("Batch schema mismatch: " + message);
  } };
}
