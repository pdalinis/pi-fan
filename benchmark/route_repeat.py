"""Two additional rotations on the final set, plus serial controls on nested outputs."""
from routing.live import emit, NANO, SONNET
from routing.cases import FINAL,dataset
from routing.policies import budgeted
from route_guidance import CHECK,treatment


def repeats():
    methods = [(NANO,"schema"), (SONNET,"schema"), (NANO,"budget"), (NANO,"check")]
    for rep in range(2):
        for i,kind in enumerate(list(FINAL)[::-1] if rep==0 else FINAL):
            prompt,schema,files,_ = dataset(kind)
            n = (i+rep+1) % len(methods)
            for model,method in methods[n:]+methods[:n]:
                routed = budgeted(prompt,schema,files) if method=="budget" else ()
                emit(kind,model,method,routed=routed,transform=treatment(CHECK) if method=="check" else None)
    for model,slots in ((NANO,(1,3)),(SONNET,(3,1))):
        for parallel in slots:
            emit("concert",model,"serial-control",slots=parallel)


if __name__=="__main__":
    repeats()
