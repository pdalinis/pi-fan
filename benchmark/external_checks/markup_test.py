from markup import Markup
class Sub(Markup):
    pass
class Safe:
    def __html__(self):
        return "<b>"
class Once:
    def __init__(self):
        self.used = False
    def __iter__(self):
        assert not self.used
        self.used = True
        yield from (None, "<x>", None, "", 0, False, Markup("<i>"), Safe(), None)
sep = Sub("<hr>")
result = sep.join_non_none(Once())
assert type(result) is Sub
assert result == "&lt;x&gt;<hr><hr>0<hr>False<hr><i><hr><b>", result
for items in [[], [None, None], iter(())]:
    result = sep.join_non_none(items)
    assert result == "" and type(result) is Sub
assert Markup(",").join([None, "<"]) == "None,&lt;"
assert Markup(",").join_non_none(["&amp;", None, "z"]) == "&amp;amp;,z"
