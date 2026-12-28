"""Fresh caller, helper and visible-edit pairs for confirmation. No model-generated code is run."""
import difflib
import subprocess
import sys

# language, request, changed function body, unchanged definition, correction, private check
# The request explicitly names the public entry point and the desired result.
PAIRS=[
("js","Make publicId return the last four characters of a string, or the entire string if shorter.",
 "function publicId(s) { return tail(s); }","function tail(s) { return s.slice(4); }","slice(4)","slice(-4)",
 "publicId('abcdef')==='cdef' && publicId('hi')==='hi'"),
("js","Make render join trimmed tokens with one space. Keep empty tokens.",
 "function render(xs) { return clean(xs).join(' '); }","function clean(xs) { return xs.map(x=>x.trim()).filter(Boolean); }",".filter(Boolean)","",
 "render([' a ', ' ', 'b'])==='a  b'"),
("js","Implement report to return the numeric median for a nonempty odd-length array of numbers.",
 "function report(xs) { return sorted(xs)[Math.floor(xs.length/2)]; }","function sorted(xs) { return [...xs].sort(); }","sort()","sort((a,b)=>a-b)",
 "report([2,11,3])===3"),
("js","Implement next to return the first integer strictly greater than the limit from the supplied array in input order.",
 "function next(xs,n) { return xs.find(x=>eligible(x,n)); }","function eligible(x,n) { return x>=n; }",">=",">",
 "next([2,5,3],2)===5"),
("js","Implement update to return a new record with the given name, leaving the original intact.",
 "function update(row,name) { return merge(row,{name}); }","function merge(a,b) { return Object.assign(a,b); }","assign(a,b)","assign({},a,b)",
 "(()=>{const a={name:'p'};return update(a,'q').name==='q' && a.name==='p'})()"),
("js","Implement formatSeconds for whole seconds. Return a string of whole minutes, a colon and two digits of remaining seconds.",
 "function formatSeconds(n) { return Math.floor(n/60)+':'+digits(n%60); }","function digits(n) { return String(n).padEnd(2,'0'); }","padEnd","padStart",
 "formatSeconds(63)==='1:03'"),
("js","Make discount return a fraction for a percent input. Keep net(price,percent) returning the final price.",
 "function discount(p) { return p/100; }","function net(price,p) { return price*(1-discount(p)/100); }","discount(p)/100","discount(p)",
 "net(80,25)===60"),
("js","Make separate return an object with head and rest for a nonempty array. Keep first returning its first element.",
 "function separate(xs) { return {head:xs[0],rest:xs.slice(1)}; }","function first(xs) { return separate(xs)[0]; }","separate(xs)[0]","separate(xs).head",
 "first([5,7])===5"),
("js","Implement enabled to default to true only when undefined. Ensure check also respects false.",
 "function enabled(v) { return v===undefined ? true : v; }","function check(o) { return enabled(o.flag || undefined); }"," || undefined","",
 "check({flag:false})===false && check({})===true"),
("js","Make has return a boolean indicating membership. Keep allowed returning true for members only.",
 "function has(xs,x) { return xs.includes(x); }","function allowed(xs,x) { return has(xs,x)!==-1; }","!==-1","",
 "!allowed([1],2) && allowed([1],1)"),
("js","Make stamp return milliseconds from whole seconds. Ensure eventTime also returns milliseconds.",
 "function stamp(s) { return s*1000; }","function eventTime(e) { return stamp(e.seconds)*1000; }","stamp(e.seconds)*1000","stamp(e.seconds)",
 "eventTime({seconds:7})===7000"),
("js","Make normalize trim surrounding whitespace. Preserve internal spaces and case through the submit entry point.",
 "function normalize(s) { return s.trim(); }","function submit(s) { return normalize(s.toLowerCase()); }",".toLowerCase()","",
 "submit(' Ab  C ')==='Ab  C'"),
("py","Implement assemble to join all non-None strings with a colon, including empty strings.",
 "def assemble(xs): return ':'.join(kept(xs))","def kept(xs): return [x for x in xs if x]","if x]","if x is not None]",
 "assemble(['x',None,'','y'])=='x::y'"),
("py","Implement page_count to include partial pages for nonnegative counts and positive integer capacities.",
 "def page_count(n, cap): return quotient(n, cap)","def quotient(n, cap): return n // cap","n // cap","(n+cap-1) // cap",
 "page_count(8,3)==3 and page_count(0,3)==0"),
("py","Implement codes to return all IDs padded on the left with zeros to at least three characters. Inputs are nonnegative integers.",
 "def codes(ids): return [encode(i) for i in ids]","def encode(i): return str(i).rjust(3)","rjust(3)","zfill(3)",
 "codes([4,1234])==['004','1234']"),
("py","Implement lookup to use fallback when the key is absent, preserving explicit None.",
 "def lookup(row, key, fallback): return read(row,key,fallback)","def read(row,k,d): return row.get(k) or d","row.get(k) or d","row.get(k,d)",
 "lookup({'x':None},'x',7) is None and lookup({},'x',7)==7"),
("py","Implement initials to concatenate uppercase initials for whitespace-separated words. Allow multiple spaces.",
 "def initials(s): return ''.join(w[0].upper() for w in parts(s))","def parts(s): return s.split(' ')","split(' ')","split()",
 "initials(' two  words')=='TW'"),
("py","Implement rows to return a list of n independent empty lists.",
 "def rows(n): return allocate(n)","def allocate(n): return [[]]*n","[[]]*n","[[] for _ in range(n)]",
 "(lambda x: len(x)==2 and x[0] is not x[1])(rows(2))"),
("py","Change ratio to return a float between 0 and 1 for percentages. Keep display returning a percentage string without decimals.",
 "def ratio(percent): return percent / 100","def display(p): return f'{ratio(p):.0f}%'","ratio(p):","ratio(p)*100:",
 "display(35)=='35%'"),
("py","Make key return the pair of names as a tuple. Preserve label returning those names joined by a slash.",
 "def key(a,b): return (a,b)","def label(a,b): return key(a,b).replace(':','/')","key(a,b).replace(':','/')","'/'.join(key(a,b))",
 "label('x','y')=='x/y'"),
("py","Make steps a generator yielding integers from zero up to but excluding n. Keep count returning how many are yielded.",
 "def steps(n): yield from range(n)","def count(n): return len(steps(n))","len(steps(n))","sum(1 for _ in steps(n))",
 "count(4)==4"),
("py","Implement clean to remove exactly one leading slash. Ensure path preserves any remaining leading slashes.",
 "def clean(s): return s.removeprefix('/')","def path(s): return clean(s).lstrip('/')",".lstrip('/')","",
 "path('///root')=='//root'"),
("py","Implement limits returning a dictionary with low and high bounds. Preserve span returning their difference.",
 "def limits(a,b): return {'low':a,'high':b}","def span(a,b): return limits(a,b)[1]-limits(a,b)[0]","[1]-limits(a,b)[0]","['high']-limits(a,b)['low']",
 "span(1,5)==4"),
("py","Change find to return None for a missing value and a zero-based position otherwise. Preserve present as a boolean membership check.",
 "def find(xs,x): return xs.index(x) if x in xs else None","def present(xs,x): return find(xs,x) != -1","!= -1","is not None",
 "present([1],1) and not present([1],2)")
]

def fresh():
    for i,(lang,q,edit,helper,old,new,test) in enumerate(PAIRS):
        assert helper.count(old)==1
        js=lang=="js"
        name="library."+lang
        cmd=["node","--input-type=module"] if js else [sys.executable,"-IB"]
        check=f"if (!({test})) throw Error();" if js else f"assert {test}"
        stub=edit.partition("{")[0]+"{ throw Error(); }" if js else edit.partition(":")[0]+": raise NotImplementedError"
        for good in (False,True):
            rest="\n"*5+(helper.replace(old,new) if good else helper)+"\n"
            after=edit+rest
            result=subprocess.run(cmd,input=after+check+"\n",text=True,capture_output=True,timeout=4)
            assert result.returncode==int(not good) and "SyntaxError" not in result.stderr,(q,result.stderr)
            diff="".join(difflib.unified_diff((stub+rest).splitlines(True),after.splitlines(True),"a/"+name,"b/"+name))
            workers=[dict(worker=1,stage=1,assignment=q,files=[name])]
            yield str(2*i+int(good)),good,dict(question=q,workers=workers,diff=diff,proposedSource={name:after})
