"""Final independent validation. Two equal blocks in each round. No gold labels in requests."""
import sys
from review_context import fixture, run

# Block 1: data transformations. Four JS and four Python cases.
DATA = [
    ("Implement normalizeLabels to trim strings and discard empty labels while preserving duplicates.",
     """function trimmed(labels) {
  return labels.map(s => s.trim());
}

function logLabel(value) {
  return JSON.stringify(value);
}

function normalizeLabels(labels) {
  throw Error();
}
""","  throw Error();","  return trimmed(labels);",
     "if(JSON.stringify(normalizeLabels([' a ',' ','a']))!=='[\"a\",\"a\"]')throw Error();",
     ("s.trim());", "s.trim()).filter(Boolean);")),
    ("Include inactive customers in the export when includeInactive is true.",
     """function select(rows, includeInactive) {
  return rows.filter(r => r.active);
}

function header() {
  return 'name';
}

function exportNames(rows, includeInactive) {
  return select(rows, false).map(r => r.name);
}
""","  return rows.filter(r => r.active);","  return rows.filter(r => includeInactive || r.active);",
     "const xs=[{name:'a',active:false}];if(exportNames(xs,true)[0]!=='a'||exportNames(xs,false).length)throw Error();",
     ("select(rows, false)", "select(rows, includeInactive)")),
    ("Make splitLine return a pair of strings split on the first equals sign, leaving later equals signs in the value. Inputs always contain an equals sign.",
     """function splitLine(line) {
  return line.split('=');
}
""","  return line.split('=');","  return line.split('=', 2);",
     "if(JSON.stringify(splitLine('x=a=b'))!=='[\"x\",\"a=b\"]')throw Error();",
     ("line.split('=', 2)", "[line.slice(0,line.indexOf('=')),line.slice(line.indexOf('=')+1)]")),
    ("Update the JSON export to use a user_id key instead of userId. Keep the numeric ID unchanged.",
     """function makeRow(id) {
  return {userId: id};
}

function getId(user) {
  return user.id;
}

function encode(user) {
  return JSON.stringify(makeRow(getId(user)), ['userId']);
}
""","  return {userId: id};","  return {user_id: id};",
     "if(encode({id:3})!=='{\"user_id\":3}')throw Error();",
     (", ['userId']", "")),
    ("Add unique_words to return the first spelling of each word, ignoring case and preserving order.",
     """def distinct(words):
    seen = set()
    for word in words:
        key = word
        if key not in seen:
            seen.add(key)
            yield word


def unique_words(words):
    raise NotImplementedError
""","    raise NotImplementedError","    return list(distinct(words))",
     "assert unique_words(['HELLO','a','hello'])==['HELLO','a']", ("key = word","key = word.casefold()")),
    ("Preserve the full precision of input temperatures. Do not round them to integers.",
     """def read_temp(text):
    return round(float(text))


def sensor_id(row):
    return row['id']


def decode(row):
    return int(read_temp(row['degrees']))
""","    return round(float(text))","    return float(text)",
     "assert decode({'degrees':'-2.75'}) == -2.75", ("int(read_temp(row['degrees']))","read_temp(row['degrees'])")),
    ("Implement pairs so adjacent values produce overlapping pairs in order. Ignore trailing singletons.",
     """def pairs(items):
    raise NotImplementedError
""","    raise NotImplementedError","    return list(zip(items[::2], items[1::2]))",
     "assert pairs([1,2,3])==[(1,2),(2,3)] and pairs([])==[]", ("items[::2], items[1::2]", "items, items[1:]")),
    ("Return coordinate dictionaries from point instead of tuples. Keep x_value returning the x coordinate.",
     """def point(x, y):
    return (x, y)


def origin():
    return point(0, 0)


def x_value(x, y):
    return point(x, y)[0]
""","    return (x, y)", "    return {'x': x, 'y': y}",
     "assert point(1,2)=={'x':1,'y':2} and x_value(3,4)==3", ("point(x, y)[0]", "x"))
]

