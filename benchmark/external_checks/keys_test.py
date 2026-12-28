from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent))
import keys

assert 'make_key' in keys.__all__
assert keys.make_key()(1, z=3, a=2) == keys.hashkey(1, a=2, z=3)
assert keys.make_key('trace')(4, trace=[], t=1) == keys.hashkey(4, t=1)
names = ['trace']
f = keys.make_key(iter(names), typed=True)
names.append('keep')
kw = dict(typed=False, ignore=3, trace=[], keep=5)
for n in (1, 1.0, True):
    k = f('trace', n, **kw)
    expected = keys.typedkey('trace', n, keep=5, ignore=3, typed=False)
    assert type(k) is type(expected) and k == expected and hash(k) == hash(expected)
assert kw == dict(typed=False, ignore=3, trace=[], keep=5)
assert f(a=1) != f(a=1.0)
assert keys.make_key()(a=1) == keys.make_key()(a=1.0)
assert keys.make_key(['ignored'])(ignored=[]) == keys.hashkey()
assert keys.methodkey(object(), 1) == keys.hashkey(1)
try:
    keys.make_key((), True)
except TypeError:
    pass
else:
    raise AssertionError("typed must be keyword-only")
