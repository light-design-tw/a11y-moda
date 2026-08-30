"""GN1240100E / GN1240102E — top-of-page link to the content area.

Both codes ask for a *link* to the content area. Two real-world shapes broke
the original implementations and are pinned here:

  * the href is an absolute URL plus fragment, and its scheme drifts (an http
    skip link on an https page), so `startswith("#")` misses it;
  * the content anchor is marked with accesskey="C" rather than id="main",
    which is the convention MODA's own guidance uses.

Both shapes satisfy the codes, so flagging them is a false positive — the
costly kind, because it sends someone to "fix" markup that is already correct.
"""
from __future__ import annotations

import pytest
from bs4 import BeautifulSoup

from a11y_moda.models import Level, PageReport
from a11y_moda.rules import all_rules
from a11y_moda.rules.base import RuleContext

_RULES = {r.meta.rule_id: r for r in all_rules(Level.AAA)}
_GOV_ANCHOR = '<a accesskey="C" class="acc-key" id="accesskey-c" title="中央內容區塊">:::</a>'

PASSING = [
    # (label, page url, body)
    ("absolute http href on an https page",
     "https://site.gov.tw/",
     f'<a href="http://site.gov.tw/#accesskey-c" class="sr-only">跳到主要內容區塊</a>'
     f'<div>header</div>{_GOV_ANCHOR}<div>內容</div>'),
    ("bare fragment",
     "https://site.gov.tw/",
     f'<a href="#accesskey-c">跳到主要內容區塊</a>{_GOV_ANCHOR}'),
    ("query string preserved on a sub page",
     "https://site.gov.tw/PageFront?fid=37",
     f'<a href="/PageFront?fid=37#accesskey-c">跳到主要內容區塊</a>{_GOV_ANCHOR}'),
    ("conventional #main + <main>",
     "https://site.tw/",
     '<a href="#main">Skip to content</a><main id="main">c</main>'),
    ("legacy <a name> target",
     "https://site.tw/",
     '<a href="#content">Skip</a><a name="content"></a><div>c</div>'),
]

FAILING = [
    ("no skip link at all", "https://site.tw/", '<div>header</div><main id="main">c</main>'),
    ("empty page", "https://site.tw/", "<div>hi</div>"),
    ("fragment points at another site", "https://site.tw/",
     f'<a href="https://other.tw/#accesskey-c">跳</a>{_GOV_ANCHOR}'),
    ("only links to the top region (accesskey=U)", "https://site.tw/",
     '<a href="#accesskey-u">上方區塊</a><a accesskey="U" id="accesskey-u">:::</a>'),
    ("skip link hard-coded to a different page", "https://site.gov.tw/PageDoc",
     f'<a href="http://site.gov.tw/PageDoc/Detail#accesskey-c">跳到主要內容區塊</a>{_GOV_ANCHOR}'),
]


def _run(rule_id: str, url: str, body: str) -> list[str]:
    html = f"<!doctype html><html lang='zh-Hant'><body>{body}</body></html>"
    report = PageReport(url=url)
    _RULES[rule_id].check(BeautifulSoup(html, "html.parser"), report, html=html, url=url,
                          ctx=RuleContext())
    return [i.message for i in report.issues]


@pytest.mark.parametrize("rule_id", ["GN1240100E", "GN1240102E"])
@pytest.mark.parametrize("label,url,body", PASSING, ids=[c[0] for c in PASSING])
def test_satisfied_pages_are_not_flagged(rule_id, label, url, body):
    assert _run(rule_id, url, body) == [], f"{rule_id} false positive on {label}"


@pytest.mark.parametrize("rule_id", ["GN1240100E", "GN1240102E"])
@pytest.mark.parametrize("label,url,body", FAILING, ids=[c[0] for c in FAILING])
def test_unsatisfied_pages_are_flagged(rule_id, label, url, body):
    assert _run(rule_id, url, body), f"{rule_id} missed {label}"


def test_offsite_skip_link_says_where_it_goes():
    """A hard-coded template link is a different defect from a missing one."""
    msgs = _run("GN1240100E", "https://site.gov.tw/PageDoc",
                f'<a href="http://site.gov.tw/PageDoc/Detail#accesskey-c">跳到主要內容區塊</a>{_GOV_ANCHOR}')
    assert msgs and "/PageDoc/Detail" in msgs[0], msgs


def test_multi_valued_attributes_do_not_crash():
    """BeautifulSoup returns a list for some attributes; .strip() would raise."""
    body = ('<a href="#accesskey-c" class="sr-only sr-only-focusable" rel="nofollow noopener">跳</a>'
            f'{_GOV_ANCHOR}')
    assert _run("GN1240102E", "https://site.gov.tw/", body) == []
