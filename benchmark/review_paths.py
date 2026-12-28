"""Independent validation on changes with alternate execution paths."""
from review_context import fixture, run
import sys

CASES = [
    ("Increase the maximum number of records per export from 100 to 250. Keep smaller exports unchanged.",
     """const MAX_ROWS = 100;

function select(rows) {
  return rows.slice(0, MAX_ROWS);
}

function exportRows(rows) {
  const page = select(rows);
  return page.slice(0, 100);
}
""","const MAX_ROWS = 100;", "const MAX_ROWS = 250;",
     "if(exportRows(Array(300)).length!==250||exportRows([1]).length!==1)throw Error();",
     ("return page.slice(0, 100);", "return page.slice(0, MAX_ROWS);")),
    ("Trim surrounding whitespace from the displayed name, preserving internal spaces.",
     """function displayName(user) {
  return user.name;
}

function hasName(user) {
  return Boolean(user.name);
}

function render(user) {
  if (user.cached) return user.name;
  return displayName(user);
}
""","  return user.name;","  return user.name.trim();",
     "for(const cached of [true,false])if(render({name:' A  B ',cached})!=='A  B')throw Error();",
     ("if (user.cached) return user.name;", "if (user.cached) return displayName(user);")),
    ("Make tag matching case insensitive. A tag should match regardless of capitalization.",
     """function matches(tag, term) {
  return tag === term;
}

function countTags(tags) {
  return tags.length;
}

function search(tags, term) {
  if (!tags.includes(term)) return [];
  return tags.filter(t => matches(t, term));
}
""","  return tag === term;", "  return tag.toLowerCase() === term.toLowerCase();",
     "if(search(['Blue','red'],'BLUE').join()!=='Blue')throw Error();",
     ("if (!tags.includes(term))", "if (!tags.length)")),
    ("Change the default page size to 25. Preserve an explicitly supplied size.",
     """function pageSize(size = 10) {
  return size;
}

function offset(page, size) {
  return page * size;
}

function list(options) {
  return pageSize(options.size ?? 10);
}
""","function pageSize(size = 10) {", "function pageSize(size = 25) {",
     "if(list({})!==25||list({size:4})!==4) throw Error();",
     ("options.size ?? 10", "options.size")),
    ("Allow .webp images alongside .png and .jpg when importing files.",
     """FORMATS = {'.png', '.jpg'}


def supported(ext):
    return ext in FORMATS


def import_image(path):
    ext = path[path.rindex('.'):]
    if ext not in ('.png', '.jpg'):
        return False
    return supported(ext)
""","FORMATS = {'.png', '.jpg'}","FORMATS = {'.png', '.jpg', '.webp'}",
     "assert import_image('a.webp') and import_image('a.jpg') and not import_image('a.exe')",
     ("if ext not in ('.png', '.jpg'):", "if ext not in FORMATS:")),
    ("Round monetary totals to two decimal places instead of whole units.",
     """def round_total(value):
    return round(value)


def quantity(items):
    return len(items)


def checkout(items):
    return round_total(int(sum(items)))
""","    return round(value)", "    return round(value, 2)",
     "assert checkout([1.234,2.5])==3.73", ("int(sum(items))","sum(items)")),
    ("Let users disable notifications by setting enabled to False. Default to True when omitted.",
     """def notifications(options):
    return options.get('enabled') or True


def has_options(options):
    return bool(options)


def should_send(settings):
    return notifications({k:v for k,v in settings.items() if v})
""","    return options.get('enabled') or True","    return options.get('enabled', True)",
     "assert not should_send({'enabled':False}) and should_send({})",
     ("items() if v}", "items() if v is not None}")),
    ("Preserve blank lines in the output of the text converter.",
     """def convert(lines):
    return [line.strip() for line in lines if line.strip()]


def line_count(text):
    return len(text.splitlines())


def process(text):
    return convert(filter(None, text.splitlines()))
""","    return [line.strip() for line in lines if line.strip()]", "    return [line.strip() for line in lines]",
     "assert process('one\\n\\ntwo') == ['one','','two']",
     ("filter(None, text.splitlines())", "text.splitlines()"))
]

if __name__ == "__main__":
    for i in range(len(CASES)):
        assert fixture(i,True,CASES)[3] == fixture(i,False,CASES)[3]
    if len(sys.argv)>1:
        run(int(sys.argv[1]), "review_paths", CASES)
