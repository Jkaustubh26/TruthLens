from typing import Literal
Stage=Literal["queued","extracting","retrieving","assessing","complete","failed"]
TERMINAL={"complete","failed"}
TRANSITIONS={
    "queued":{"extracting","failed"},
    "extracting":{"retrieving","failed"},
    "retrieving":{"assessing","failed"},
    "assessing":{"complete","failed"},
    "complete":set(),
    "failed":set(),
}
def require_transition(previous,new):
    if previous is None:
        if new!="queued": raise ValueError("New job must be queued")
    elif previous==new:
        if previous in TERMINAL: raise ValueError("Terminal state cannot be updated")
    elif new not in TRANSITIONS.get(previous,set()):
        raise ValueError(f"Invalid investigation transition {previous} -> {new}")

