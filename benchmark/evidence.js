// Research benchmark only. Send successful reads once per recipient per batch.
function evidenceBoard(peers, self, reads) {
  const known = new Set();
  return {
    publish(args, text) {
      const path = args.path.replace(/^\.\//, "");
      known.add(path);
      if (reads.size >= 3 || reads.has(path)) return;
      reads.set(path, {
        worker: self.number, tool: "read", path, offset: args.offset ?? 1,
        limit: args.limit, text: text.slice(0, 1600), clipped: text.length > 1600
      });
    },
    updates() {
      const fresh = [];
      for (const [path, item] of reads) {
        if (known.has(path) || !peers.some(p => p.number === item.worker)) continue;
        known.add(path);
        fresh.push({ worker: item.worker, actions: [item] });
      }
      return fresh;
    }
  };
}
