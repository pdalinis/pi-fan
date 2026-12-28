"""Read-only declaration checks for small Python examples and literal CLI options.

Inputs are strings. No imports from the target project, shell or example execution.
A match covers call shape or option spelling only.
"""
import ast
import inspect
import shlex


def signature(fn, bound):
    a = fn.args
    P = inspect.Parameter
    params = []
    positional = a.posonlyargs + a.args
    required = len(positional) - len(a.defaults)
    for i, arg in enumerate(positional):
        if bound and i == 0:
            continue
        kind = P.POSITIONAL_ONLY if i < len(a.posonlyargs) else P.POSITIONAL_OR_KEYWORD
        params.append(P(arg.arg, kind, default=P.empty if i < required else None))
    if a.vararg:
        params.append(P(a.vararg.arg, P.VAR_POSITIONAL))
    for arg, default in zip(a.kwonlyargs, a.kw_defaults):
        params.append(P(arg.arg, P.KEYWORD_ONLY, default=P.empty if default is None else None))
    if a.kwarg:
        params.append(P(a.kwarg.arg, P.VAR_KEYWORD))
    return inspect.Signature(params)


def result(status, reason):
    return {"status":status, "reason":reason}


class Index:
    def __init__(self, sources):
        self.trees = {name:ast.parse(text) for name,text in sources.items()}
        self.symbols = {}
        self.aliases = {}
        for module, tree in self.trees.items():
            for node in tree.body:
                if isinstance(node,(ast.FunctionDef,ast.ClassDef)):
                    self.symbols[module+"."+node.name] = node
                elif isinstance(node,ast.ImportFrom) and node.level <= 1 and node.module:
                    target = (module+"." if node.level else "")+node.module
                    for alias in node.names:
                        self.aliases[module+"."+(alias.asname or alias.name)] = target+"."+alias.name

    def check_python(self, text):
        try:
            statements = ast.parse(text).body
        except SyntaxError:
            return result("unsupported","incomplete Python example")
        names = {}
        instances = {}
        checked = 0
        for line in statements:
            if isinstance(line,ast.Import):
                for alias in line.names:
                    names[alias.asname or alias.name] = alias.name
                continue
            if isinstance(line,ast.ImportFrom) and line.module and not line.level:
                for alias in line.names:
                    names[alias.asname or alias.name] = line.module+"."+alias.name
                continue
            if not isinstance(line,(ast.Assign,ast.Expr)) or not isinstance(line.value,ast.Call):
                return result("unsupported","only direct calls and imports")
            call = line.value
            if any(isinstance(a,ast.Starred) for a in call.args) or any(k.arg is None for k in call.keywords):
                return result("unsupported","argument unpacking")
            if any(isinstance(n,ast.Call) and n is not call for n in ast.walk(call)):
                return result("unsupported","nested call")
            target = ast.unparse(call.func)
            root, dot, attr = target.partition(".")
            bound = root in instances and bool(dot)
            if bound:
                cls = instances[root]
                fn = next((x for x in cls.body if isinstance(x,ast.FunctionDef) and x.name==attr),None)
                if fn is None:
                    return result("unsupported","unresolved or inherited member "+target)
            else:
                path = names.get(root,root)+dot+attr
                fn = self.symbols.get(self.aliases.get(path,path))
                if fn is None:
                    return result("unsupported","unresolved callable "+target)
            cls = fn if isinstance(fn,ast.ClassDef) else None
            if cls:
                fn = next((x for x in cls.body if isinstance(x,ast.FunctionDef) and x.name=="__init__"),None)
                bound = True
            if not fn or fn.decorator_list:
                return result("unsupported","dynamic signature "+target)
            sig = signature(fn,bound)
            kwargs = {k.arg:None for k in call.keywords}
            try:
                sig.bind(*([None]*len(call.args)),**kwargs)
            except TypeError as error:
                return result("issue",target+" "+str(error))
            if len(kwargs)!=len(call.keywords):
                return result("issue",target+" repeated keyword")
            if fn.args.kwarg and any(k not in sig.parameters for k in kwargs):
                return result("unsupported","forwarded keyword")
            if isinstance(line,ast.Assign):
                if len(line.targets)!=1 or not isinstance(line.targets[0],ast.Name):
                    return result("unsupported","complex assignment")
                name = line.targets[0].id
                instances.pop(name,None)
                names.pop(name,None)
                if cls:
                    instances[name]=cls
            checked+=1
        return result("match","call signatures") if checked else result("unsupported","no calls")

    def partial_calls(self,text):
        """Isolate imported calls in a larger example. Do not infer runtime values."""
        try:
            tree=ast.parse(text)
        except SyntaxError:
            return []
        imports=[]
        roots=set()
        calls=[]
        for statement in tree.body:
            if isinstance(statement,(ast.Import,ast.ImportFrom)):
                imports.append(ast.unparse(statement))
                roots.update(a.asname or a.name.split(".")[0] for a in statement.names)
                continue
            # Shadowed imports and assignments in nested scopes need data flow.
            roots.difference_update(n.id for n in ast.walk(statement)
                                    if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Store))
            if isinstance(statement,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):
                roots.discard(statement.name)
                continue
            for call in ast.walk(statement):
                if not isinstance(call,ast.Call):
                    continue
                name=ast.unparse(call.func)
                if name.split(".")[0] not in roots or any(isinstance(a,ast.Starred) for a in call.args):
                    continue
                if any(k.arg is None for k in call.keywords):
                    continue
                args=["None"]*len(call.args)+[k.arg+"=None" for k in call.keywords]
                probe="\n".join(imports+[name+"("+",".join(args)+")"])
                check=self.check_python(probe)
                if check["status"]!="unsupported":
                    calls.append(dict(call=name,**check))
        return calls

    def check_cli(self, text, module, command):
        try:
            argv = shlex.split(text)
        except ValueError:
            return result("unsupported","shell syntax")
        prefix = command.split()
        if argv[:len(prefix)]!=prefix or any(t in argv for t in ("|","&&",";","--")):
            return result("unsupported","command or argument boundary")
        tree=self.trees[module]
        if len(prefix)==2:
            # Simple Click subcommand with its own literal option decorators.
            sub = next((f for f in tree.body if isinstance(f,ast.FunctionDef) and f.name==prefix[1]),None)
            if not sub or not any(isinstance(d,ast.Call) and ast.unparse(d.func).endswith(".command")
                                  for d in sub.decorator_list):
                return result("unsupported","unresolved subcommand")
            nodes=sub.decorator_list
        else:
            nodes=ast.walk(tree)
        options={"--help":None}
        for node in nodes:
            if not isinstance(node,ast.Call) or not isinstance(node.func,ast.Attribute):
                continue
            if node.func.attr not in (("option",) if len(prefix)==2 else ("add_option","add_argument")):
                continue
            choices=None
            for kw in node.keywords:
                if kw.arg=="choices":
                    choice=kw.value
                elif kw.arg=="type" and isinstance(kw.value,ast.Call) and ast.unparse(kw.value.func)=="click.Choice" and kw.value.args:
                    choice=kw.value.args[0]
                else:
                    continue
                if isinstance(choice,(ast.List,ast.Tuple)) and all(isinstance(e,ast.Constant) for e in choice.elts):
                    choices={str(e.value) for e in choice.elts}
            for arg in node.args:
                if not isinstance(arg,ast.Constant) or not isinstance(arg.value,str):
                    return result("unsupported","computed option names")
                if arg.value.startswith("--"):
                    options[arg.value]=choices
        flags=[t for t in argv[len(prefix):] if t.startswith("--")]
        if not flags or len(options)==1:
            return result("unsupported","no long options to compare")
        for token in flags:
            name,eq,value=token.partition("=")
            if name not in options:
                if any(k.startswith(name) for k in options):
                    return result("unsupported","possible option abbreviation")
                return result("issue","undeclared option "+name)
            if eq and options[name] and value not in options[name]:
                return result("issue","invalid choice "+token)
        return result("match","long option names and explicit literal choices")
