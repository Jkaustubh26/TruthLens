"""Bounded single-job orchestration; persist each actual stage and provider result."""
from threading import BoundedSemaphore
import time
from .retrieval import discover
from .rank import rank
from .claim_extractor import extract
from .url_import import import_article
from .assessment import local_assess

class InvestigationOrchestrator:
    def __init__(self,repo):
        self.repo=repo
        self.worker=BoundedSemaphore(1)
    def run(self,id,data):
        with self.worker:
            self._run(id,data)
    def _run(self,id,data):
        def save(): self.repo.save(id,data)
        try:
            data["stage"]="extracting";save()
            data["claims"],data["extractor"]=extract(data["input"]["text"])
            data["stage"]="retrieving";save()
            query=" ".join(data["claims"][:1]+[data["input"]["region"]]).strip()[:220]
            data["query"]=query
            def progress(name,status):
                data["providers"].append(status);save()
            items,_=discover(query,progress)
            for url in data["input"].get("candidate_urls",[]):
                start=time.perf_counter()
                try:
                    excerpt=import_article(url)
                    items.append({"title":url,"url":url,"excerpt":excerpt,"provider":"User URL","date":None,"kind":"article body"})
                    status={"provider":"User URL","state":"ok","count":1}
                except Exception as exc:
                    status={"provider":"User URL","state":"unavailable","count":0,"error":type(exc).__name__}
                status["elapsed_ms"]=round((time.perf_counter()-start)*1000)
                progress("User URL",status)
            data["evidence"]=rank(query,items)
            data["stage"]="assessing";save()
            data["assessment"]="Unresolved — insufficient assessed evidence"
            data["verdict"]="insufficient"
            data["explanation"]="No grounded stance assessment was accepted for the first claim. Retrieved leads are not proof."
            context={k:data["input"][k] for k in ("region","date","source","language") if k in data["input"]}
            model_result=local_assess(data["claims"][0] if data["claims"] else data["input"]["text"],data["evidence"],context)
            if model_result:
                assessment,model=model_result
                data["verdict"]=assessment.verdict
                data["assessment"]="Unresolved — insufficient assessed evidence" if assessment.verdict=="insufficient" else "Provisional: "+assessment.verdict.capitalize()
                data["explanation"]="Provisional local assessment of the first claim; literal citation validation passed. Human review of relevance and stance is required."
                data["citations"]=[c.model_dump() for c in assessment.citations]
                if assessment.guard_note:data["explanation"]+=" "+assessment.guard_note
                data["model"]=model
                data["context_findings"]=[c.model_dump() for c in assessment.context_findings]
            data["stage"]="complete";save()
        except Exception:
            # No fabricated verdict on a failure. Preserve last observed data.
            previous=self.repo.get(id)
            if previous and previous["stage"] not in {"complete","failed"}:
                previous.update(stage="failed",verdict="insufficient",assessment="Unresolved — investigation failed",explanation="Investigation could not complete; no truth verdict was issued.",error_code="investigation_failed")
                self.repo.save(id,previous)

