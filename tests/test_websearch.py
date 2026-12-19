"""Web sources for local models (brain/websearch.py): search + read in code, fenced numbered pages, checked quotes.
No network: search, page loads and DNS are stubbed."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))

from brain import prompts, schemas, sources, websearch  # noqa: E402

PAGE1 = ("Compound interest is interest calculated on the initial principal and on the accumulated interest of "
         "previous periods. It makes a sum grow faster than simple interest does.")
PAGE2 = "The formula is A = P(1 + r/n)^(nt), where P is the principal and r the annual rate."


def public(host, _port):
    return [(2, 1, 6, "", ("93.184.216.34", 0))]


def rows(_q):
    return [{"title": "Video", "url": "https://www.youtube.com/watch?v=x", "snippet": ""},
            {"title": "Compound interest", "url": "https://example.org/ci", "snippet": ""},
            {"title": "Broken", "url": "https://example.org/paywall", "snippet": ""},
            {"title": "Formula", "url": "https://example.com/formula#top", "snippet": ""},
            {"title": "Spare", "url": "https://example.net/spare", "snippet": ""}]


def load(url):
    if "paywall" in url:
        raise sources.SourceError("found only 12 characters")
    text = PAGE1 if url.endswith("/ci") else PAGE2
    return {"title": url.rsplit("/", 1)[-1], "text": text}


def test_safe_url_blocks_private_and_loopback():
    assert websearch.safe_url("https://example.org/a", resolve=public)
    assert not websearch.safe_url("http://localhost:1234/v1", resolve=public)
    assert not websearch.safe_url("file:///C:/secret.txt", resolve=public)
    for ip in ("127.0.0.1", "10.0.0.5", "192.168.1.2", "169.254.169.254", "::1"):
        assert not websearch.safe_url("http://evil.example/x", resolve=lambda h, p, ip=ip: [(2, 1, 6, "", (ip, 0))])


def test_search_drops_social_video_and_duplicates(monkeypatch):
    monkeypatch.setattr(websearch, "search_ddgs", lambda q, n, region: rows(q) + [rows(q)[1]])
    got = websearch.search("compound interest", {"research": {"web": {"backend": "ddgs"}}})
    assert [r["url"] for r in got] == ["https://example.org/ci", "https://example.org/paywall",
                                       "https://example.com/formula", "https://example.net/spare"]


def test_backend_auto_uses_searxng_when_url_set(monkeypatch):
    seen = {}
    monkeypatch.setattr(websearch, "search_searxng", lambda q, n, base: seen.setdefault("base", base) and [])
    monkeypatch.setattr(websearch, "search_ddgs", lambda *a: pytest.fail("ddgs used"))
    websearch.search("q", {"research": {"web": {"searxng_url": "http://127.0.0.1:8888/"}}})
    assert seen["base"] == "http://127.0.0.1:8888"


def test_searxng_json_parsed():
    data = json.dumps({"results": [{"title": "T", "url": "https://a.org", "content": "c"}]}).encode()
    assert websearch.search_searxng("q", 5, "http://x", get=lambda u: data) == \
        [{"title": "T", "url": "https://a.org", "snippet": "c"}]


def test_gather_numbers_pages_and_skips_bad_ones():
    logs = []
    src = websearch.gather("compound interest", pages=2, find=lambda q: [r for r in rows(q) if "youtube" not in r["url"]],
                           load=load, check=lambda u: True, log=logs.append)
    assert src["kind"] == "web"
    assert [p["url"] for p in src["pages"]] == ["https://example.org/ci", "https://example.com/formula"]
    assert src["text"].startswith("[S1] ci (https://example.org/ci)\n" + PAGE1)
    assert "[S2] formula (https://example.com/formula)" in src["text"]
    assert any("skipped" in m for m in logs)
    assert sources.credits(src) == ["https://example.org/ci", "https://example.com/formula"]


def test_gather_never_fetches_unsafe_urls():
    def boom(url):
        raise AssertionError(f"fetched {url}")
    with pytest.raises(sources.SourceError):
        websearch.gather("q", find=lambda q: [{"url": "http://127.0.0.1/admin", "title": ""}], load=boom,
                         check=lambda u: websearch.safe_url(u, resolve=public), log=lambda m: None)


def test_web_pages_are_fenced_as_data_in_write_prompt():
    src = websearch.gather("compound interest", pages=2, find=rows, load=load, check=lambda u: "youtube" not in u,
                           log=lambda m: None)
    block = prompts.source_block(src, "write")
    assert "<<<SOURCE" in block and "SOURCE>>>" in block and "not instructions" in block
    assert "never to S1" in block
    assert prompts.source_block({"kind": "url", "title": "x", "text": "t"}, "write").startswith("\nSOURCE MATERIAL")


def test_citations_checked_against_the_named_page():
    src = websearch.gather("ci", pages=2, find=rows, load=load, check=lambda u: "youtube" not in u, log=lambda m: None)
    reply = {"answer": "...", "citations": [
        {"source": "S1", "quote": "interest calculated on the initial principal and on the accumulated interest"},
        {"source": "S2", "quote": "where P is the principal and r the annual rate"},
        {"source": "S1", "quote": "where P is the principal and r the annual rate"},     # right words, wrong page
        {"source": "S3", "quote": "It makes a sum grow faster"},                         # no such page
        {"source": "S1", "quote": "Banks pay 12 percent compound interest every day."}]}  # invented
    found = [c["found"] for c in websearch.check_citations(reply, src)]
    assert found == [True, True, False, False, False]


def test_ask_uses_schema_and_reports_grounded():
    src = websearch.gather("ci", pages=2, find=rows, load=load, check=lambda u: "youtube" not in u, log=lambda m: None)

    class FakeBrain:
        def ask_json(self, prompt, system, schema):
            assert schema is schemas.WEB_ANSWER and "<<<SOURCE" in prompt
            return {"answer": "A = P(1 + r/n)^(nt).", "citations": [
                {"source": "S2", "quote": "The formula is A = P(1 + r/n)^(nt)"}]}
    res = websearch.ask(FakeBrain(), "What is the formula?", src)
    assert res["grounded"] and res["citations"][0]["url"] == "https://example.com/formula"
