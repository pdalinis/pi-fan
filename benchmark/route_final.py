"""Paid new tasks for the two frozen routing rules and structured fallback. Run from repo root."""
from routing.live import emit, NANO, SONNET
from routing.cases import FINAL,dataset
from routing.policies import budgeted,route
from route_guidance import CHECK,treatment


def final():
    methods = ["schema","mixed","switch","check","budget"]
    for i,kind in enumerate(FINAL):
        prompt,schema,files,_ = dataset(kind)
        for method in methods[i:]+methods[:i]:
            if method=="switch":
                for model in ((NANO,SONNET) if i%2 else (SONNET,NANO)):
                    emit(kind,model,method)
            elif method=="schema":
                for model in ((SONNET,NANO) if i%2 else (NANO,SONNET)):
                    emit(kind,model,method)
            elif method=="check":
                emit(kind,NANO,method,transform=treatment(CHECK))
            else:
                names = budgeted(prompt,schema,files) if method=="budget" else [
                    name for name,body in files.items() if route(prompt,schema,body)]
                emit(kind,NANO,method,routed=names)


if __name__=="__main__":
    final()
