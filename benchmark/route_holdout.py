"""Paid evaluation with frozen review and pre-dispatch selectors."""
from routing.live import NANO, SONNET, emit
from routing.cases import HELD
from route_compare import strategies

if __name__ == "__main__":
    for i,kind in enumerate(HELD):
        order=[(NANO,"plain"),(SONNET,"schema"),(NANO,"switch"),(SONNET,"plain"),
               (NANO,"schema"),(SONNET,"switch")]
        results=[emit(kind,m,method) for m,method in order[2*i:]+order[:2*i]]
        strategies([kind],results)
