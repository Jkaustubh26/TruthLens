from app.schemas import CreateInvestigation,Snapshot
from app.state import require_transition
import pytest

def test_versioned_create_contract():
    job=CreateInvestigation(content="A factual claim.",context={"region":"India","date":"2023-08-23"})
    assert job.legacy().region=="India"
    with pytest.raises(ValueError): CreateInvestigation(content="ab",input_type="text")
def test_state_machine():
    for pair in [(None,"queued"),("queued","extracting"),("extracting","retrieving"),("retrieving","retrieving"),("retrieving","assessing"),("assessing","complete"),("queued","failed")]:
        require_transition(*pair)
    for pair in [("queued","complete"),("complete","retrieving"),("failed","failed"),(None,"complete")]:
        with pytest.raises(ValueError): require_transition(*pair)

