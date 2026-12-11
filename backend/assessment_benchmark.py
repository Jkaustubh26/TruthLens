"""Small human-labelled factual probe, not a representative accuracy dataset.
Actual sources fetched once; cases use a common evidence bundle to isolate assessment.
Run after Ollama qwen3:4b (and optional qwen3:1.7b) are installed.
"""
import json,time
from app.retrieval import discover
from app.url_import import import_article
from app.rank import rank
from app.assessment import local_assess

def main():
    query="Chandrayaan 3 Moon landing"
    start=time.perf_counter()
    evidence,statuses=discover(query)
    url="https://science.nasa.gov/mission/chandrayaan-3/"
    try:
        excerpt=import_article(url)
        evidence.append({"title":"NASA Science — Chandrayaan-3","url":url,"excerpt":excerpt,"provider":"User URL","kind":"article body","date":None})
    except Exception as exc: statuses.append({"provider":"NASA candidate","state":"unavailable","error":type(exc).__name__})
    ranked=rank(query,evidence)
    cases=[
        {"claim":"Chandrayaan-3 landed near the south pole of the Moon on August 23, 2023.","expected":"supported"},
        {"claim":"Chandrayaan-3 landed on the Moon in 2024.","expected":"contradicted"},
        {"claim":"Chandrayaan-3 successfully landed on August 23, 2023, exactly at the lunar south pole.","expected":"mixed"},
        {"claim":"Chandrayaan-3's landing site hosted an undisclosed operational restaurant.","expected":"insufficient","note":"Synthetic out-of-scope claim. Insufficient means supplied evidence cannot establish it."}
    ]
    results=[]
    for case in cases:
        t=time.perf_counter()
        response=local_assess(case["claim"],ranked)
        actual=response[0].verdict if response else "insufficient"
        results.append({**case,"actual":actual,"elapsed_ms":round((time.perf_counter()-t)*1000),"model":response[1] if response else None,"grounding_accepted":bool(response),"citations":len(response[0].citations) if response else 0,"context_findings":len(response[0].context_findings) if response else 0})
    print(json.dumps({"scope":"Four hand-authored probes based on NASA and Wikimedia, not general accuracy.","source":url,"providers":statuses,"article_bodies":sum(e["kind"]=="article body" for e in ranked),"groups":len({e["dependency_group"] for e in ranked if e["kind"]=="article body"}),"results":results,"elapsed_ms":round((time.perf_counter()-start)*1000)},ensure_ascii=False,indent=2))
if __name__=="__main__": main()

