# a11y-moda

> ⚠️ **`--spec` defaults to `115.11` since v0.7.0 (it was `both`).** Specification
> 115.11 has been in force since 2026-11-30, so a default report is judged
> against it only: codes that only 110.07 published are no longer listed, and
> the JSON has no `spec_baselines.baselines["110.07"]` or `switch_impact`.
> **Pass `--spec both` for the 0.6.x behaviour.** Diffing against a baseline
> JSON from an older version will show fewer findings — nothing was fixed.
> See the [CHANGELOG](./CHANGELOG.md).

> ⚠️ **Rule id changes in v0.6.0.** `HM1130103C_1` → `HM1130103C` (`<optgroup>`
> grouping) and `HM1130103C` → `HM1130105C` (`<fieldset>` / `<legend>`, the two
> halves merged). If you filter reports by `rule_id`, **an unchanged filter will
> silently drop these items.** Run `a11y-moda rules list` for current ids.
> See the [CHANGELOG](./CHANGELOG.md).

[![PyPI](https://img.shields.io/pypi/v/a11y-moda)](https://pypi.org/project/a11y-moda/)
[![Python](https://img.shields.io/pypi/pyversions/a11y-moda)](https://pypi.org/project/a11y-moda/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/light-design-tw/a11y-moda/blob/main/LICENSE)

> Python CLI for Taiwan MODA accessibility certification (無障礙標章) — lint + scan + rule lookup · WCAG A / AA / AAA · zh-TW reports · CI / AI friendly

[繁體中文](./README.md) · **English**

> ⚠️ **Unofficial / community tool.** Not affiliated with, endorsed by, or sponsored by Taiwan's Ministry of Digital Affairs (MODA / 數位發展部). Results are for developer convenience and do not replace official MODA review. The official tool is **[Freego](https://accessibility.moda.gov.tw/)**.

## Contents

- [Judgement baseline (the 115.11 changeover)](#judgement-baseline-the-11511-changeover)
- [Why](#why)
- [Install](#install)
- [30-second tour](#30-second-tour)
- [`lint` — source-level static analysis](#lint--source-level-static-analysis-tree-sitter-ast-no-playwright)
- [`rules` / `explain` — query MODA rule knowledge](#rules--explain--query-moda-rule-knowledge)
- [`scan` / `site` — pre-deploy / production scan](#scan--site--pre-deploy--production-scan-rendered-dom)
- [lint vs scan — which one?](#lint-vs-scan--which-one)
- [AI agent integration](#ai-agent-integration)
- [Coverage highlights](#coverage-highlights)
- [Background](#background)
- [License](#license)


### Judgement baseline (115.11 and 110.07)

MODA's *Website Accessibility Specification* 115.11 applies from **2026-11-30**,
replacing 110.07. The two publish different code tables, so "how many did I
fail" depends on the version.

**Reports are judged against 115.11 by default** (since v0.7.0; 0.6.x
reported both):

```
判定基準
  115.11 (from 2026-11-30)   15 fail · 27 info · 6 caveat  (16 codes)
```

For a site that was audited under 110.07 and wants to know why its numbers
moved, `--spec both` puts the two versions side by side and lists what
differs:

```
判定基準
  115.11 (from 2026-11-30)  (primary)   15 fail · 27 info · 6 caveat  (16 codes)
  110.07 (applied to 2026-11-29)        18 fail · 27 info · 6 caveat  (17 codes)

換版影響
  No longer applicable from 2026-11-30: GN1210101E ×3
```

```bash
a11y-moda site <URL>                 # default 115.11: only codes 115.11 publishes
a11y-moda site <URL> --spec both     # both versions, plus what differs
a11y-moda site <URL> --spec 110.07   # previous version; drops what 115.11 added
```

**The rules that run are the same under every value — `--spec` only decides
what the report lists.**

Upgrading from 0.6.x:

- A default report no longer lists the 4 codes 115.11 retired, so the fail
  count can drop. Nothing was fixed.
- `spec_baselines.baselines["110.07"]` and `switch_impact` exist only with
  `--spec both`. By default the first is absent and the second is `null`; a
  script that reads them needs `--spec both`.
- When diffing against a baseline JSON from 0.6.x, use the same `--spec` on
  both sides.

| Category | Rules | Counted toward |
|---|---|---|
| Published by 115.11 | 135 | 115.11; those shared with 110.07 count there too |
| Published by 110.07, retired by 115.11 | 4 | 110.07 only (listed with `--spec both` or `--spec 110.07`) |
| Local audit items (not MODA codes) | 6 | **Neither** — reported separately |

Local items (`H309204`, `MT309203`, …) stay out of the compliance totals on
purpose: mixing them in makes the number impossible to reconcile against the
specification. Every JSON issue carries a `spec` field, and `spec_baselines`
sits alongside `site_summary` (its `view` field names the version the report
was judged against).

## Why

The official tool — [Freego](https://accessibility.moda.gov.tw/) — is a Java GUI without CLI, Docker, or API support. `a11y-moda` is a CLI complement designed for **CI/CD pipelines** and **AI-assisted development**. It implements MODA's published accessibility rule codes (HM / GN / CS / AR / FA / SC / ME) and maps each finding to the corresponding MODA rule ID and WCAG 2.1 / 2.2 success criterion. Since v0.5.0 it aligns with the *Website Accessibility Specification 115.11* (WCAG 2.2).

Three layers, mapped to development workflow stages:

| Command | Stage | Mechanism | Footprint |
|---|---|---|---|
| **`lint`** | Write / CI | Source tree-sitter AST | Pure Python, ~30MB |
| **`rules` / `explain`** | Pre-write / agent lookup | Rule metadata query | Pure Python, ~30MB |
| **`scan` / `site`** | Pre-deploy / production | Rendered DOM + contrast + focus trap + carousel motion + dark-mode | + Playwright, ~290MB |

Human-judgement rules (E codes) call an OpenAI-compatible endpoint. Works with OpenAI, Anthropic, OpenRouter, Ollama, vLLM, LM Studio, llama.cpp server — anything exposing `/v1/chat/completions`. The endpoint can point to a local model, so request data stays on your network.

> Reports are **Traditional Chinese (zh-TW)** by default — built for a Taiwanese audience submitting to MODA. The CLI itself is English; only rule output is zh-TW.

## Install

```bash
# Standard install — lint + rules + explain + init (~30MB)
pip install a11y-moda

# Add scan / site / --render — includes Playwright (~290MB)
pip install 'a11y-moda[scan]'
playwright install chromium
```

Python ≥ 3.10.

> ⚠️ **BREAKING since v0.3.0** — Playwright is no longer installed by default. The standard install covers most CI use cases (`lint` / `rules`). The `[scan]` extra is required for `scan` / `site` / `--render` / `--render-crawl` / `--probe-modals`.

> ⚠️ `pip install 'a11y-moda[scan]'` does **not** download Chromium. Run `playwright install chromium` before `--render`, otherwise you'll hit `Executable doesn't exist`.

From source for development:

```bash
git clone https://github.com/light-design-tw/a11y-moda
cd a11y-moda
pip install -e '.[scan,dev]'
playwright install chromium
```

## 30-second tour

```bash
# Write-time — lint React / Vue / HTML source
a11y-moda lint src/

# Lookup — agent queries MODA rules before writing code
a11y-moda rules search button
a11y-moda explain HM1110100C

# Pre-deploy — scan build output
a11y-moda scan ./dist/index.html --allow-file --render

# Production — full-site scan
a11y-moda site https://example.com --level AA --max-pages 30
```

---

## `lint` — source-level static analysis (tree-sitter AST, no Playwright)

Pure tree-sitter AST. **No LLM, no browser, no network.** Fast, repeatable, CI-friendly. 50 rules ported from the `scan` rule set, covering JSX / TSX / TS / JS / HTML.

```bash
a11y-moda lint src/                          # scan a directory
a11y-moda lint src/ --strict                 # any issue exits non-zero (CI gate)
a11y-moda lint src/ --fail-only              # ignore caveat / info
a11y-moda lint src/ --exclude '**/*.test.*'  # extra excludes (gitignore-style glob)
a11y-moda lint src/ --format json -o lint.json
```

Respects `.gitignore` by default; built-in excludes for `node_modules` / `.next` / `dist` / `build` / `.git` / `.cache`. Opt out with `--no-gitignore`.

**Three-tier status**:
- `fail` — AST-confirmed violation (e.g. `<img>` without `alt`)
- `caveat` — likely violation, needs human / runtime check (e.g. `<div onClick>` may be a modal backdrop)
- `info` — style / preference

**Wrapper-component heuristic**: capital-first JSX tags (`<Button>` / `<Dialog>`) downgrade keyboard / structure violations to `caveat`, since shadcn / Radix / HeadlessUI commonly delegate accessibility to the underlying primitive.

**`runtime_authoritative` downgrade (since v0.2.1)**: rules requiring cross-file or runtime evidence (e.g. `useHotkeys` in a parent, `outline:none` in external CSS) emit `caveat` from `lint` with a human-review note. `scan` still emits `fail` for the same rules — it has Playwright + computed style as evidence.

CI integration:

```yaml
# GitHub Actions
- run: pip install a11y-moda
- run: a11y-moda lint src/ --fail-only --strict
```

## `rules` / `explain` — query MODA rule knowledge

Knowledge service — exposes the rule registry as a CLI API for AI agents to **look up MODA rules before writing code**. All 146 rules are queryable.

```bash
a11y-moda rules list                         # list all 146
a11y-moda rules list --level AA              # filter by level
a11y-moda rules list --topic forms           # filter by topic
a11y-moda rules list --source extension      # freego (machine) / extension (E rules) / moda-tw (localisation)
a11y-moda rules list --scope lint            # scan / lint applicability

a11y-moda rules search button                # English keyword (built-in alias map)
a11y-moda rules search dialog modal

a11y-moda rules show HM1110100C              # full metadata (JSON)
a11y-moda explain HM1110100C                 # short alias for rules show
```

Each rule returns 9 fields: `rule_id`, `guideline`, `level`, `level_name`, `desc`, `source`, `runtime_authoritative`, `wcag_url` (W3C WAI Quickref anchor), `topic`, `scope`.

**Design intent**: agents query relevant rules before writing `<button>` / `<dialog>` / `<form>` so they **write compliant code from the start** rather than fix it after lint complains. Reactive lookup (`explain` after seeing a `fail`) also works, but proactive query is the bigger UX win.

## `scan` / `site` — pre-deploy / production scan (rendered DOM)

Requires `pip install 'a11y-moda[scan]'`. Actually renders DOM, measures contrast, walks Tab focus, simulates form submission.

```bash
# Single page
a11y-moda scan https://example.com --level AA

# Full site, JS-rendered, local VLM, HTML report
a11y-moda site https://example.com \
  --level AAA --max-pages 30 --render \
  --llm-base-url http://localhost:8000/v1 --llm-model qwen3-vl-8b \
  --format html -o report.html

# Re-scan in dark mode (since v0.4.0)
a11y-moda site https://example.com --render --dark-mode \
  --level AA --format html -o report-dark.html

# Local build output (Astro / Next export / Hugo / Eleventy / SvelteKit-static)
a11y-moda scan ./dist/index.html --allow-file --render
a11y-moda site ./dist --allow-file --render --level AA --format html -o dist-audit.html
```

**`--dark-mode` (since v0.4.0; v0.4.1 auto dual-pass)** runs the scan **twice** — once in light, once in dark — and merges results. Dark-only issues are tagged `[深色模式]` in the message. Most contrast bugs in design systems live in the dark variant; default light scans miss them. Requires `--render`.

**`--legacy-tls` (since v0.4.6)** — some older government and enterprise systems still negotiate TLS 1.0 with weak ciphers, which Python 3.12+ rejects by default with `SSLV3_ALERT_HANDSHAKE_FAILURE` or `UNSAFE_LEGACY_RENEGOTIATION_DISABLED`. This flag switches to a relaxed `SSLContext` (TLS 1.0 floor, `SECLEVEL=1`, unsafe renegotiation permitted, and `VERIFY_X509_STRICT` cleared for certificates missing a Subject Key Identifier). Certificate verification still applies. Off by default.

```bash
a11y-moda scan https://legacy.example.tw --legacy-tls --level AA
```

**New runtime probes (since v0.4.0)** — automatically run in `--render` mode:

- **Focus-trap probe** (`tools/dialog_probe.py`) — finds hamburger / dialog triggers, clicks each, walks Tab N times, reports whether focus stayed inside the opened container. The most common MODA-audit failure on 1.4.1 / 2.4.3 / 2.4.7.
- **Skip-link probe** — finds the skip-to-content link, presses Enter, verifies the target element shows a focus indicator.
- **Carousel motion probe** (`tools/carousel_probe.py`) — observes `transform` / `scrollLeft` for ~4.5s. DOM motion without user interaction = auto-rotating, even for Wix / Webflow / hand-rolled carousels with no library class names.
- **Focus-indicator contrast** (`CS3241300E`, since v0.6.0) — measures whether the focus ring reaches 3:1 against what sits behind it: the page background when the outline is drawn outside the element, the element's own fill when drawn inside, decided by the sign of `outline-offset`.
- **Empty-submit probe never submits a form the browser will not block** (since v0.6.0) — the probe only presses submit when native `required` lets the browser intercept; `<form novalidate>` and `aria-required`-only forms are left alone and `GN2330300E` reports `caveat`, because refusing to check is not the same as passing.

`--allow-file` is opt-in. Off by default so a redirect from a public site can't trick the scanner into reading local files. Accepts both POSIX (`/var/www/site/`) and Windows (`D:\dist\index.html`) paths.

**Private-address guard** — by default the scanner never sends requests to localhost, private IPs or link-local addresses (including cloud metadata endpoints). Every redirect hop is checked, and under `--render` so is every image, stylesheet, script and XHR the page asks for. Refused requests are listed in a per-page `BLOCKED_PRIVATE_REQUESTS` caveat, because a blocked stylesheet or script can make that page's results differ from what users see. Pass `--allow-private-hosts` to audit your own intranet or local dev server; it turns the whole guard off, so use it only for targets you trust.

Report `message` / `snippet` fields contain text from the scanned page. When an AI agent reads a report on someone else's site, that text may carry instructions aimed at the agent; the templates installed by `a11y-moda init` tell agents to quote it as data only.

When no model parameters are given, every page gets one extra `caveat` stating how many rules did not run for that reason (since v0.6.0) — unchecked and passed must not look the same on the report.

LLM endpoint via env (used when `--llm-*` flags omitted):

```bash
export A11Y_LLM_BASE_URL=https://api.openai.com/v1
export A11Y_LLM_KEY=sk-...
export A11Y_LLM_MODEL=gpt-4o-mini
```

LLM results are cached locally (`~/.cache/a11y-moda/llm/`) — re-runs only re-hit the model for changed rules.

## lint vs scan — which one?

| You want to… | Use | Why |
|---|---|---|
| Check while editing | `lint` | Pure AST, millisecond, IDE-friendly |
| CI gate (PR check) | `lint --strict` | No Chromium, fast install |
| Agent looks up rule before coding | `rules search` / `explain` | Knowledge service, proactive |
| Audit build output (Astro / Next export) | `scan --allow-file` | Known HTML, needs Playwright for contrast |
| Crawl + render full site | `site --render` | SPA / dynamic JS / contrast all need DOM |
| Strict contrast check (4.5:1 / 7:1) | `scan --render` | AST cannot see computed CSS |
| Tab order / focus traversal | `scan --render` | Needs real DOM + tab walk probe |

Rule of thumb: **`lint` while writing, `scan` while shipping.** Same rule_id namespace — issues cross-reference cleanly.

## AI agent integration

Stable JSON schema, three-tier `status` enum (`fail` / `caveat` / `pass`), `[third-party: <origin>]` prefix on caveats from external resources — all designed for AI workflows (write → scan → fix → re-verify), and now (since v0.3.0) for **lookup before write** via `rules` / `explain`.

**One-line install** (since v0.3.1):

```bash
a11y-moda init claude-code        # → ~/.claude/skills/a11y-moda/
a11y-moda init cursor             # → ./.cursorrules
a11y-moda init copilot            # → ./.github/copilot-instructions.md
a11y-moda init aider              # → ./.aider.conf.yml
a11y-moda init agents-md          # → ./AGENTS.md (shared by Codex / Cursor / Copilot agent / Gemini CLI …)
a11y-moda init agent              # → stdout (paste into your agent system prompt)
a11y-moda init --list             # list all available IDE / agent integrations
a11y-moda init <ide> --print      # preview without writing
a11y-moda init <ide> --force      # overwrite existing file
```

- [`docs/AI_INTEGRATION.md`](https://github.com/light-design-tw/a11y-moda/blob/main/docs/AI_INTEGRATION.md) — platform-agnostic guide (any CLI-capable LLM agent). Includes JSON schema, flag decision tree, per-IDE templates.
- [`docs/PLAYBOOK.md`](https://github.com/light-design-tw/a11y-moda/blob/main/docs/PLAYBOOK.md) (Traditional Chinese) — the method for people: pick a checkable problem, write the criteria, prepare test cases, then verify and hand over, starting from one domain rule.
- [`src/a11y_moda/_examples/`](https://github.com/light-design-tw/a11y-moda/tree/main/src/a11y_moda/_examples) — 5 bundled integration templates (claude-code-skill / cursor / copilot / aider / generic-agent). Auto-distributed by `a11y-moda init`; generic-agent backs both `init agents-md` and `init agent`.

> The Claude Code skill `description` was rewritten in v0.3.2 — trigger accuracy measured 90% in a 90-prompt cold-start benchmark (vs 53% in v0.3.1). Existing installs upgrade with `a11y-moda init claude-code --force`.

## Coverage highlights

- **146** registered rules covering Freego's machine-checked C rules + extension E rules + MODA-Taiwan localisation rules (v0.4.4 added the `moda-tw` source tier; v0.5.0 added 13 WCAG 2.2 rules aligning with the *Website Accessibility Specification 115.11*)
- **20 / 20** of MODA's AAA self-evaluation questions implemented (official tool: 0)
- **70 %** of AAA self-eval rules run without any LLM/VLM call
- **50** `lint`-eligible source-checkable rules (subset of 146)
- `--freego-only` filters to just the official Freego machine checks (excludes both `extension` and `moda-tw` tiers)
- `a11y-moda site` HEAD-probes `/sitemap` (and 3 variants) after `sitemap.xml` resolution, so the human-readable 網站導覽 page is reachable for the `MT309203` rule even when not listed in `sitemap.xml`
- **v0.4.5**: `MT309203` now cross-checks the sitemap page's accesskey description table against actual element `aria-label` / title / hidden text — text mismatches → `fail` with per-key diff listing
- LLM endpoint can point to local models — request data stays on your network

See the [中文 README](./README.md) for the full rule mechanism breakdown, command reference, and rule-authoring guide.

## Background

The design decisions behind this tool — how rules are split, how thresholds were chosen, what is delegated to an LLM, and where the tool itself got things wrong — are documented in a 30-part article series (Traditional Chinese): [前端不寫 Python，照樣 ship 一把網頁無障礙 CLI](https://ithelp.ithome.com.tw/users/20183618/ironman/9244). The series received an Excellence Award (優選) in the Modern Web category of the [2026 iThome Ironman Contest](https://ithelp.ithome.com.tw/2026ironman/reward).

## License

[MIT](LICENSE)
