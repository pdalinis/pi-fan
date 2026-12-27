// Benchmark-only parser for this synthetic fixture's single routing record.
export function registryLead(path, text) {
  if (path !== "registry.txt" && path !== "./registry.txt") return null;
  const match = /^([a-z]+) -> (rules\/r[0-9]+\.json)$/.exec(text.trim());
  return match ? { alias: match[1], path: match[2] } : null;
}

export function leadBoard(peers, self, entries) {
  const delivered = new Set();
  return {
    publish(path, text) {
      const lead = registryLead(path, text);
      if (lead && !entries.has(self)) entries.set(self, lead);
    },
    updates() {
      const fresh = [];
      for (const peer of peers) {
        if (peer === self || delivered.has(peer) || !entries.has(peer)) continue;
        delivered.add(peer);
        fresh.push({ worker: peer.number, ...entries.get(peer) });
      }
      return fresh;
    }
  };
}

// Follow-up variant. Hold the lead until the receiving worker has seen the alias.
export function matchedBoard(peers, self, entries) {
  const base = leadBoard(peers, self, entries);
  let policy;
  return {
    publish(path, text) {
      base.publish(path, text);
      if (!/^(?:\.\/)?accounts\/a[0-9]+\.json$/.test(path)) return;
      try {
        const account = JSON.parse(text);
        if (typeof account?.policy === "string") policy = account.policy;
      } catch {
        // A partial account read cannot establish the alias.
      }
    },
    updates() {
      return policy ? base.updates().filter(item => item.alias === policy) : [];
    }
  };
}
