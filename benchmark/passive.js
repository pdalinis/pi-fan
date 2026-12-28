// Benchmark-only substitute for the board in a temporary extension copy.
function passiveBoard(peers, self, activity) {
  const seen = new Set();
  const pending = new Set();
  activity.set(self, pending);
  return {
    publish(tool, args) {
      if (!["read", "ls", "find", "grep"].includes(tool)) return;
      const entry = JSON.stringify({
        tool, path: singleLine(args.path ?? ".").slice(0, 140),
        pattern: args.pattern && singleLine(args.pattern).slice(0, 100),
        offset: args.offset, limit: args.limit
      });
      if (pending.size < 24) pending.add(entry);
    },
    updates() {
      const fresh = [];
      for (const peer of peers) {
        if (peer === self) continue;
        const row = { worker: peer.number };
        if (!seen.has(peer)) {
          row.assignment = (peer.followup?.guidance ?? peer.task).slice(0, 300);
          seen.add(peer);
        }
        const items = [];
        for (const item of activity.get(peer)) {
          const id = peer.number + ":" + item;
          if (seen.has(id)) continue;
          seen.add(id);
          items.push(JSON.parse(item));
        }
        if (items.length) row.actions = items.slice(-6);
        if (row.assignment || row.actions) fresh.push(row);
      }
      return fresh;
    }
  };
}
