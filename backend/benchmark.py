import json,time
from app.retrieval import discover
from app.rank import rank
if __name__=="__main__":
    query="Chandrayaan 3 Moon landing"
    start=time.perf_counter()
    items,status=discover(query)
    ranked=rank(query,items)
    print(json.dumps({"query":query,"providers":status,"unique_leads":len(ranked),"elapsed_ms":round((time.perf_counter()-start)*1000),"links":[x["url"] for x in ranked]},ensure_ascii=False,indent=2))

