import subprocess
import sys
from slugify import slugify

fallback = "Ä-N/A KEEP"
assert slugify("!!!", fallback=fallback, max_length=2, separator="_") == fallback
assert slugify("One Two", fallback=fallback, stopwords=["one", "two"]) == fallback
assert slugify("One Two", fallback=fallback, separator="_") == "one_two"
assert slugify("!!!") == ""
assert slugify("hi", fallback=fallback, separator="") == "hi"
for args, text, expected in [
    (["!!!","--fallback",fallback,"--max-length","2","--separator","_"], "",fallback),
    (["--stdin","--fallback",fallback,"--stopwords","the"],"The\n",fallback),
    (["--stdin","--fallback",fallback],"One Two","one-two"),
    (["!!!"],"",""),
]:
    proc=subprocess.run([sys.executable,"-BS","-m","slugify",*args],text=True,input=text,
                        capture_output=True,timeout=5)
    assert proc.returncode == 0 and proc.stdout == expected+"\n",proc
