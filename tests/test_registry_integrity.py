"""Registry integrity guards.

Auto-discovery (`pkgutil.iter_modules` over `codes/*/`) makes adding a rule as
cheap as dropping a file in a folder — and makes losing one completely silent.
A rule file whose import fails is, to the scanner, indistinguishable from a
file that was never written: no warning, no red text, the scan just runs with
one rule fewer.

These three tests turn that silence into a failing build.
"""
from __future__ import annotations

import pathlib

from a11y_moda.lint.base import all_lint_rules
from a11y_moda.models import Level
from a11y_moda.rules import all_rules

_SRC = pathlib.Path(__file__).resolve().parents[1] / "src" / "a11y_moda"


def _stems(pkg_dir: pathlib.Path) -> set[str]:
    return {p.stem for p in pkg_dir.rglob("*.py") if p.name != "__init__.py"}


def test_every_rule_file_is_registered():
    """A rule file that fails to import disappears without a trace.

    Compare what is on disk against what the registry actually loaded. Any
    difference means a file was skipped (import error, missing @register, or a
    class that never subclassed Rule).
    """
    for label, code_dir, loaded in (
        ("scan", _SRC / "rules" / "codes", {r.meta.rule_id for r in all_rules(Level.AAA)}),
        ("lint", _SRC / "lint" / "codes", {r.meta.rule_id for r in all_lint_rules(Level.AAA)}),
    ):
        on_disk = _stems(code_dir)
        missing = on_disk - loaded
        phantom = loaded - on_disk
        assert not missing, (
            f"{label}: {len(missing)} rule file(s) on disk but NOT registered "
            f"— import error or missing @register? {sorted(missing)}"
        )
        assert not phantom, (
            f"{label}: {len(phantom)} rule(s) registered with no matching file "
            f"— stale bytecode or rule_id/filename mismatch? {sorted(phantom)}"
        )


def test_filename_matches_rule_id():
    """The filename IS the rule id. A rename that touches only one of the two
    leaves the registry serving an id nobody can grep for."""
    import re

    bad: list[str] = []
    for code_dir in (_SRC / "rules" / "codes", _SRC / "lint" / "codes"):
        for path in code_dir.rglob("*.py"):
            if path.name == "__init__.py":
                continue
            m = re.search(r'rule_id\s*=\s*"([^"]+)"', path.read_text(encoding="utf-8"))
            declared = m.group(1) if m else None
            if declared != path.stem:
                bad.append(f"{path.name} declares rule_id={declared!r}")
    assert not bad, "filename / rule_id mismatch:\n  " + "\n  ".join(bad)


def test_lint_rules_are_a_subset_of_scan_rules():
    """lint must never introduce a rule id that scan does not have.

    Two stages reporting different id sets for the same source would make the
    numbers un-reconcilable downstream (self-assessment form, report, CI gate).
    """
    scan_ids = {r.meta.rule_id for r in all_rules(Level.AAA)}
    lint_ids = {r.meta.rule_id for r in all_lint_rules(Level.AAA)}
    orphans = lint_ids - scan_ids
    assert not orphans, (
        f"{len(orphans)} lint rule(s) have no scan counterpart: {sorted(orphans)}"
    )


def test_advertised_rule_count_matches_registry():
    """Docs that quote a total rule count must not drift from the registry.

    The shipped agent integration files exist to stop an agent from answering
    from memory. When their own numbers go stale they teach the agent a wrong
    fact — which is the exact failure they were written to prevent.

    Caught in the wild 2026-08-26: SKILL.md advertised 129 rules and
    AI_INTEGRATION.md advertised 129 while the registry held 146.
    """
    import re

    live = len(all_rules(Level.AAA))
    root = _SRC.parents[1]
    targets = [
        _SRC / "_examples" / "claude-code-skill" / "SKILL.md",
        _SRC / "cli.py",
        root / "docs" / "AI_INTEGRATION.md",
        root / "README.md",
        root / "README.en.md",
    ]
    # Only phrasings that claim a TOTAL. "50 rules" (lint subset) and
    # "14 條規則" (a per-topic count) must not be swept up.
    patterns = [
        r"(\d+)\s+MODA rules",
        r"all (\d+) rules",
        r"共 (\d+) 條規則",
        r"(\d+) 條規則全可查",
    ]
    stale: list[str] = []
    for path in targets:
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        for pat in patterns:
            for m in re.finditer(pat, text):
                if int(m.group(1)) != live:
                    line = text[: m.start()].count("\n") + 1
                    stale.append(f"{path.name}:{line} says {m.group(1)}, registry has {live}")
    assert not stale, "advertised rule count is stale:\n  " + "\n  ".join(stale)


