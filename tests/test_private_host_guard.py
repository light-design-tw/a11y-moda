"""A scanned page must not be able to steer the scanner at private hosts.

Checking only the first and the final URL leaves every intermediate redirect
hop unguarded: by the time the final URL is known, the request to the private
host has already gone out. And in a rendered scan the browser loads whatever
subresources the page names. Both are guarded per request.

What gets refused is reported, because a stylesheet that never loaded changes
what the rules measure. "Not loaded" must not read as "no problem".
"""
from __future__ import annotations

import httpx
import pytest

from a11y_moda._security import (
    UnsafeURLError,
    collect_blocked_requests,
    guard_browser_context,
    httpx_guard_hooks,
)
from a11y_moda.models import PageReport
from a11y_moda.scanner import _note_blocked_requests

_PUBLIC = "http://93.184.216.34/"          # IP literal: no DNS lookup in tests
_PRIVATE = "http://127.0.0.1:9200/_cluster/state"


@pytest.fixture(autouse=True)
def _guards_on(monkeypatch):
    monkeypatch.delenv("A11Y_ALLOW_PRIVATE_HOSTS", raising=False)
    monkeypatch.delenv("A11Y_ALLOW_FILE", raising=False)


def _redirecting_client(sent: list[str]) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(str(request.url))
        if request.url.host == "93.184.216.34":
            return httpx.Response(302, headers={"Location": _PRIVATE})
        return httpx.Response(200, text="internal data")
    return httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=True,
                        event_hooks=httpx_guard_hooks())


class TestRedirectHops:
    def test_private_hop_is_never_sent(self):
        sent: list[str] = []
        with _redirecting_client(sent) as cli, pytest.raises(UnsafeURLError):
            cli.get(_PUBLIC)
        assert sent == [_PUBLIC]

    def test_refused_hop_is_recorded(self):
        with collect_blocked_requests() as blocked, _redirecting_client([]) as cli:
            with pytest.raises(UnsafeURLError):
                cli.get(_PUBLIC)
        assert blocked == [_PRIVATE]

    def test_intranet_scans_are_not_blocked(self, monkeypatch):
        monkeypatch.setenv("A11Y_ALLOW_PRIVATE_HOSTS", "1")
        sent: list[str] = []
        with _redirecting_client(sent) as cli:
            assert cli.get(_PUBLIC).text == "internal data"
        assert sent == [_PUBLIC, _PRIVATE]


class _Route:
    def __init__(self, url: str):
        self.request = type("Req", (), {"url": url})()
        self.outcome = ""

    def continue_(self):
        self.outcome = "continued"

    def abort(self, reason: str):
        self.outcome = f"aborted:{reason}"


class _Context:
    def route(self, pattern, handler):
        self.pattern, self.handler = pattern, handler


class TestBrowserRequests:
    def _guarded(self):
        ctx = _Context()
        with collect_blocked_requests() as blocked:
            guard_browser_context(ctx)
        return ctx, blocked

    def test_every_request_is_routed(self):
        ctx, _ = self._guarded()
        assert ctx.pattern == "**/*"

    def test_private_subresource_is_aborted_and_recorded(self):
        ctx, blocked = self._guarded()
        route = _Route("http://192.168.1.1/logo.png")
        ctx.handler(route)
        assert route.outcome.startswith("aborted")
        assert blocked == ["http://192.168.1.1/logo.png"]

    def test_public_subresource_continues(self):
        ctx, blocked = self._guarded()
        route = _Route(_PUBLIC + "app.css")
        ctx.handler(route)
        assert route.outcome == "continued"
        assert blocked == []

    def test_sink_bound_at_context_creation(self):
        """Route callbacks fire later, outside the scanner's context."""
        ctx, blocked = self._guarded()
        ctx.handler(_Route("http://localhost:3000/api"))
        assert blocked == ["http://localhost:3000/api"]


class TestReportedAsCaveat:
    def _report(self, blocked):
        report = PageReport(url="https://site.tw/")
        _note_blocked_requests(blocked, report, "https://site.tw/")
        return report

    def test_nothing_blocked_adds_nothing(self):
        assert self._report([]).issues == []

    def test_blocked_requests_are_a_caveat_not_a_failure(self):
        issue = self._report([_PRIVATE]).issues[0]
        assert issue.status == "caveat"
        assert issue.rule_id == "BLOCKED_PRIVATE_REQUESTS"

    def test_message_states_count_and_how_to_allow(self):
        urls = [f"http://10.0.0.{n}/x.js" for n in range(5)]
        issue = self._report(urls).issues[0]
        assert "5" in issue.message
        assert "--allow-private-hosts" in issue.message
        assert urls[0] in issue.snippet and urls[4] not in issue.snippet


def test_blocked_stylesheet_recorded_on_every_page():
    """The stylesheet fetch is cached; the refusal must not be."""
    from a11y_moda.css_utils import _fetch
    for _ in range(2):
        with collect_blocked_requests() as blocked:
            assert _fetch(_PRIVATE) == ""
        assert blocked == [_PRIVATE]
