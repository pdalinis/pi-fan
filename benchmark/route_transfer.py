"""Paid transfer test of the frozen cap. Each ordering occurs once."""
from itertools import permutations
from routing.live import emit, NANO, SONNET
from routing.cases import TRANSFER, dataset
from routing.policies import budgeted


def transfer():
    conditions = ((NANO,"schema"),(SONNET,"schema"),(NANO,"budget"))
    for kind, order in zip(TRANSFER,permutations(conditions),strict=True):
        prompt,schema,files,_ = dataset(kind)
        for model,method in order:
            routed = budgeted(prompt,schema,files) if method=="budget" else ()
            emit(kind,model,method,routed=routed)


if __name__=="__main__":
    transfer()
