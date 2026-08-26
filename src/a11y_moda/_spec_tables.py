"""Which implemented codes each MODA specification version publishes.

`RuleMeta.spec` already says whether a code is current, retired or local. The
one thing it cannot express is "current, and *new* in 115.11" — that needs the
110.07 table, which is reference material and does not ship with the package.

So the set is baked in here, generated 2026-08-26 by diffing the two published
tables against the registry. `test_new_in_115_matches_the_tables` regenerates
and compares whenever the tables are present, so this list cannot drift
unnoticed when rules are added.
"""
from __future__ import annotations

# Implemented codes that 115.11 publishes and 110.07 did not. Reports use this
# to say what appears on 2026-11-30 that does not count today.
_NEW_IN_115 = frozenset({
    "CS2250800E",
    "CS3241200E",
    "CS3241300E",
    "CS3241301E",
    "FA1130114E",
    "FA1130204E",
    "FA1210102E",
    "FA1220102E",
    "FA2240701E",
    "FA2241100E",
    "FA2330801E",
    "GN2141009E",
    "GN3241302E",
    "HM1130104C",
    "HM1130105C",
    "HM2330800E",
})


def codes_only_in_115() -> frozenset[str]:
    return _NEW_IN_115
