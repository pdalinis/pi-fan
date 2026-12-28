"""Replay only the manually inspected README snippets from the original eight patches."""
import json
import os
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path
from check_nano_repos import GO, ROOT, OUT, project
import re
if sha256(OUT.read_bytes()).hexdigest() != '4b04f39f017a487b028d3d15c3453043648b5819d0ab2c530438e5dde1818d50':
    raise SystemExit('Different patches require new example inspection and checks')
rows = list(map(json.loads, OUT.read_text().splitlines()))

def example(i, post='', args=None, stdin=None):
    r = rows[i]
    with tempfile.TemporaryDirectory() as base:
        root = Path(base) / 'repo'
        root.mkdir()
        project(r['case'])[1](root)
        env = dict(HOME=base, PATH=os.environ['PATH'], TMPDIR=base, GOENV='off', GOTOOLCHAIN='local', GOCACHE=str(ROOT / 'go-cache'), GOPROXY='off', CGO_ENABLED='0', PYTHONPATH=str(ROOT / 'deps'))
        subprocess.run(['git', 'apply', '--whitespace=nowarn', '-'], input=r['diff'], cwd=root, text=True, check=True)
        if r['case'] == 'pflag':
            content = '\n'.join((line[1:] for line in r['diff'].split('+++ b/README.md')[1].splitlines() if line.startswith('+')))
            block = re.search('```go\\n(.*?)\\n```', content, re.S)[1]
            if i == 5:
                block = 'flag := pflag.NewFlagSet("demo",pflag.ContinueOnError)\n' + block + '\nflag.Parse([]string{"--ss=v1,v2","--ss=v3"})\nt.Log(*ss)\nflags:=pflag.NewFlagSet("second",pflag.ContinueOnError)\n' + re.findall('```go\\n(.*?)\\n```', content, re.S)[1].replace('val.Append("extra")', 'val.Append("extra"); t.Log(val.GetSlice())')
            (root / 'demo_test.go').write_text('package pflag_test\nimport ("testing"; "github.com/spf13/pflag")\nfunc TestDemo(t *testing.T){\n' + block + '\n' + post + '\n}\n')
            cmd = [str(GO), 'test', '-v', '-run', '^TestDemo$', '.']
        else:
            cmd = [sys.executable, '-BS', '-m', 'slugify', *args]
        p = subprocess.run(cmd, env=env, cwd=root, text=True, input=stdin, capture_output=True, timeout=20)
        print(i, p.returncode, (p.stdout + p.stderr)[:600])
example(0, args=['--stdin', '--stopwords', 'the', '--fallback', 'N/A'], stdin='the\n')
example(1, args=['--stopwords', 'the', 'a', 'an', '--', 'the', 'a', 'an', '--fallback', 'default-slug'])
example(1, args=['--stdin', '--fallback', 'N/A --- Not Normalized'], stdin='\n')
example(2, 't.Log(*ss)')
example(3, 't.Log(ss,sa)')
example(4, 't.Log(*ss,*sa)')
example(5, 't.Log(val.GetSlice())')
example(6, args=['--stopwords', 'the', 'in', 'a', 'hurry', '--fallback', 'no-slug-available', '--', 'the', 'in', 'a', 'hurry'])
example(6, args=['--stdin', '--fallback', 'no-slug-available'], stdin='-- -- --\n')
example(7, args=['--stopwords', 'the', '--fallback', 'N/A', 'the'])
example(7, args=['--stdin', '--stopwords', 'the', '--fallback', 'N/A'], stdin='the\n')
