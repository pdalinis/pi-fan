// For a read-only, immutable research fixture only. One cache per batch.
export function hybridBoard(self, cache, trace, select, deduplicate = false, {reuseReads = true, inject = true} = {}) {
  const delivered = new Set();
  const known = new Set();
  let budget = 16000;
  const worker = self.number;
  return {
    wrap(read) {
      return { ...read, async execute(id, args, signal, ...rest) {
        signal?.throwIfAborted();
        const path = args.path.replace(/^\.\//, "");
        const key = JSON.stringify([self.stage, path, args.offset ?? 1, args.limit]);
        if (!reuseReads) {
          trace({worker, reuse: "miss", path, offset: args.offset, limit: args.limit});
          const result = await read.execute(id, args, signal, ...rest);
          if (!result.isError && inject) {
            known.add(key);
            if (!cache.has(key)) cache.set(key, {worker, stage: self.stage, path,
              offset: args.offset ?? 1, limit: args.limit, result});
          }
          return result;
        }
        let item = cache.get(key);
        const reuse = !item ? "miss" : item.result ? "completed" : "inflight";
        trace({worker, reuse, path, owner: item?.worker, offset: args.offset, limit: args.limit});
        if (!item) {
          item = {worker, stage: self.stage, path, offset: args.offset ?? 1, limit: args.limit};
          cache.set(key, item);
          item.promise = Promise.resolve().then(() => read.execute(id, args, signal, ...rest)).then(result => {
            if (result.isError) cache.delete(key);
            else item.result = result;
            return result;
          }, error => {
            cache.delete(key);
            throw error;
          });
        }
        const result = await item.promise;
        signal?.throwIfAborted();
        if (!result.isError) known.add(key);
        return structuredClone(result);
      }};
    },
    updates() {
      if (!inject) return [];
      const fresh = [];
      for (const [key, entry] of cache) {
        if (entry.stage !== self.stage || entry.worker === worker || known.has(key) || budget <= 0) continue;
        const text = entry.result?.content?.find(block => block.type === "text")?.text;
        if (!text) continue;
        known.add(key);
        const selected = select?.(self.followup?.guidance ?? self.task, text, budget, entry.path);
        if (select && !selected) continue;
        const excerpt = selected ? selected.text : text.slice(0, budget);
        const offset = entry.offset + (selected?.start ?? 0);
        if (deduplicate) {
          const id = JSON.stringify([entry.path, offset, excerpt]);
          if (delivered.has(id)) continue;
          delivered.add(id);
        }
        budget -= excerpt.length;
        fresh.push({worker: entry.worker, actions: [{tool: "read", path: entry.path,
          offset, limit: selected ? excerpt.split("\n").length : entry.limit, text: excerpt, clipped: excerpt.length < text.length}]});
      }
      return fresh;
    }
  };
}
