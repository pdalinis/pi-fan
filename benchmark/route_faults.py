"""Paid reliability control. Faults are synthetic and excluded from accuracy comparisons."""
from routing.live import NANO, SONNET, emit

if __name__ == "__main__":
    for model, order in ((NANO,("same","switch")), (SONNET,("switch","same"))):
        for method in order:
            emit("kiln", model, method, faults=True)
