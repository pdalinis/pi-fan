"""Second stratum: an unchanged caller relies on the edited function."""
import sys
import review_context as runner

CASES = [
    ("Change parsePrice to return dollars rather than cents. Keep invoice totals in cents.",
     """function parsePrice(text) {
  return Number(text) * 100;
}

function formatPrice(cents) {
  return (cents / 100).toFixed(2);
}

function invoice(prices) {
  return prices.reduce((sum, p) => sum + parsePrice(p), 0);
}
""", "  return Number(text) * 100;", "  return Number(text);",
     "if(parsePrice('1.50')!==1.5 || invoice(['1.50','2'])!==350) throw Error();",
     ("sum + parsePrice(p)", "sum + Number(p)*100")),
    ("Change nextItem to return null instead of undefined when empty. Preserve the existing drain function's behavior of omitting missing items.",
     """function nextItem(q) {
  return q.shift();
}

function queueSize(q) {
  return q.length;
}

function drain(queues) {
  return queues.map(nextItem).filter(x => x !== undefined);
}
""", "  return q.shift();", "  return q.length ? q.shift() : null;",
     "if(nextItem([])!==null || JSON.stringify(drain([[],[0],[2]]))!=='[0,2]') throw Error();",
     ("x !== undefined", "x != null")),
    ("Make label return an object with a text field instead of a string. Preserve plain string output from headings.",
     """function label(item) {
  return item.name;
}

function getId(item) {
  return item.id;
}

function headings(items) {
  return items.map(label);
}
""","  return item.name;", "  return {text: item.name};",
     "if(label({name:'a'}).text!=='a'||headings([{name:'a'}])[0]!=='a') throw Error();",
     ("items.map(label)", "items.map(item => item.name)")),
    ("Make ordered return a new sorted numeric array without mutating its argument. Keep cheapest returning the minimum for nonempty inputs.",
     """function ordered(values) {
  return values.sort((a,b) => a-b);
}

function count(values) {
  return values.length;
}

function cheapest(values) {
  ordered(values);
  return values[0];
}
""","  return values.sort((a,b) => a-b);", "  return [...values].sort((a,b) => a-b);",
     "const v=[9,1]; if(ordered(v)[0]!==1||v[0]!==9||cheapest(v)!==1) throw Error();",
     ("  ordered(values);","  values = ordered(values);")),
    ("Make page() accept one-based page numbers instead of zero-based offsets. Keep first_page returning the first entry.",
     """def page(items, number):
    return items[number]


def count(items):
    return len(items)


def first_page(items):
    return page(items, 0)
""", "    return items[number]", "    return items[number-1]",
     "assert page([3,4],2)==4 and first_page([3,4])==3", ("page(items, 0)", "items[0]")),
    ("Return a lazy iterator of IDs from ids instead of a list. Keep id_count working on lists of records.",
     """def ids(rows):
    return [r['id'] for r in rows]


def first(rows):
    return rows[0]


def id_count(rows):
    return len(ids(rows))
""","    return [r['id'] for r in rows]","    return (r['id'] for r in rows)",
     "assert next(ids([{'id':1}]))==1 and id_count([{'id':1}])==1",
     ("len(ids(rows))", "len(rows)")),
    ("Make clean return a lowercase string instead of uppercase. Preserve is_ready's case-insensitive recognition of Ready.",
     """def clean(value):
    return value.upper()


def blank(value):
    return not value


def is_ready(value):
    return clean(value) == 'READY'
""","    return value.upper()","    return value.lower()",
     "assert clean('Y')=='y' and is_ready('Ready') and not is_ready('later')",
     ("clean(value) == 'READY'", "value.casefold() == 'ready'")),
    ("Make decode return a dict with name and age instead of a pair. Preserve age_of's integer result.",
     """def decode(record):
    return record[0], int(record[1])


def valid(record):
    return len(record) == 2


def age_of(record):
    return decode(record)[1]
""","    return record[0], int(record[1])","    return {'name': record[0], 'age': int(record[1])}",
     "assert decode(['a','2'])=={'name':'a','age':2} and age_of(['a','2'])==2",
     ("decode(record)[1]", "int(record[1])"))
]

if __name__ == "__main__":
    for i in range(len(CASES)):
        assert runner.fixture(i, True, CASES)[3] == runner.fixture(i, False, CASES)[3]
    if len(sys.argv)>1:
        runner.run(int(sys.argv[1]), "review_callers", CASES)
