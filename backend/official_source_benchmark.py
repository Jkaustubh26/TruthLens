"""Run live assisted claim probes against the actual API using a temporary history."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter, sleep

from fastapi.testclient import TestClient
from app import main
from app.database import Repository
from app.orchestrator import InvestigationOrchestrator

AYODHYA = [
    "https://www.pib.gov.in/PressReleaseIframePage.aspx?PRID=1998553&lang=2&reg=48",
    "https://indianexpress.com/article/india/current-ayodhya-ram-mandir-images-facebook-whatsapp-status-9120722/",
]
LUNAR = [
    "https://www.isro.gov.in/Release_of_Chandrayaan-3_science_data_to_the_Scientific_Community.html",
    "https://science.nasa.gov/mission/chandrayaan-3/",
]
RAIL = [
    "https://www.pib.gov.in/PressReleasePage.aspx?PRID=2257831&lang=1&reg=1",
    "https://www.nhsrcl.in/en/media/press-release/mumbai-ahmedabad-high-speed-rail-advancing-indias-rail-modernisation",
]
TRAFFIC = ["https://mtperp.mahatrafficechallan.gov.in/PublicNotice.htm"]
APOLLO = [
    "https://www.nasa.gov/missions/apollo/apollo-11/apollo-11-mission-overview/",
    "https://airandspace.si.edu/explore/stories/apollo-missions/apollo-11-moon-landing/apollo-11-timeline",
]
DART = [
    "https://www.nasa.gov/missions/dart/nasa-study-asteroids-orbit-shape-changed-after-dart-impact/",
    "https://www.jhuapl.edu/news/news-releases/221011-dart-mission-impact-changed-asteroids-motion-in-space",
]
RAIL_ALTERNATE = [
    RAIL[0],
    "https://www.ahmedabadmirror.com/bullet-train-work-in-maninagar-completed-in-22-days/81912806.html",
]
CASES = [
    ("Ram Mandir", "The Ram Mandir Pran Pratishtha ceremony took place in Ayodhya on January 22, 2024.", AYODHYA, "supported"),
    ("Ram Mandir paraphrase", "Ayodhya held the consecration ceremony for the Ram temple on 22 January 2024.", AYODHYA, "supported"),
    ("Chandrayaan-3", "Chandrayaan-3 soft-landed on the Moon on August 23, 2023.", LUNAR, "supported"),
    ("Chandrayaan wrong year", "Chandrayaan-3 soft-landed on the Moon in August 2024.", LUNAR, "contradicted"),
    ("Chandrayaan exact pole", "Chandrayaan-3 soft-landed exactly at the Moon's south pole on August 23, 2023.", LUNAR, "mixed"),
    ("Bullet train halt", "All construction on the Mumbai-Ahmedabad bullet train project was halted throughout April 2026 due to lack of funding.", RAIL, "contradicted"),
    ("Highway", "The entire Eastern Express Highway in Mumbai was closed to traffic on December 16, 2026.", TRAFFIC, None),
    ("Apollo caption", "Neil Armstrong took his first step on the Moon during Apollo 11 in July 1972.", APOLLO, "contradicted"),
    ("Bullet train alternate", "All construction on the Mumbai-Ahmedabad bullet train project was halted throughout April 2026 due to lack of funding.", RAIL_ALTERNATE, "contradicted"),
    ("DART change", "NASA’s DART impact shortened the orbital period of Dimorphos by about 33 minutes.", DART, "supported"),
    ("DART reversed", "NASA’s DART impact increased the orbital period of Dimorphos by about 33 minutes.", DART, "contradicted"),
    ("Apollo correct", "Neil Armstrong first stepped onto the Moon during Apollo 11 in July 1969.", APOLLO, "supported"),
]

def check(client, case):
    name, claim, urls, expected = case
    start = perf_counter()
    accepted = client.post("/api/v1/investigations", json={"content": claim, "candidate_urls": urls})
    route = "/api/v1/investigations/" + accepted.raise_for_status().json()["id"] + "/report"
    while perf_counter() - start < 180:
        report = client.get(route).raise_for_status().json()
        if report["stage"] in {"complete", "failed"}:
            break
        sleep(1)
    else:
        raise TimeoutError(name)
    leads = {item["id"]: item for item in report["evidence"]}
    citations = []
    for row in report["claim_results"]:
        for cite in row["citations"]:
            lead = leads[cite["evidence_id"]]
            assert cite["quote"] in lead["excerpt"]
            citations.append({"url": lead["url"], "group": lead["dependency_group"], "quote": cite["quote"]})
    return {
        "name": name, "claim": claim, "expected": expected, "stage": report["stage"],
        "verdicts": [row["verdict"] for row in report["claim_results"]],
        "citations": citations, "providers": report["providers"],
        "seconds": round(perf_counter() - start, 1),
    }

def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", action="append", choices=[case[0] for case in CASES])
    names = parser.parse_args().case
    with TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        main.repo = Repository(Path(temp) / "smoke.sqlite3")
        main.orchestrator = InvestigationOrchestrator(main.repo)
        with TestClient(main.app, base_url="http://127.0.0.1:8000") as client:
            for case in CASES:
                if names and case[0] not in names:
                    continue
                result = check(client, case)
                print(json.dumps(result, ensure_ascii=True), flush=True)

if __name__ == "__main__":
    run()
