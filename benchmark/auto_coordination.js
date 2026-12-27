// Two-worker planner experiment. A positive decision still requires a common stage at dispatch.
export const coordinationSchema = {
  type: "object",
  required: ["relationship", "workers", "finding"],
  properties: {
    relationship: { type: "string", enum: ["independent", "handoff", "exchange"] },
    workers: { type: "array", items: { type: "integer", minimum: 1, maximum: 2 } },
    finding: { type: "string" }
  }
};

export function coordinationDecision(coordination) {
  const { relationship, workers, finding } = coordination ?? {};
  if (!Array.isArray(workers) || typeof finding !== "string") return null;
  if (relationship === "independent") return !workers.length && !finding.trim() ? false : null;
  if (workers.length !== 2 || !workers.includes(1) || !workers.includes(2) || !finding.trim()) return null;
  if (relationship === "handoff") return false;
  return relationship === "exchange" ? true : null;
}
