"""Run bounded retrieval and assessment for each extracted claim."""
from threading import BoundedSemaphore
import time

from .assessment import local_assess
from .claim_extractor import extract
from .legislative_assessment import legislative_seat_assess
from .rank import canonical_url, rank, relevance
from .retrieval import discover
from .url_import import import_article


class InvestigationOrchestrator:
    def __init__(self, repo):
        self.repo = repo
        self.worker = BoundedSemaphore(1)

    def run(self, id, data):
        with self.worker:
            self._run(id, data)

    def _run(self, id, data):
        def save():
            self.repo.save(id, data)

        try:
            data["schema_version"] = 2
            data["stage"] = "extracting"
            save()
            data["claims"], data["extractor"] = extract(data["input"]["text"])
            data["claims"] = list(dict.fromkeys(data["claims"])) or [data["input"]["text"].strip()]
            data["claim_results"] = []
            data["stage"] = "retrieving"
            save()

            items = []
            claim_urls = []
            for index, claim in enumerate(data["claims"]):
                query = f'{claim} {data["input"]["region"]}'.strip()[:220]
                if index == 0:
                    data["query"] = query  # Legacy snapshot field.

                def progress(_name, status):
                    data["providers"].append({**status, "claim_index": index})
                    save()

                found, _ = discover(query, progress, language=data["input"].get("language", ""))
                items.extend(found)
                claim_urls.append({canonical_url(item["url"]) for item in found})

            candidate_urls = set()
            failed_candidate_count = 0
            for url in data["input"].get("candidate_urls", []):
                start = time.perf_counter()
                try:
                    excerpt = import_article(url)
                    items.append({"title": url, "url": url, "excerpt": excerpt,
                                  "provider": "User URL", "date": None, "kind": "article body"})
                    candidate_urls.add(canonical_url(url))
                    status = {"provider": "User URL", "state": "ok", "count": 1}
                except Exception as exc:
                    failed_candidate_count += 1
                    status = {"provider": "User URL", "state": "unavailable",
                              "count": 0, "error": type(exc).__name__}
                status["elapsed_ms"] = round((time.perf_counter() - start) * 1000)
                data["providers"].append(status)
                save()

            data["evidence"] = rank(" ".join(data["claims"]), items)
            data["stage"] = "assessing"
            save()
            context = {k: data["input"][k] for k in ("region", "date", "source", "language") if k in data["input"]}
            for index, claim in enumerate(data["claims"]):
                allowed_urls = claim_urls[index] | candidate_urls
                evidence = [
                    {**item, "relevance": relevance(claim, item)}
                    for item in data["evidence"] if item["canonical_url"] in allowed_urls
                ]
                evidence.sort(key=lambda item: item["relevance"], reverse=True)
                result = {
                    "claim_index": index,
                    "verdict": "insufficient",
                    "explanation": "TruthLens could not determine whether this claim is true or false from the sources it assessed.",
                    "evidence_scores": {item["id"]: item["relevance"] for item in evidence},
                }
                record_result = legislative_seat_assess(claim, evidence)
                model_result = None if record_result else local_assess(claim, evidence, context)
                if record_result:
                    result.update(record_result.model_dump(exclude={"guard_note"}))
                elif model_result:
                    assessment, model = model_result
                    result.update(assessment.model_dump(exclude={"guard_note", "explanation"}), model=model)
                    if assessment.verdict != "insufficient":
                        result["explanation"] = "Provisional local assessment with validated citations."
                    if assessment.guard_note:
                        result["explanation"] += " " + assessment.guard_note
                if result["verdict"] == "insufficient" and failed_candidate_count:
                    result["explanation"] += " One or more supplied pages could not be imported."
                data["claim_results"].append(result)
                if len(data["claims"]) > 1:
                    data["assessment"] = f'Assessed {index + 1} of {len(data["claims"])} claims'
                save()

            if len(data["claim_results"]) == 1:
                result = data["claim_results"][0]
                data.update({key: result[key] for key in ("verdict", "explanation", "model", "citations", "context_findings") if key in result})
                data["assessment"] = ("Could not verify"
                                      if result["verdict"] == "insufficient"
                                      else result["verdict"].capitalize()
                                      if not result.get("model")
                                      else "Provisional: " + result["verdict"].capitalize())
            else:
                data["assessment"] = f'{len(data["claim_results"])} claim assessments'
                data["explanation"] = "Each claim has its own verdict and evidence."
                data["verdict"] = "insufficient"
            data["stage"] = "complete"
            save()
        except Exception:
            previous = self.repo.get(id)
            if previous and previous["stage"] not in {"complete", "failed"}:
                previous.update(stage="failed", verdict="insufficient",
                                assessment="Unresolved — investigation failed",
                                explanation="Investigation stopped before completion.",
                                error_code="investigation_failed")
                self.repo.save(id, previous)
