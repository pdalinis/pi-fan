"""Paid follow-up on the naming convention in the walking route task."""
from routing.live import emit, NANO, SONNET
from routing.cases import dataset
from routing.policies import budgeted


if __name__ == "__main__":
    prompt,schema,files,_ = dataset("clarified")
    emit("clarified",NANO,"schema")
    emit("clarified",NANO,"budget",routed=budgeted(prompt,schema,files))
    emit("clarified",SONNET,"schema")
