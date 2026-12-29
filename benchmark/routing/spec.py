def spec(**fields):
    props = {}
    for key, kind in fields.items():
        if isinstance(kind, list):
            props[key] = {"type":["string","null"],"enum":kind+[None]}
        elif kind == "strings":
            props[key] = {"type":"array","items":{"type":"string"}}
        else:
            props[key] = {"type":[kind,"null"]}
    return {"type":"object","required":list(fields),"properties":props,"additionalProperties":False}