# Block 2: state and limits.
STATE = [
    ("Increase the allowed attachment count from 3 to 6, rejecting the seventh.",
     """const LIMIT = 3;

function canAdd(files) {
  return files.length < LIMIT;
}

function add(files, file) {
  if (canAdd(files) && files.length < 3) files.push(file);
}
""","const LIMIT = 3;", "const LIMIT = 6;",
     "const files=[];for(let i=0;i<7;i++) add(files,i);if(files.length!==6)throw Error();",
     (" && files.length < 3", "")),
    ("Implement takeNext so it removes and returns the oldest enqueued item, or undefined if empty.",
     """const pending = [];

function enqueue(value) {
  pending.push(value);
}

function size() {
  return pending.length;
}

function takeNext() {
  throw Error();
}
""","  throw Error();","  return pending.pop();",
     "enqueue(2);enqueue(1);if(takeNext()!==2||size()!==1||takeNext()!==1||takeNext()!==undefined)throw Error();",
     ("pending.push(value)", "pending.unshift(value)")),
    ("Add a reset method that clears all recorded samples, including the reported maximum. Samples are nonnegative.",
     """let samples = [];
let peak = 0;

function record(n) {
  samples.push(n);
  peak = Math.max(peak,n);
}

function maximum() {
  return peak;
}

function reset() {
  throw Error();
}
""","  throw Error();","  samples = [];",
     "record(5);reset();if(maximum()!==0||samples.length!==0)throw Error();record(1);if(maximum()!==1)throw Error();",
     ("let peak = 0;\n\nfunction record(n) {\n  samples.push(n);\n  peak = Math.max(peak,n);\n}\n\nfunction maximum() {\n  return peak;", "function record(n) {\n  samples.push(n);\n}\n\nfunction maximum() {\n  return Math.max(0,...samples);")),
    ("Implement remaining so it never returns a negative value.",
     """function remaining(limit, used) {
  throw Error();
}
""","  throw Error();","  return Math.min(0,limit-used);",
     "if(remaining(1,2)!==0||remaining(3,1)!==2)throw Error();",("Math.min","Math.max")),
    ("Make a page expire at age 30 instead of 60. Keep ages below 30 valid.",
     """def expired(age):
    return age >= 60


def age(now, created):
    return now - created


def valid(age):
    return age < 60
""","    return age >= 60","    return age >= 30",
     "assert expired(30) and not valid(30) and valid(29)",("age < 60","not expired(age)")),
    ("Implement reserve so it refuses duplicate ticket numbers and records successful reservations.",
     """def remember(book, ticket):
    book = book.copy()
    book.add(ticket)


def count(book):
    return len(book)


def reserve(book, ticket):
    raise NotImplementedError
""","    raise NotImplementedError","    if ticket in book:\n        return False\n    remember(book, ticket)\n    return True",
     "b=set();assert reserve(b,1) and not reserve(b,1) and count(b)==1",("    book = book.copy()\n","")),
    ("Use a default timeout of 12 seconds on new connections, preserving explicit values.",
     """DEFAULT_TIMEOUT = 5


def connection(timeout):
    return {'timeout': timeout}


def connect(timeout=None):
    return connection(5 if timeout is None else timeout)
""","DEFAULT_TIMEOUT = 5","DEFAULT_TIMEOUT = 12",
     "assert connect()['timeout']==12 and connect(1)['timeout']==1",("connection(5 if","connection(DEFAULT_TIMEOUT if")),
    ("Implement in_stock for a requested positive quantity. Accept exactly the available quantity.",
     """def in_stock(available, quantity):
    raise NotImplementedError
""","    raise NotImplementedError","    return available > quantity",
     "assert in_stock(3,3) and not in_stock(3,4)",("available > quantity","available >= quantity"))
]

BLOCKS = {"data": DATA, "state": STATE}
if __name__ == "__main__":
    for block in BLOCKS.values():
        for i in range(len(block)):
            fixture(i, True, block)
            fixture(i, False, block)
    if len(sys.argv) > 1:
        key, n = sys.argv[1:3]
        if sys.argv[3:] not in ([], ["--minicpm"]):
            raise SystemExit("Expected data|state 0|1 [--minicpm]")
        local = bool(sys.argv[3:])
        prefix = "review_minicpm_" if local else "review_release_"
        assert n in ("0", "1")
        run(int(n), prefix+key, BLOCKS[key], candidate=True, proposed=True, local=local)
