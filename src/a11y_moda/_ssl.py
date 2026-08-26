"""TLS context helpers.

Python 3.12+ tightened OpenSSL defaults (TLS 1.2 floor, SECLEVEL=2,
no unsafe legacy renegotiation). Some legacy gov / enterprise infra
still ships TLS 1.0 + weak ciphers and fails the default handshake
with `SSLV3_ALERT_HANDSHAKE_FAILURE` or `UNSAFE_LEGACY_RENEGOTIATION_DISABLED`.

This module exposes an opt-in relaxed context so users can scan those
sites without disabling TLS entirely. Triggered via `--legacy-tls`
on `scan` / `site`. Never enabled by default — relaxing TLS is a
security trade-off the user must make explicitly.
"""
from __future__ import annotations
import ssl


def legacy_ssl_context() -> ssl.SSLContext:
    """Relaxed SSL context for legacy infra.

    - Floor: TLS 1.0 (default in 3.12 is 1.2)
    - Ciphers: SECLEVEL=1 (weaker accepted)
    - Allow unsafe legacy server-side renegotiation (some old gov.tw)
    - Drop VERIFY_X509_STRICT (see below)

    The chain is still verified against the trust store and the hostname is
    still checked. This is for handshake- and encoding-incompatible legacy
    servers, NOT for ignoring cert errors.

    On VERIFY_X509_STRICT: Python 3.13 turns it on by default, which enforces
    RFC 5280 details that older certificate tooling routinely omits — a CA
    certificate with no Subject Key Identifier is the common one, and it fails
    the whole chain with a bare "certificate verify failed" that says nothing
    about what is actually wrong. Relaxing the handshake without relaxing this
    left --legacy-tls unable to reach the exact infrastructure it exists for.
    Dropping the flag restores Python 3.12 verification behaviour; it does not
    disable verification.
    """
    ctx = ssl.create_default_context()
    ctx.minimum_version = ssl.TLSVersion.TLSv1
    try:
        ctx.options |= ssl.OP_LEGACY_SERVER_CONNECT
    except AttributeError:
        ctx.options |= 0x4
    try:
        ctx.set_ciphers("DEFAULT@SECLEVEL=1")
    except ssl.SSLError:
        pass
    strict = getattr(ssl, "VERIFY_X509_STRICT", 0)
    if strict:
        ctx.verify_flags &= ~strict
    return ctx


def httpx_verify(legacy_tls: bool):
    """Return value for httpx.Client(verify=...) — strict default or relaxed."""
    return legacy_ssl_context() if legacy_tls else True
