"""Check negative and positive controls without passing examples to the models."""
from check_nano_patch import check, original, TASKS

def reference(name):
    src = original(name)
    if name == "limit.js":
        return src.replace("let activeCount = 0;", "let activeCount = 0, paused = false;").replace(
            "activeCount < concurrency", "!paused && activeCount < concurrency").replace(
            "activeCount: {", """paused: { get: () => paused },
            pause: { value() { paused = true; } },
            resume: { value() { paused = false; while (!paused && queue.size && activeCount < concurrency) resumeNext(); } },
            activeCount: {""")
    if name == "retry.js":
        return src.replace("const operation =", "if (options.signal?.aborted) return reject(options.signal.reason); const operation =").replace(
            "operation.stop();\n\t\t\t\t\t\treject(error);", "cleanUp(); return reject(error);")
    if name == "markup.py":
        return src.replace("    def join(", "    def join_non_none(self, items):\n        return self.join(i for i in items if i is not None)\n\n    def join(")
    return src + """
func SplitWithComments(s string) ([]string, error) {
 t := NewTokenizer(strings.NewReader(s))
 out := []string{}
 for {
  token, err := t.Next()
  if err == io.EOF { return out, nil }
  if err != nil { return out, err }
  out = append(out, token.value)
 }
}
"""

if __name__ == "__main__":
    for name in TASKS:
        negative, positive = check(name), check(name,baseline=reference(name))
        print(name,negative["passed"],positive["passed"],positive["log"][:280])
        assert not negative["passed"] and positive["passed"]
