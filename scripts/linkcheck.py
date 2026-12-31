#!/usr/bin/env python3
"""Test whether the links in a lead record open."""
import functools
import json
import socket
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import quote, urlsplit, urlunsplit

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; linkcheck)"}
DEAD_STATUSES = (404, 410)
# Some servers answer HEAD with these and GET with the page.
RETRY_WITH_GET = (404, 405, 501)
# A name that always exists. If it does not resolve either, the fault is ours.
CONTROL_HOST = "example.com"


def _encode(url):
    """IDNA-encode the host name and percent-encode the path and query."""
    parts = urlsplit(url)
    userinfo, at, hostport = parts.netloc.rpartition("@")
    host, colon, port = hostport.partition(":")
    if not host.isascii():
        host = host.encode("idna").decode("ascii")
        parts = parts._replace(netloc=userinfo + at + host + colon + port)
    safe = "!$%&'()*+,/:;=?@[]"
    return urlunsplit(parts._replace(path=quote(parts.path, safe), query=quote(parts.query, safe)))


def _open(url, method, timeout):
    request = urllib.request.Request(url, headers=HEADERS, method=method)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.status, response.geturl()


@functools.lru_cache(maxsize=None)
def _network_up():
    """One control lookup per process."""
    try:
        socket.getaddrinfo(CONTROL_HOST, 443)
    except OSError:
        return False
    return True


def check(url: str, timeout: float = 15) -> dict:
    result = {"url": url, "state": "unknown", "status": None, "final_url": None, "error": None}
    try:
        # urlopen would also open file: and ftp: links.
        if urlsplit(url).scheme.lower() not in ("http", "https"):
            raise ValueError("not an http or https link")
        target = _encode(url)
        try:
            status, final_url = _open(target, "HEAD", timeout)
        except urllib.error.HTTPError as error:
            if error.code not in RETRY_WITH_GET:
                raise
            error.close()
            status, final_url = _open(target, "GET", timeout)
        result.update(status=status, final_url=final_url)
        if 200 <= status < 300:
            result["state"] = "live"
    except urllib.error.HTTPError as error:
        error.close()
        result.update(status=error.code, final_url=error.geturl(), error=str(error))
        if error.code in DEAD_STATUSES:
            result["state"] = "dead"
    except urllib.error.URLError as error:
        result["error"] = str(error.reason)
        # EAI_AGAIN is a temporary failure and says nothing about the link.
        if isinstance(error.reason, socket.gaierror) and error.reason.errno != socket.EAI_AGAIN:
            if _network_up():
                result["state"] = "dead"
            else:
                result["error"] += " (the network looks down)"
    except Exception as error:  # timeout, TLS, broken reply or malformed link
        result["error"] = str(error) or type(error).__name__
    return result


def _items(lead, field):
    value = lead.get(field)
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def _links(lead):
    """Every link in the record, once each, in the order first seen."""
    links = [lead.get("apply_url")]
    links += [s.get("url") for s in _items(lead, "sources")]
    for field in ("criteria", "fit_evidence"):
        links += [item.get("source_url") for item in _items(lead, field)]
    return list(dict.fromkeys(link for link in links if isinstance(link, str) and link.strip()))


def main(argv):
    if len(argv) != 1:
        print("usage: linkcheck.py <lead.json>", file=sys.stderr)
        return 2
    try:
        lead = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
        if not isinstance(lead, dict):
            raise ValueError("not a JSON object")
    except (OSError, ValueError) as error:
        print(f"{argv[0]}: {error}", file=sys.stderr)
        return 2
    results = [check(link) for link in _links(lead)]
    print(json.dumps(results, indent=2))
    primary = {s.get("url") for s in _items(lead, "sources") if s.get("primary") is True and isinstance(s.get("url"), str)}
    return 1 if any(r["state"] == "dead" and r["url"] in primary for r in results) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
