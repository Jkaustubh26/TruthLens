"""User-initiated single-page fetch: public addresses only, pinned connection, no redirects."""
import ipaddress, socket, re
from urllib.parse import urlsplit, urlunsplit
from urllib.robotparser import RobotFileParser
import httpx
import trafilatura
from .retrieval import HEADERS

MAX_BYTES=1_000_000
def resolve_public(url):
    u=urlsplit(url)
    if u.scheme!="https" or not u.hostname or u.username or u.password or u.port not in (None,443) or u.fragment:
        raise ValueError("Use a public HTTPS URL without credentials or fragment")
    host=u.hostname.encode("idna").decode("ascii")
    if not re.fullmatch(r"[A-Za-z0-9.-]+",host) or "." not in host:
        raise ValueError("Invalid public hostname")
    addresses={ipaddress.ip_address(x[4][0]) for x in socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)}
    if not addresses or any(not ip.is_global or ip.is_multicast or ip.is_reserved for ip in addresses):
        raise ValueError("Non-public network destination")
    ip=sorted(addresses,key=lambda x:(x.version,int(x)))[0]
    return u,host,ip

def pinned_read(client,u,host,ip,path,allowed):
    authority=f"[{ip}]" if ip.version==6 else str(ip)
    target=urlunsplit(("https",authority,path,u.query if path==(u.path or "/") else "",""))
    req=client.build_request("GET",target,headers={**HEADERS,"Host":host},extensions={"sni_hostname":host})
    response=client.send(req,stream=True)
    try:
        response.raise_for_status()
        if not any(response.headers.get("content-type","").lower().startswith(t) for t in allowed):
            raise ValueError("Unsupported content type")
        data=bytearray()
        for chunk in response.iter_bytes():
            data.extend(chunk)
            if len(data)>MAX_BYTES: raise ValueError("Page exceeded size limit")
        return bytes(data)
    finally: response.close()

def import_article(url):
    u,host,ip=resolve_public(url)
    with httpx.Client(timeout=httpx.Timeout(8,connect=4),follow_redirects=False,trust_env=False) as client:
        # Conservative: robots unavailable/non-2xx is a refusal, not permission.
        robots=pinned_read(client,u,host,ip,"/robots.txt",("text/plain",))
        parser=RobotFileParser(); parser.parse(robots.decode("utf-8",errors="replace").splitlines())
        if not parser.can_fetch("TruthLens",url): raise ValueError("Robots policy prohibits this fetch")
        raw=pinned_read(client,u,host,ip,u.path or "/",("text/html","application/xhtml+xml"))
    article=trafilatura.extract(raw,include_comments=False,include_tables=False)
    if not article: raise ValueError("No article body extracted")
    return article[:12000]


