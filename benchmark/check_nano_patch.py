"""Apply previously inspected patch diffs to disposable copies and run hidden checks."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from nano_patch import OUT, GUIDE, TASKS, original

DEPS = Path(os.environ.get('FAN_PATCH_DEPS','/private/tmp/fan-transfer-holdout/deps')).resolve()
CHECKS = Path('benchmark/external_checks').resolve()
RESULTS = Path('benchmark/nano_patch_checks.jsonl')

def check(name, diff=None, baseline=None):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        env = dict(PATH=os.environ['PATH'],HOME=tmp,TMPDIR=tmp,GOENV='off',GOPROXY='off',
                   GOCACHE=str(DEPS/'cache'), GOTOOLCHAIN='local',CGO_ENABLED='0')
        (root/name).write_text(baseline if baseline is not None else original(name))
        (root/'GUIDE.md').write_text(GUIDE)
        if diff:
            files = subprocess.check_output(['git','apply','--numstat','-'],cwd=root,env=env,input=diff,text=True)
            assert {s.split('\t')[-1] for s in files.splitlines()} <= {name,'GUIDE.md'}
            subprocess.run(['git','apply','--whitespace=nowarn','-'],cwd=root,env=env,input=diff,text=True,check=True)
            assert all(f.is_file() and not f.is_symlink() for f in root.iterdir())
        docs = (root/'GUIDE.md').read_text().strip() != GUIDE.strip()
        if name.endswith('.js'):
            shutil.copytree(DEPS/'node_modules',root/'node_modules')
            (root/'package.json').write_text('{"type":"module"}')
            test = name.replace('.js','.mjs')
            shutil.copy(CHECKS/test,root/test)
            cmd=['node','--permission','--allow-fs-read='+str(root.resolve()), test]
        elif name == 'keys.py':
            shutil.copy(CHECKS/'keys_test.py',root)
            cmd=[sys.executable,'-ISB','keys_test.py']
        elif name.endswith('.py'):
            (root/'markup').mkdir()
            (root/name).rename(root/'markup/__init__.py')
            shutil.copy(DEPS/'_native.py',root/'markup')
            shutil.copy(CHECKS/'markup_test.py',root)
            cmd=[sys.executable,'-ESB','markup_test.py']
        else:
            test = Path(name).stem + '_test.go'
            shutil.copy(CHECKS/test,root)
            cmd=[str(DEPS/'go/bin/go') if (DEPS/'go/bin/go').exists() else 'go','test','-timeout=5s',name,test]
        try:
            proc=subprocess.run(cmd,cwd=root,env=env,capture_output=True,text=True,timeout=60 if name.endswith('.go') else 7)
            return dict(passed=proc.returncode==0,docs=docs,log=(proc.stdout+proc.stderr)[:850])
        except subprocess.TimeoutExpired:
            return dict(passed=False,docs=docs,log="timeout")

if __name__=='__main__':
    if sys.argv[1:] == ['--retry']:
        OUT = OUT.with_name('nano_patch_retry.jsonl')
        RESULTS = RESULTS.with_name('nano_patch_retry_checks.jsonl')
    if sys.argv[1:] == ['--review-only']:
        OUT = OUT.with_name('nano_patch_review_only.jsonl')
        RESULTS = RESULTS.with_name('nano_patch_review_only_checks.jsonl')
    rows=list(map(json.loads,OUT.read_text().splitlines()))
    done=list(map(json.loads,RESULTS.read_text().splitlines())) if RESULTS.exists() else []
    with RESULTS.open('a') as f:
        for r in rows[len(done):]:
            result=check(r['case'],r['diff']) if r['diff'] else dict(passed=False,docs=False,log='No approved preview')
            result.update(case=r['case'],pair=r['pair'])
            print(json.dumps(result),file=f,flush=True)
            print(result,flush=True)
