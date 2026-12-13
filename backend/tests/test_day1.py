from sqlalchemy import select
from sqlalchemy.orm import Session

from app import orchestrator, retrieval
from app.assessment import Assessment, Citation
from app.database import ClaimEvidence, Repository, Verdict
from app.rank import rank


def lead(title, domain, excerpt=""):
    return {"title": title, "url": f"https://{domain}/story", "excerpt": excerpt,
            "provider": "Fixture", "date": None, "kind": "article body"}


def test_republished_passage_groups_different_headlines():
    passage = "The original measurement included a documented correction for unusually high background noise."
    a = lead("Laboratory publishes results", "one.example", passage)
    b = lead("News from the capital", "two.example", passage + " Additional commentary describes an unrelated local festival.")
    ranked = rank("measurement", [a, b])
    assert len({item["dependency_group"] for item in ranked}) == 1
    assert "shared passage" in ranked[0]["dependency_reasons"]


def test_crossref_metadata_is_a_discovery_lead(monkeypatch):
    monkeypatch.setattr(retrieval, "read", lambda *_: b'{"message":{"items":[{"DOI":"10.1234/Demo","title":["Fixture study"],"published":{"date-parts":[[2020,3]]},"abstract":"<jats:p>Study &amp; results</jats:p>"}]}}')
    result, = retrieval.crossref(None, "fixture")
    assert result["url"] == "https://doi.org/10.1234/demo"
    assert result["excerpt"] == "Study & results"
    assert result["kind"] == "scholarly lead"
    assert result["date"] == "2020-03"


def test_multi_claim_results_preserve_scope_and_persist(tmp_path, monkeypatch):
    claims = ["Lunar mission landed.", "River level declined."]
    monkeypatch.setattr(orchestrator, "extract", lambda _: (claims, "fixture"))
    repo = Repository(tmp_path / "history.sqlite3")
    repo.initialize()
    queries = []

    def discover(query, progress, *, language=""):
        index = len(queries)
        queries.append(query)
        progress("Fixture", {"provider": "Fixture", "state": "ok", "count": 2, "elapsed_ms": 1})
        topic = ("Lunar mission", "River level")[index]
        return [lead(topic + suffix, f"{prefix}{index}.example", topic + body)
                for suffix, prefix, body in [
                    (" launch log", "archive", " appears in this first record."),
                    (" survey figures", "survey", " appears in the second record."),
                ]], []

    def assess(claim, evidence, _context):
        assert len(evidence) == 2
        assert all(item["title"].split()[0] == claim.split()[0] for item in evidence)
        if claim == claims[1]:
            return None
        citations = [Citation(evidence_id=item["id"], quote=item["excerpt"]) for item in evidence]
        return Assessment(verdict="supported", explanation="Fixture only", citations=citations), "fixture"

    monkeypatch.setattr(orchestrator, "discover", discover)
    monkeypatch.setattr(orchestrator, "local_assess", assess)
    data = {"id": "multi", "input": {"text": " ".join(claims), "region": ""},
            "stage": "queued", "assessment": "Pending", "providers": []}
    repo.save("multi", data)
    orchestrator.InvestigationOrchestrator(repo).run("multi", data)
    report = repo.get("multi")
    assert report["stage"] == "complete"
    assert queries == claims
    assert [result["verdict"] for result in report["claim_results"]] == ["supported", "insufficient"]
    assert [provider["claim_index"] for provider in report["providers"]] == [0, 1]
    with Session(repo.engine) as session:
        assert len(session.scalars(select(Verdict)).all()) == 2
        assert len(session.scalars(select(ClaimEvidence)).all()) == 4

def test_localized_wiki_editions_and_independence(monkeypatch):
    from app import retrieval
    commands = []
    def response(_client, url, params):
        commands.append(url)
        if params.get("list") == "search":
            return b'{"query":{"search":[{"title":"Sample","pageid":42,"snippet":"source text"}]}}'
        return b'{"query":{"pages":{}}}'
    monkeypatch.setattr(retrieval, "read", response)
    providers = retrieval.localized_wikis("चंद्रयान", "")
    results = [item for provider in providers for item in provider.search(None, "चंद्रयान")]
    assert {item["url"] for item in results} == {
        "https://hi.wikipedia.org/?curid=42", "https://mr.wikipedia.org/?curid=42"}
    assert len({item["dependency_group"] for item in rank("चंद्रयान", results)}) == 1
    assert len(retrieval.localized_wikis("चंद्रयान", "mr-IN")) == 1
    assert retrieval.localized_wikis("चंद्रयान", "en") == []
    assert retrieval.localized_wikis("चंद्रयान", "attacker.example") == []
