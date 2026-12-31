import json
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

import linkcheck
from linkcheck import check

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "linkcheck.py"


SEEN = []  # (method, path, User-Agent, Host) of every request


class Handler(BaseHTTPRequestHandler):
    def do_HEAD(self):
        self.record()
        refused = {"/nohead": 405, "/nohead501": 501, "/head404": 404}
        if self.path in refused:
            self.reply(refused[self.path])
        else:
            self.route()

    def do_GET(self):
        self.record()
        self.route()

    def record(self):
        SEEN.append((self.command, self.path, self.headers["User-Agent"], self.headers["Host"]))

    def route(self):
        if self.path == "/moved":
            self.reply(302, {"Location": "/ok"})
            return
        if self.path == "/slow":
            time.sleep(2)
        codes = {"/gone": 404, "/removed": 410, "/forbidden": 403, "/busy": 429, "/error": 500}
        self.reply(codes.get(self.path, 200))

    def reply(self, code, headers=None):
        try:
            self.send_response(code)
            for key, value in (headers or {}).items():
                self.send_header(key, value)
            self.send_header("Content-Length", "0")
            self.end_headers()
        except OSError:
            pass  # the client gave up (the timeout test)

    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def base():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = False  # so server_close() waits for /slow
    thread = threading.Thread(target=server.serve_forever, args=(0.05,))
    thread.start()
    yield "http://127.0.0.1:%d" % server.server_address[1]
    server.shutdown()
    thread.join()
    server.server_close()


def test_live(base):
    assert check(base + "/ok")["state"] == "live"


def test_dead(base):
    assert check(base + "/gone")["state"] == "dead"


def test_forbidden_is_unknown(base):
    assert check(base + "/forbidden")["state"] == "unknown"


def test_rate_limited_is_unknown(base):
    assert check(base + "/busy")["state"] == "unknown"


def test_redirect(base):
    r = check(base + "/moved")
    assert r["state"] == "live" and r["final_url"].endswith("/ok")


def test_head_refused_falls_back(base):
    assert check(base + "/nohead")["state"] == "live"


def test_timeout_is_unknown(base):
    assert check(base + "/slow", timeout=0.5)["state"] == "unknown"


def test_user_agent_is_sent(base):
    SEEN.clear()
    check(base + "/ok")
    assert [seen[2] for seen in SEEN] == ["Mozilla/5.0 (compatible; linkcheck)"]


def test_head_501_falls_back(base):
    assert check(base + "/nohead501")["state"] == "live"


def test_head_404_is_retried_with_get(base):
    r = check(base + "/head404")
    assert r["state"] == "live" and r["status"] == 200


def test_410_is_dead(base):
    r = check(base + "/removed")
    assert r["state"] == "dead" and r["status"] == 410


def test_5xx_is_unknown(base):
    r = check(base + "/error")
    assert r["state"] == "unknown" and r["status"] == 500


@pytest.fixture
def dns(monkeypatch):
    """Fake name lookups. Set a host to an address to resolve it, or to an error code."""
    real = socket.getaddrinfo
    hosts = {linkcheck.CONTROL_HOST: "127.0.0.1"}
    asked = []

    def getaddrinfo(host, port, *args, **kwargs):
        asked.append(host)
        answer = hosts.get(host, socket.EAI_NONAME)
        if isinstance(answer, int):
            raise socket.gaierror(answer, "fake lookup failure")
        return real(answer, port, *args, **kwargs)

    monkeypatch.setattr(socket, "getaddrinfo", getaddrinfo)
    # No proxy, so the name looked up is always the one in the link.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    monkeypatch.setattr(urllib.request, "_opener", opener)
    linkcheck._network_up.cache_clear()
    yield hosts, asked
    linkcheck._network_up.cache_clear()


def test_bad_host_is_dead(dns):
    _, asked = dns
    assert check("http://no-such-host.invalid/")["state"] == "dead"
    assert check("http://other-host.invalid/")["state"] == "dead"
    assert asked.count(linkcheck.CONTROL_HOST) == 1


def test_temporary_dns_error_is_unknown(dns):
    hosts, asked = dns
    hosts["flaky.invalid"] = socket.EAI_AGAIN
    assert check("http://flaky.invalid/")["state"] == "unknown"
    assert asked == ["flaky.invalid"]


def test_dns_error_with_network_down_is_unknown(dns):
    hosts, asked = dns
    hosts[linkcheck.CONTROL_HOST] = socket.EAI_NONAME
    for url in ("http://no-such-host.invalid/", "http://other-host.invalid/"):
        r = check(url)
        assert r["state"] == "unknown" and "network looks down" in r["error"]
    assert asked.count(linkcheck.CONTROL_HOST) == 1


@pytest.mark.parametrize("name", ["пример.test", "žiadosť.test"])
def test_non_ascii_host_is_checked(base, dns, name):
    hosts, asked = dns
    encoded = name.encode("idna").decode("ascii")
    hosts[encoded] = "127.0.0.1"
    port = base.rsplit(":", 1)[1]
    SEEN.clear()
    assert check("http://%s:%s/ok" % (name, port))["state"] == "live"
    assert asked == [encoded]
    assert SEEN[0][3] == "%s:%s" % (encoded, port)


def run_cli(*args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True
    )


@pytest.mark.parametrize("content", [None, "not json", "[1]"])
def test_cli_bad_input_exits_2(tmp_path, content):
    path = tmp_path / "lead.json"
    if content is not None:
        path.write_text(content)
    result = run_cli(path)
    assert result.returncode == 2 and result.stderr and not result.stdout


def test_cli_no_argument_exits_2():
    result = run_cli()
    assert result.returncode == 2 and "usage" in result.stderr


def test_cli_exit(base, tmp_path):
    lead = {
        "apply_url": base + "/apply",
        "sources": [{"url": base + "/gone", "primary": True}],
        "criteria": [{"source_url": base + "/criteria"}, {"source_url": ""}],
        "fit_evidence": [{"source_url": base + "/fit"}, {"source_url": base + "/gone"}],
    }
    path = tmp_path / "lead.json"
    path.write_text(json.dumps(lead))
    result = run_cli(path)
    assert result.returncode == 1
    assert [r["url"] for r in json.loads(result.stdout)] == [base + p for p in ("/apply", "/gone", "/criteria", "/fit")]

    lead["sources"][0]["primary"] = False
    path.write_text(json.dumps(lead))
    assert run_cli(path).returncode == 0


def test_non_ascii_path_is_checked(base):
    assert check(base + "/žiadosť formulár")["state"] == "live"


def test_non_web_link_is_not_opened():
    r = check(Path(__file__).as_uri())
    assert r["state"] == "unknown" and r["status"] is None
