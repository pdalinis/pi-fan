// Lightweight lexical selector for JS functions and node:test blocks in this fixture.
const ignoredTerms = new Set("research how what which does when before about from other file line references locate identify deliver numbered answer corresponding check test tests patches function and the for that this".split(" "));

function terms(text) {
  return new Set((text.toLowerCase().match(/[a-z][a-z0-9_]{2,}/g) ?? [])
    .filter(word => !ignoredTerms.has(word)).map(word => word.replace(/s$/, "")));
}

export function selectEvidence(task, text, budget, path) {
  const files = task.match(/[\w./-]+\.js\b/g);
  if (files && !files.includes(path)) return;
  const query = terms(task);
  const lines = text.split("\n");
  const boundaries = [0];
  for (let i = 1; i < lines.length; i++) {
    if (/^(?:export )?(?:async )?function |^test\(/.test(lines[i])) boundaries.push(i);
  }
  boundaries.push(lines.length);
  let best;
  const cap = Math.min(2400, budget);
  const score = value => [...terms(value)].filter(word => query.has(word)).length;
  for (let b = 0; b < boundaries.length - 1; b++) {
    const first = boundaries[b], end = boundaries[b + 1];
    const heading = lines[first].match(/^.*?function (\w+)\(/)?.[1] ?? (lines[first].startsWith("test(") ? lines[first] : "");
    const bonus = score(heading) * 4;
    for (let start = first; start < end; start++) {
      let stop = start, length = 0;
      while (stop < end && length + lines[stop].length <= cap) length += lines[stop++].length + 1;
      if (stop === start) continue;
      const excerpt = lines.slice(start, stop).join("\n");
      const rank = bonus + score(excerpt);
      if (rank >= 2 && (!best || rank > best.rank)) best = {rank, start, text: excerpt};
      if (stop === end) break;
    }
  }
  return best;
}