def test_version_matches_pyproject():
    """__version__ / User-Agent must track pyproject, not a hand-typed literal.

    Caught 2026-08-26: __init__.py hard-coded "0.1.0" and nobody bumped it, so
    every scan announced `a11y-moda/0.1.0` in its User-Agent while the package
    was already 0.5.0. Site owners reading their logs got the wrong version.
    """
    import tomllib

    import a11y_moda

    pyproject = _SRC.parents[1] / "pyproject.toml"
    if not pyproject.exists():  # installed from a wheel; nothing to compare
        return
    declared = tomllib.loads(pyproject.read_text(encoding="utf-8"))["project"]["version"]
    assert a11y_moda.__version__ == declared, (
        f"__version__ is {a11y_moda.__version__!r} but pyproject declares {declared!r}. "
        "Editable installs freeze dist metadata — re-run "
        "`pip install -e . --no-deps --force-reinstall` after a version bump."
    )
    assert declared in a11y_moda.USER_AGENT, f"User-Agent is stale: {a11y_moda.USER_AGENT}"


def test_legacy_tls_drops_x509_strict():
    """--legacy-tls must relax cert *encoding* strictness, not just the handshake.

    Python 3.13 enables VERIFY_X509_STRICT by default. A CA certificate with no
    Subject Key Identifier — common in older gov / enterprise PKI — then fails
    with a bare "certificate verify failed". Before 2026-08-26 the legacy
    context relaxed TLS version, ciphers and renegotiation but inherited the
    strict flag, so --legacy-tls could not reach the infrastructure it exists
    for. The chain and hostname are still verified.
    """
    import ssl

    from a11y_moda._ssl import legacy_ssl_context

    strict = getattr(ssl, "VERIFY_X509_STRICT", 0)
    if not strict:  # Python < 3.13
        return
    ctx = legacy_ssl_context()
    assert not (ctx.verify_flags & strict), "legacy context still carries VERIFY_X509_STRICT"
    assert ctx.verify_mode == ssl.CERT_REQUIRED, "legacy context must still verify certs"
    assert ctx.check_hostname is True, "legacy context must still check hostname"


def test_rule_ids_exist_in_the_115_11_code_table():
    """Every rule id must be a real 115.11 code, or a declared local extension.

    Caught 2026-08-26: `HM1130103C_1` was not a code at all — it held the
    <optgroup> check while the real HM1130103C held <fieldset>/<legend>, which
    115.11 numbers HM1130105C. Citing an invented id in a report is worse than
    missing the finding: it cannot be reconciled against the specification.
    """
    import json

    table_path = _SRC.parents[2] / "docs" / "eval-codes-115.json"
    if not table_path.exists():  # table lives outside the packaged tree
        return
    table = {x["code"] for x in json.loads(table_path.read_text(encoding="utf-8"))}

    # Local extensions and codes 115.11 retired but we still surface. Each entry
    # is a deliberate decision, not an oversight — keep this list short.
    ALLOWED_EXTRA = {
        "CS1110113E_V", "GN2140304E",              # our own visual-judgement variants
        "H309204", "MT309203",                     # MODA-Taiwan AAA audit items
        "XX3141099C", "XX3141099E",                # format-description codes, no SC
        "CS2141005E", "GN1210101E", "GN1240301E",  # present in 110.07, retired in 115.11
        "GN3120600", "HM1110108E", "HM1130108E",
    }
    unknown = {r.meta.rule_id for r in all_rules(Level.AAA)} - table - ALLOWED_EXTRA
    assert not unknown, (
        f"{len(unknown)} rule id(s) are neither a 115.11 code nor a declared "
        f"extension: {sorted(unknown)}"
    )


def test_new_in_115_matches_the_tables():
    """The baked-in "new in 115.11" set must match a fresh diff of the tables.

    Reports use it to tell users which findings only start counting on
    2026-11-30. A rule added later would silently miss that column.
    """
    import json

    from a11y_moda._spec_tables import codes_only_in_115

    docs = _SRC.parents[2] / "docs"
    old_p, new_p = docs / "eval-codes.json", docs / "eval-codes-115.json"
    if not (old_p.exists() and new_p.exists()):  # tables are reference material
        return
    old = {x["code"] for x in json.loads(old_p.read_text(encoding="utf-8"))}
    new = {x["code"] for x in json.loads(new_p.read_text(encoding="utf-8"))}
    mine = {r.meta.rule_id for r in all_rules(Level.AAA)}
    expected = (mine & new) - old
    assert codes_only_in_115() == expected, (
        "_spec_tables._NEW_IN_115 is stale.\n"
        f"  missing: {sorted(expected - codes_only_in_115())}\n"
        f"  extra:   {sorted(codes_only_in_115() - expected)}"
    )
