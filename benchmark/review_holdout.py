"""Final validation. Run the shipped review prompt with and without source."""
import sys
from review_context import fixture, run

CASES = [
    ("Allow zero retries explicitly, keeping the default of three for missing configuration.",
     """function retries(config) {
  return config.attempts || 3;
}

function logLine(config) {
  return String(retries(config));
}

function runBudget(config) {
  const limit = retries(config);
  return Math.max(1, limit);
}
""", "  return config.attempts || 3;", "  return config.attempts ?? 3;",
     "if(runBudget({attempts:0})!==0||runBudget({})!==3)throw Error();", ("Math.max(1, limit)", "Math.max(0, limit)")),
    ("Implement resultCount so it counts the number of distinct user IDs in the records.",
     """function ids(records) {
  return records.map(r => r.id);
}

function first(records) {
  return records[0];
}

function resultCount(records) {
  throw Error();
}
""","  throw Error();","  return ids(records).length;",
     "if(resultCount([{id:2},{id:2},{id:3}])!==2)throw Error();",
     ("records.map(r => r.id)", "[...new Set(records.map(r => r.id))]")),
    ("Change parseTimeout to return milliseconds instead of seconds. Keep waitMs returning milliseconds.",
     """function parseTimeout(input) {
  return Number(input);
}

function isPositive(input) {
  return parseTimeout(input) > 0;
}

function waitMs(input) {
  return 1000 * parseTimeout(input);
}
""","  return Number(input);","  return Number(input) * 1000;",
     "if(parseTimeout('2')!==2000 || waitMs('3')!==3000)throw Error();",
     ("1000 * parseTimeout(input)","1000 * Number(input)")),
    ("End the trial when elapsed days reach the allowed duration, including the exact boundary.",
     """function expired(days, allowed) {
  throw Error();
}
""","  throw Error();","  return days > allowed;",
     "if(!expired(7,7)||expired(6,7))throw Error();", ("days > allowed","days >= allowed")),
    ("Switch exported report columns to semicolons. Rows must align with the header.",
     """DELIMITER = ','


def header(fields):
    return DELIMITER.join(fields)


def row(values):
    return ','.join(map(str, values))
""","DELIMITER = ','","DELIMITER = ';'",
     "assert header(['a','b'])=='a;b' and row([1,2])=='1;2'",
     ("return ','.join","return DELIMITER.join")),
    ("Implement active_names to list only active customers' names in input order.",
     """def customers(rows):
    return rows


def display(row):
    return row['name']


def active_names(rows):
    raise NotImplementedError
""","    raise NotImplementedError","    return [display(r) for r in customers(rows)]",
     "assert active_names([dict(active=False,name='a'),dict(active=True,name='b')])==['b']",
     ("return rows","return [r for r in rows if r['active']]")),
    ("Change the default branch for new projects to main. Honor any explicit branch.",
     """DEFAULT_BRANCH = 'master'


def defaults():
    return {'branch': DEFAULT_BRANCH}


def create_project(settings):
    return {'branch': settings.get('branch', 'master')}
""","DEFAULT_BRANCH = 'master'","DEFAULT_BRANCH = 'main'",
     "assert create_project({})['branch']=='main' and create_project({'branch':'dev'})['branch']=='dev'",
     ("settings.get('branch', 'master')", "settings.get('branch', DEFAULT_BRANCH)")),
    ("Implement last_event so it returns the newest event, or None if the sequence is empty. Input is in chronological order.",
     """def last_event(events):
    raise NotImplementedError
""","    raise NotImplementedError","    return events[0] if events else None",
     "assert last_event([1,2,3])==3 and last_event([]) is None", ("events[0]", "events[-1]"))
]

if __name__ == "__main__":
    for i in range(len(CASES)):
        assert (fixture(i,True,CASES)[3]==fixture(i,False,CASES)[3]) == (i not in (3,7))
    if len(sys.argv)>1:
        run(int(sys.argv[1]), "review_holdout", CASES, candidate=True)
