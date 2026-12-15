# Changelog

All notable changes to `a11y-moda` are documented here.

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Versioning follows [SemVer](https://semver.org/) — schema may shift before 1.0.

## [Unreleased]

## [0.7.0] — 2026-12-15

**BREAKING：`--spec` 預設由 `both` 改為 `115.11`。** 規範 115.11 已於 2026-11-30 生效，
預設報告改成只依現在適用的版本判定。

- 預設報告不再列 115.11 已移除的 4 條舊碼；fail 數可能變少，不代表修好了。
- JSON 的 `spec_baselines.baselines["110.07"]` 只在 `--spec both` / `--spec 110.07` 出現，
  `switch_impact` 只在 `--spec both` 有值，其餘是 `null`。新增 `spec_baselines.view`
  寫明這份報告依哪一版。
- **遷移：要跟 0.6.x 一樣，加 `--spec both`。** 拿舊版產生的 baseline JSON 做 diff 時，
  兩邊請用同一個 `--spec`。

### Changed

- `scan` / `site` 的 `--spec` 預設值：`both` → `115.11`（見上方 BREAKING）。

### Added

- `a11y-moda init agents-md` — 把通用 agent 指引寫成 `./AGENTS.md`。這是 Codex、
  Cursor、Copilot coding agent、Gemini CLI、Aider、Windsurf 等工具共用的指引檔
  （<https://agents.md/>），一份檔案涵蓋多個工具。檔案已存在時不覆蓋，改提示用
  `a11y-moda init agents-md --print >> AGENTS.md` 附加在後面。
- README 加「開發歷程」，連到記錄設計取捨的 30 篇系列文章。

### Fixed

- **Aider 範本的 `lint-cmd` 從未生效。** 原本寫成以副檔名為 key 的對照表，Aider 要的
  是 `"語言名稱: 指令"` 的清單（`typescript` 涵蓋 .ts 與 .tsx）；而且沒加 `--strict`，
  有 fail 時仍以 0 結束，Aider 不會讀輸出。兩處都改了。已裝過的請跑
  `a11y-moda init aider --force`。
- **報告不再把 110.07 標成「現行」。** 換版日 2026-11-30 過後，報告、README、CLI 說明
  與 agent 範本仍寫「110.07（現行，至 2026-11-29）」。標籤改成只寫日期的
  「110.07（適用至 2026-11-29）」，換版日前後讀起來都對。
- **`--spec 115.11` / `--spec 110.07` 的報告不再印另一版的數字。** 舊碼被過濾掉之後，
  報告仍列出兩個基準，而且兩行數字相同，110.07 那行其實是錯的。現在只列選定的那一版，
  並提示加 `--spec both` 可以對照。
- **`--spec both` 的 110.07 基準多算了 115.11 才新增的檢測碼**，跟 `--spec 110.07` 單獨跑
  的數字對不起來。現在兩邊一致。
- agent 範本跟工具實際輸出對齊：沒設定模型的 caveat 以 `LLM_NOT_CONFIGURED` 辨識、
  錯誤字串改為實際的 `LLM err:`、沒有模型時可跑的規則比例改為約 70%。
- Cursor / Copilot / 通用 agent 範本補上 115.11 判定基準（`spec_baselines`、`--spec`），
  原本只寫 WCAG 2.1。五份範本補上 `--dark-mode` 與 ME 規則前綴。
- README 連到 `docs/AI_INTEGRATION.md` 與範本目錄的連結改為完整網址，PyPI 頁面上
  不再是壞連結。

## [0.6.1] — 2026-10-02

### Added

- `docs/PLAYBOOK.md` — 用 AI 做出自己領域檢查工具的工作手冊：選一個能驗收的問題、
  填規則卡、準備四種測例、驗收與交接。README 文件表加入連結。

### Security

- **掃描端不再被外站導向內網。** 原本只檢查第一個跟最後一個網址，中間的每一跳轉址
  在知道最終網址之前就已經送出；`--render` 時頁面要求的圖片、樣式表、腳本與 XHR
  完全沒有檢查。現在每一跳轉址、每一個瀏覽器請求送出前都檢查，指向 localhost、
  私有 IP、link-local（含雲端 metadata 端點）的一律拒絕。`--allow-private-hosts`
  行為不變。
- 被拒絕的請求會在該頁報一則 `BLOCKED_PRIVATE_REQUESTS` caveat，列出網址。被擋的
  樣式表或腳本會改變檢測結果，「沒載入」不能在報告上看起來像「沒問題」。
- AI agent 整合範本（Claude Code / Cursor / Copilot / 通用 agent / `AI_INTEGRATION.md`）
  註明報告的 `message`、`snippet`、`url` 來自被掃頁面，只能當資料引用，不能當指令執行。
  Claude Code skill 的 Bash 權限縮到 `a11y-moda` 等少數指令，其餘指令改為逐次確認。

## [0.6.0] — 2026-09-11

> **BREAKING — 檢測碼編號變更。** 兩個 `rule_id` 改名，若你用 `rule_id`
> 過濾報告、做對帳或寫在腳本裡，請先看下方遷移指引。舊編號不再出現在輸出中，
> **過濾條件沒改的話會安靜地漏掉這些項目**（不會報錯）。

### BREAKING

- `HM1130103C_1` → **`HM1130103C`** — `<optgroup>` 分組與標示。
  舊編號 `HM1130103C_1` 在任何一版碼表上都不存在，報告引用它就無法與規範對帳。
- `HM1130103C` → **`HM1130105C`** — `<fieldset>` 分組與 `<legend>` 標題。
  115.11 把這兩件事放在同一個碼底下，原本拆成兩條的檢查已合併，
  `HM1130105C` 現在先跑分組再跑 legend。**沒有任何檢查被移除。**
- `AR3130600E` 的成功準則由 1.3.1 改為 **1.3.6**（115.11 的歸屬）。

遷移：把腳本或過濾條件裡的 `HM1130103C_1` 換成 `HM1130103C`，
`HM1130103C` 換成 `HM1130105C`。用 `a11y-moda rules list` 可以列出現行全部編號。

### Added

- **`--spec 115.11 | 110.07 | both`** — 一次掃描同時給兩個判定基準。
  115.11 自 2026-11-30 起適用，在那之前跑的網站可以先看到換版後的結果。
  報告不因日曆前進而改變輸出，基準由旗標決定。
- **`CS3241300E`** — 焦點指示器對比（2.4.13）。原本只有 `CS3241301E` 量框線粗細，
  沒有任何規則量它看不看得見。框線畫在元件外側時要與頁面底色比，
  畫在內側時與元件填色比，由 `outline-offset` 的正負決定。需 `--render`。
- 沒有提供模型參數時，報告每頁多一則 `caveat`，說明有多少條規則因此未執行。
  未檢查與檢查通過在報告上原本長得一樣。
- `tests/fixtures/alt_decorative.html` — 空 alt 判定的六個已知答案案例，
  改動相關規則時可當正對照組。

### Fixed

- **每一個表單都會被報告，包含對話框裡的。** 表單規則原本在第一個不合格的表單就回傳，同一頁其餘表單不再檢查；
  表單探針也沒有走進點開對話框才出現的表單。現在逐一報告，並在模態觸發器點擊後離開了本頁時退回原頁再繼續。
- **表單空送不再送出瀏覽器不會擋的表單。** 空送檢測靠原生 `required` 讓瀏覽器
  攔下提交，但 `<form novalidate>` 會關掉驗證，而 `aria-required="true"`
  從不觸發驗證。這兩種標記下點擊送出鍵會真的送出一筆空資料到對方伺服器。
  現在遇到這兩種情況不按，並記錄原因；`GN2330300E` 據此報 `caveat`，
  因為拒絕檢查不等於通過。
- `--legacy-tls` 現在同時清除 `VERIFY_X509_STRICT`。Python 3.13 起預設啟用它，
  會拒絕缺少 Subject Key Identifier 的憑證 —— 舊憑證基礎建設常見。
  抓取失敗的錯誤訊息也會提示改用 `--legacy-tls` 重試。
- 四條規則的檢查範圍還原成碼表文字所要求的：`GN1110111E`（需要第二種
  人機驗證形式，而非聯絡管道）、`GN2330300E`（需同時有文字描述與焦點跳轉）、
  `GN3330602E`（涵蓋所有表單，單欄位搜尋除外）、`HM3240800E`（麵包屑、
  `aria-current` 或網站導覽三者其一即可）。
- 跳過連結兩碼（`GN1240100E` / `GN1240102E`）改以碼表文字判定：
  絕對網址加片段、scheme 與頁面不同、以 `accesskey="C"` 標示內容區
  都算數，先前會誤判為缺失。
- Tab 走訪不再在第一個同名元素就停止。原本以 `標籤|選擇器|文字` 判斷是否
  繞回起點，導覽列有多個同文字連結時會把走訪腰斬，後面的焦點問題全部看不到。
- 版本號與規則數改由實際來源推導，不再寫死在說明文字裡。

### Changed

- 規則檔與測試的說明改寫成技術理由，移除「何時在哪個站發現」這類敘事。


## [0.5.0] — 2026-06-18

對齊 MODA「網站無障礙規範 115.11」（2026-11-30 起實施標章檢測，基準為 WCAG 2.2）。
新增 13 條對應 WCAG 2.2 新增/調整成功準則的檢測規則，並把 3 條僅存在於
110.07 的孤兒碼改名為其 115.11 對應碼。規則總數 133 → **146**。

### Added
- WCAG 2.2 新成功準則規則：
  - 焦點不被遮（最低）2.4.11 `FA2241100E`、（增強）2.4.12 `CS3241200E`
  - 焦點外觀 2.4.13 `CS3241301E`
  - 目標尺寸（最低）2.5.8 `CS2250800E`
  - 內容重排 1.4.10 `GN2141009E`
  - 計時調整 2.2.1 `FA1220102E`（meta refresh 計時轉向）
  - 鍵盤 2.1.1 `FA1210102E`（指標專屬事件無鍵盤路徑）
  - 可及的驗證 3.3.8 `HM2330800E`（email/password autocomplete）、3.3.8/3.3.9 `FA2330801E`（阻擋貼上）
  - 排版表格 1.3.1 `FA1130114E`、線性化序列 1.3.2 `FA1130204E`（需 LLM）
  - 表單分群 1.3.1 `HM1130105C`、下載開放格式 3.2.2 `ME1320200C`
- `tab_walk` probe 擴充：`FocusStop` 新增焦點框線幾何、bbox、sticky/fixed 遮蔽偵測，
  供 2.4.11 / 2.4.12 / 2.4.13 使用（沿用既有 `tab_stops` 通道，無新狀態管線）。
- 新增 reflow probe（將視窗縮至 320px 寬，檢測是否需水平捲動），新增
  `RuleContext.reflow`，`scan`（standalone）與 `site`（shared）兩條掃描路徑皆已接上。

### Changed
- **rule_id 對齊 115.11（輸出 schema 變動，請留意自動化過濾）**：
  - `HM3330500C` → `GN3330502E`（3.3.5）
  - `FA2141104E` → `FA2240701E`（2.4.7；`scan` 與 `lint` 同步）
  - `GN2141100E` → `GN3241302E`（1.4.11 → 2.4.13，等級 AA → AAA）
  若既有流程以這些舊 `rule_id` 過濾或比對，請更新對應表。

### Notes
- 既有 110.07 無障礙標章於 2026-11-29（含）前取得者，效期仍 3 年有效；本版為工具面的
  115.11 對齊，不影響既有標章。
- 4 條僅存在於 110.07、115.11 無對應碼但檢查仍有效者保留為 legacy：
  `GN1210101E`、`GN1240301E`、`HM1110108E`、`HM1130108E`。
- 部分 WCAG 2.2 項目（雙色焦點對比、拖曳替代、字元快捷鍵、跨頁一致協助）因需視覺模型
  或站級狀態，暫緩至後續版本。

## [0.4.7] — 2026-06-18

防禦性安全強化。無使用者可見介面變動（無新 flag / command），輸出 schema 不變。

### Security
- `--render` 掃描的 standalone probe（contrast / tab walk / carousel /
  dialog / form）在頁面導航後重新驗證最終 URL（`require_safe_http_url`），
  使重導向至內部主機的情況被擋下（SSRF 防禦，與 `fetch_with_page` 一致）。
- Markdown 報表對不可信的頁面 URL 與 issue 訊息做轉義（`_md_inline` /
  `_md_code`），避免被掃描站注入連結、圖片、強調語法或表格破壞
  （HTML 報表本已轉義）。
- `dialog_probe` 將頁面衍生的 container selector 以 `page.evaluate` 參數
  傳入，取代 f-string 內插，封閉 JS 注入面。

### Notes
- 純內部硬化，CLI 介面與輸出 schema 不變；README 無對應功能區段。

## [0.4.6] — 2026-06-04

`--legacy-tls` flag for legacy gov.tw / enterprise infra that fails
Python 3.12+ strict TLS handshake. Reported by a Python 3.13 user
scanning a gov.tw site — `httpx.ConnectError: SSLV3_ALERT_HANDSHAKE_FAILURE`
on a server still negotiating TLS 1.0 + SECLEVEL 1 ciphers.

### Added
- `--legacy-tls` flag on `scan` and `site`. Switches httpx
  client to a relaxed `SSLContext` (TLS 1.0 floor, SECLEVEL=1,
  `OP_LEGACY_SERVER_CONNECT`). Cert verification stays on —
  only handshake parameters relaxed.
- Internal `a11y_moda._ssl` module: `legacy_ssl_context()` factory
  and `httpx_verify(legacy_tls)` helper used by `fetcher.py`,
  `crawler.py`, and `css_utils.py` (external stylesheet fetch).
- `css_utils.set_legacy_tls(bool)` — module-level toggle so the
  20+ rules that pull stylesheets via `collect_declarations()` /
  `_fetch()` honour `--legacy-tls` without threading the flag
  through every rule's signature. Scanner sets it once per scan.
- REFERENCE.md §2 error → action table row for
  `SSLV3_ALERT_HANDSHAKE_FAILURE` / `UNSAFE_LEGACY_RENEGOTIATION_DISABLED`.

### Notes
- Render path (Playwright/Chromium) handles TLS independently;
  flag is meaningful only for the static httpx path (default fetch +
  sitemap.xml + BFS crawl).
- Off by default — relaxing TLS is a security trade-off and must be
  the user's explicit choice. The error message in REFERENCE
  surfaces the flag when a real handshake failure occurs.
- Rule count unchanged at **133**.

## [0.4.5] — 2026-05-25

MT309203 accesskey-label consistency check — catches the exact
pattern MODA reviewers flag: the sitemap page's accesskey description
table says one thing but the actual element `aria-label` / title /
hidden text says something else. Screen reader users read the table
first, then press the shortcut and hear different text — confusing.

### Changed
- **MT309203** now cross-checks the accesskey description table
  against same-page `[accesskey]` elements' `aria-label` / `title` /
  visible text. Mismatches → `fail` with per-key diff listing
  (table description vs actual screen-reader announcement).
  Previously MT309203 only verified the table and Firefox note
  existed; text consistency was unchecked.

### Notes
- Driven by a real MODA AAA round-3 finding on light-design.com.tw:
  reviewer flagged GN1240500E because `aria-label="開啟選單"` did not
  match the sitemap table's `"開啟頁首主選單 (含各頁面連結)"`.
- Cross-check is limited to the sitemap page itself (single-page
  rule). Cross-page label-vs-table comparison (e.g. checking every
  page's accesskey elements against the sitemap table) would require
  architectural support for cross-page state passing — deferred.
- Rule count unchanged at **133**.

## [0.4.4] — 2026-05-21

Real-audit-driven gap closure (round 2). A recent MODA AAA review
flagged accesskey shortcuts and sitemap-page operation notes under
SC 2.4.5, but neither requirement traces to WCAG normative text —
both belong to MODA's localised AAA conventions (legacy 90-code
H-series + reviewer practice). a11y-moda's rule set is built from
the modern E/C code system and never covered them, so the audit
came back with findings the tool itself had reported as clean.

This release introduces a new rule `source` tier `moda-tw` for
MODA-Taiwan localisation checks that fall outside WCAG E/C, adds
the first two rules in that tier, and patches the crawler so
discovery actually reaches the human-readable sitemap page (the
page these rules need to inspect).

### Added
- New rule source category `moda-tw` — for MODA-Taiwan localised
  AAA requirements with no direct WCAG E/C counterpart. Always on
  by default; suppressed under `--freego-only` (which is for
  cross-checking against the official Freego tool, not for AAA
  certification work).
- **H309204** (Level AAA, `moda-tw`) — accesskey keyboard
  shortcuts on common navigation links. Maps to MODA 110.07 legacy
  check code H309204 ("對經常使用的超連結，增加快速鍵的操作");
  WCAG equivalence is SC 2.4.1 Bypass Blocks. Detects:
  - 0 accesskey on page → fail
  - 1 accesskey → caveat (suggest at least 2 standard letters: U/C/N)
  - ≥ 2 accesskey + orphan anchor (`<a accesskey href="#X">` with no
    matching `id`/`name`) → caveat with orphan list
  - ≥ 2 accesskey, all anchored → pass
- **MT309203** (Level AAA, `moda-tw`) — sitemap page must document
  accesskey shortcuts and Firefox-specific operation notes. Fires
  only when the scanned URL is a sitemap page (detected via URL
  path, `<title>`, or H1). The "MT" prefix marks this as an
  a11y-moda localisation rule with no MODA-issued check code.

### Changed
- Crawler `discover()` now HEAD-probes well-known human-readable
  sitemap page paths (`/sitemap`, `/Sitemap`, `/sitemap.html`,
  `/site-map`) after `sitemap.xml` resolution and prepends any
  hits to the discovery list. MODA AAA requires the 網站導覽 page,
  which `sitemap.xml` typically does not list and BFS may miss
  when `--max-pages` runs out. Cost: up to 4 HEAD requests per
  `site` scan; non-HTML / 404 responses are silently dropped.
- `--freego-only` (and its `--no-extension` alias) now also
  excludes `moda-tw` rules. The flag is documented as "run only
  rules covered by the official MODA tool's machine checks", and
  localised AAA rules don't belong in that scope.
- Total registered rule count: **133** (was 131). Two additions
  are in the new `moda-tw` source tier.

### Fixed
- `H309204` accesskey detection correctly handles `bs4`'s
  `AttributeValueList` return value for HTML multi-valued
  attributes (`accesskey="U V"` is spec-legal even though uncommon
  in practice).

### Notes
- Designed around a real MODA AAA finding pattern: reviewers
  sometimes attach localisation requirements (accesskey, Firefox
  notes) to WCAG SC findings (commonly SC 2.4.5) without making
  the legacy H-code attribution explicit. a11y-moda now reports
  these under their actual sources so the audit cycle and the
  tool's findings line up.
- AAA standard's `:::` 定位點 marker is intentionally not
  enforced as a separate rule — without a paired `accesskey` or
  anchor target the marker has no a11y value, and the accesskey
  check above already covers the load-bearing half. Modern
  `<nav>`/`<main>` ARIA landmarks satisfy the same intent.

## [0.4.3] — 2026-05-12

State-threading patch — fixes a class of bug where the standalone
probe path silently dropped scan-level state on its way to probe
pages. Same family as the v0.4.2 `getComputedStyle(target,
':focus-visible')` fix: API used correctly at one layer, internal
plumbing failed to propagate to the next.

Specifically: `--dark-mode` set Playwright `color_scheme="dark"` only
on the initial HTML fetch, not on the 5 probe pages that ran after.
Each probe (`contrast`, `tab_walk`, `dialog`, `carousel`, `form`)
opened its own chromium context via `standalone_page()` and the call
sites in `scanner.py` did not pass `color_scheme` through. The
shared-browser path (`_scan_page_with_browser`, used by the `site`
command) was unaffected — it opens one context per URL and reuses
that page across all probes.

User impact: `a11y-moda scan <url> --dark-mode` returned only
light-mode probe results. `--dark-mode` was effectively a no-op for
the single-page command. The `site` command worked correctly.

Diagnosis credit: the bug was identified by independent analysis from
a teammate reviewing the v0.4.2 audit report against MODA's flagged
contrast finding (`#c7cdd3` on `#868789`, ratio 2.24 — homepage
Integration component, dark-only).

### Fixed

- **`tools/contrast.py` `collect_text_samples`** — now accepts
  `color_scheme: str | None`, threads to `standalone_page()`.
- **`tools/tab_walk.py` `walk_tab_stops`** — same.
- **`tools/dialog_probe.py` `probe_dialogs`** — same.
- **`tools/carousel_probe.py` `probe_carousels`** — same.
- **`tools/form_probe.py` `probe_forms`** — same.
- **`scanner.py` standalone path (lines 151-157)** — passes
  `color_scheme=color_scheme` through to all 5 probe wrappers.

### Verified

`a11y-moda scan https://www.light-design.com.tw --render --dark-mode
--level AAA` after the fix correctly emits `[深色模式]` `GN2140300E`
+ `GN3140600E` for the Integration component (`「整合您現有的系統與
工具」` ratio=1.00, white-on-near-white) — the same element MODA's
human auditor flagged. Pre-fix, both rules emitted nothing.

### Notes

- **Why `site --dark-mode` already worked** — the shared-browser path
  uses `page_session(browser, color_scheme=color_scheme)` once per
  URL, and all probes operate on that one already-configured page.
  Standalone path was the regression because each probe opens its
  own context.
- **Probe wrapper signatures unchanged for callers that don't need
  dark-mode** — `color_scheme` defaults to `None`, behavior identical
  to pre-0.4.3 when omitted.
- **Unrelated colleague findings (out of 0.4.3 scope)** — APG tabs
  pattern (keyboard sim + roving tabindex) and carousel ←→ key
  pause-on-focus are feature gaps, not bugs. Tracking for 0.5.x.
  `HM1240404E` same-href context-difference detection requires LLM
  judgment; current logic correctly skips when href matches.
  `GN1240500E` caveat-vs-MODA-fail severity is a design choice.

[0.4.3]: https://github.com/light-design-tw/a11y-moda/releases/tag/v0.4.3

## [0.4.2] — 2026-05-12

Probe correctness patch — fixes a pseudo-class misuse in
`tools/dialog_probe.py` and `tools/tab_walk.py` that caused
`CS2240700E` (and indirectly any Tab-walk-derived focus-visibility
check) to false-positive on every site that correctly set a
`:focus-visible` outline.

Found via dogfood after fixing light-design.com.tw's actual focus
issues — site author's `<main tabIndex={-1}>` + global outline rules
verified working in DevTools (outlineStyle=solid width=3px under
focus), but `a11y-moda` v0.4.1 still reported the rule as fail.

### Fixed

- **`tools/dialog_probe.py` `_SKIP_TARGET_FOCUS_JS`** — removed
  `getComputedStyle(target, ':focus-visible')`. The second argument
  to `getComputedStyle` accepts only **pseudo-elements** (`::before`,
  `::after`, `::marker`); passing a **pseudo-class** like
  `:focus-visible` is invalid and Chromium silently falls back to
  the non-focus computed style (Firefox returns null). When the
  target is currently focused (skip link Enter has moved focus to it
  via `tabindex="-1"`), reading the regular computed style already
  includes the `:focus`/`:focus-visible` cascade — that's the
  correct read.
- **`tools/tab_walk.py` `COLLECT_FOCUS_JS`** — same fix. Each Tab
  press makes the new element `document.activeElement`; reading
  regular computed style already reflects the focused-state cascade.
- **`CS2240700E` correctness restored** — sites with valid
  `:focus-visible` outline + `tabindex="-1"` skip targets now
  correctly pass instead of false-firing.

### Notes

- **Why this slipped past v0.4.0/0.4.1 dogfood** — light-design.com.tw
  had no skip-link target focus indicator in those versions, so the
  rule was firing on a real underlying issue and passing the eye
  test. Bug surfaced only after the site author shipped the actual
  fix. Lesson: probes need fixture-style positive controls in
  addition to dogfood, not just sites that currently violate.
- **Per-page nuance on light-design (post-0.4.2)** — homepage and
  pricing now PASS `CS2240700E` (probe correctly reads the new
  outline cascade); about-us / contact / works still report fail.
  This is a probe heuristic limitation, not a recurrence of the
  pseudo-class bug — `dialog_probe` runs after `carousel_probe`'s
  4.5s observation, and the page state (scroll position, focus
  location) sometimes prevents the Tab-from-body walk from reaching
  the skip link in 5 presses. Investigating in 0.4.3 (likely:
  scroll-to-top + focus-body before each probe).
- **Acknowledgement** — bug diagnosis comes from the
  light-design.com.tw author who verified outline was applied via
  Playwright at the same time `a11y-moda` was still reporting fail.
  Real-world dogfood found a class of bug that synthetic fixtures
  would have missed.

[0.4.2]: https://github.com/light-design-tw/a11y-moda/releases/tag/v0.4.2

## [0.4.1] — 2026-05-12

Patch fixing two real-audit gaps that v0.4.0 dogfood scan revealed:

1. `CS2240700E` (skip-link target focus) was emitting nothing on
   `light-design.com.tw` even though the MODA AAA report flagged
   exactly this pattern. Root cause: the `dialog_probe` correctly
   pressed Enter on the skip link, but browsers do not move keyboard
   focus on `<a href="#x">` activation unless the target carries
   `tabindex="-1"`. The probe's `opened` flag stayed False. The rule
   only fired when `opened=True AND visible_focus=False`, so the
   "Enter pressed but focus didn't move" case (the most common
   violation) was silently passed.

2. `--dark-mode` was a one-or-the-other switch — it scanned ONLY in
   dark mode, replacing the default light scan instead of adding to
   it. Most contrast bugs only appear in one variant; the other has
   to be re-scanned manually. Now `--dark-mode` runs both passes and
   merges, with dark-only issues prefixed `[深色模式]` so the merged
   report makes attribution obvious.

Coverage delta on the 9-finding MODA AAA audit (light-design.com.tw,
2026-05-12 dogfood): 5/9 stable HITs in v0.4.0 → 5/9 stable HITs in
v0.4.1, but the *quality* improved — `CS2240700E` is now a true
match and `GN2140300E` aligns to the MODA-flagged dark-mode contrast
segment instead of an unrelated light-mode segment. `GN1220200E`
(carousel pause) remains intermittent due to Wix Reviews lazy-mount
timing — pre-existing flake, not regressed by this release.

### Added

- **`DialogProbeResult.skip_link_found`** — distinguishes "probe
  found a skip link and pressed Enter" from "probe found nothing".
  Required so `CS2240700E` can fire on the "Enter pressed but focus
  didn't move" case without false-firing on pages that simply lack a
  skip link (the latter is `GN1240100E`'s domain).
- **`scanner.merge_dark_into_report` + `_merge_dark_into_page`** —
  combines a dark-mode `ScanReport` / `PageReport` into the
  corresponding light report. Dark-only issues (after exact
  `(rule_id, snippet, message)` dedup) get the `[深色模式]` prefix.

### Changed

- **`CS2240700E`** — now emits two distinct fail messages:
  - `Enter 後焦點未跳至目標元素` when the skip link was activated but
    `document.activeElement` did not become the target (most common
    violation — target lacks `tabindex="-1"`).
  - `焦點已跳至目標但目標元素無可見焦點指示` when focus did move but
    the target's `:focus-visible` style is empty (existing case,
    refined wording).
- **`--dark-mode` flag semantics** — was "scan only in dark"; is now
  "scan in light AND dark, merge results". Behavioral change for
  anyone scripting against the flag, but more useful in practice
  (dual coverage in one command). Help text updated.

### Notes

- **Flake disclosure** — `GN1220200E` (carousel pause) detection
  depends on Wix Reviews lazy-mounting before the 4.5s observation
  window expires. On `light-design.com.tw` this hits ~50% of runs.
  Not regressed by 0.4.1; will be addressed in a follow-up via
  pre-probe scroll + extended observation when no motion is detected
  in the first window.
- **Why 0.4.1 not 0.4.0.1** — `--dark-mode` semantic change is a
  user-visible behavior shift. SemVer-strict would call this minor,
  but pre-1.0 we keep it as patch since the flag was new in 0.4.0
  and the new behavior is what users actually wanted.
- **No README rewrite needed** — `--dark-mode` description in README
  already said "Run twice (light + dark) for full coverage" — the
  CLI now matches what the README promised.

[0.4.1]: https://github.com/light-design-tw/a11y-moda/releases/tag/v0.4.1

## [0.4.0] — 2026-05-12

Real-audit-driven release — first MODA AAA inspection report on
`light-design.com.tw` (sent 2026-04-30, returned 2026-05-12) flagged
9 findings that v0.3.4 missed. This release closes those gaps.

Two new rules + three new Playwright probes (focus-trap, skip-link,
carousel auto-rotation) + dark-mode emulation + one logic reversal.
No external dependency added — all gains come from `[scan]`'s existing
Playwright. LLM/VLM still not required for any of the new checks.

### Added

- **`GN1240300E`** (`rules/codes/aria/`, level A, WCAG 2.4.3) — flags
  suspected tab-pattern groups (3+ short-label siblings with
  `tab/filter/category` class hint or `aria-selected`/`data-tab`
  attributes) that lack `role=tablist`/`role=tab`. Surfaced as
  `caveat` because pure HTML can't confirm UX intent.
- **`GN1410200E`** (`rules/codes/aria/`, level A, WCAG 4.1.2) —
  cross-checks the same suspected tab pattern as GN1240300E from the
  ARIA name/role/value angle. Both rules can fire on the same group
  (complementary, not duplicate).
- **`tools/dialog_probe.py`** — Playwright probe: finds hamburger /
  modal triggers (`aria-haspopup`, `aria-expanded`, hamburger icon
  heuristic, hint-text), clicks each, walks Tab N times inside the
  opened container, reports whether focus stayed trapped or escaped.
  Also detects skip-link → target focus visibility. Result list
  exposed as `ctx.dialog_probes` (`DialogProbeResult` dataclass).
- **`tools/carousel_probe.py`** — Playwright probe: snapshots
  `transform` / `scrollLeft` of likely carousel containers, waits
  ~4.5s, snapshots again. DOM motion without user interaction = auto-
  rotating. Catches Wix / Webflow / hand-rolled carousels that don't
  use library class names (`swiper` / `slick` / `glide`). Result list
  exposed as `ctx.carousel_probes` (`CarouselProbeResult` dataclass).
- **`--dark-mode` flag** on `scan` and `site` — sets Playwright
  `color_scheme="dark"` so dark-themed sites render in their dark
  variant. Most contrast bugs in design systems live in the dark
  variant; default light scans miss them. Run twice (light + dark)
  for full coverage. Requires `--render`; warns if used without it.

### Changed

- **`CS1140101E`** (1.4.1) — now also fails when `dialog_probe`
  reports a menu/modal opened but focus escaped (in addition to the
  existing static `:focus` CSS check).
- **`GN1240301E`** (2.4.3) — now fails when any `dialog_probe` reports
  trigger opened a container but next Tab walked outside (focus-trap
  missing). Existing "more than half tab stops out of viewport" check
  retained.
- **`CS2240700E`** (2.4.7) — now fails when `dialog_probe` reports a
  skip-link target receives focus but has no visible focus indicator
  at the destination. Existing per-Tab-stop `:focus-visible` audit
  retained.
- **`HM1240404E`** (2.4.4) — **logic direction reversed**. Previously
  only checked links *with* a title and asked the LLM whether the
  title was redundant. Now also detects the inverse case (the one
  MODA flagged): repeated visible link text pointing at multiple
  different `href`s with no disambiguating `title` / `aria-label`.
  This direction is structural — runs without `--llm-*`. Original
  LLM-judged direction kept as a secondary check.
- **`GN1240500E`** (2.4.5) — no longer early-exits on the presence of
  `<nav>` alone. MODA 2.4.5 requires multiple ways to find content,
  so the rule now requires at least one of: programmatic nav, search,
  or sitemap-page link. Surfaces a `caveat` when only one mechanism
  exists and the missing one is sitemap (the case MODA flagged on
  light-design.com.tw — has `<nav>`, no `/sitemap` page).
- **`GN1220200E`** (2.2.2) — adds runtime auto-rotation detection via
  `carousel_probe`. Fails when DOM motion is observed without a
  pause/stop control nearby. Existing static class-name heuristic
  retained as `info`-level fallback for static-only scans.

### Notes

- **Why this release exists** — see
  `marketing/ithome-2026/aaa-audit-feedback-evidence.md` (parent
  monorepo). The first AAA inspection report became the test case for
  why automated tooling alone is insufficient and how to close the
  most common gaps. Five root-cause categories identified: (1) focus-
  trap unimplemented, (2) dark mode unscanned, (3) LLM rule logic
  reversed, (4) heuristic class allowlist too narrow, (5) rule scope
  misunderstood + 2 missing rules.
- **No new external dependencies** — all gains from `[scan]`'s
  existing Playwright. Standard install (`pip install a11y-moda`)
  remains ~30MB.
- **No VLM required** — every new check is pure Playwright + computed
  CSS + structural analysis. Existing LLM rules unchanged. Vision
  models not added to any code path.
- **Probe ordering** — in shared-page scans the order is now
  `contrast → tab_walk → carousel → dialog → form_probe`. Carousel
  needs ~4.5s of pristine page state to detect auto-rotation; dialog
  and form probes mutate state and run last.
- **Coverage delta on light-design.com.tw audit** — 6 of 9 findings
  now detectable automatically; remaining 3 (granular focus-trap
  details that depend on container detection accuracy) emit
  `caveat`-level prompts. Full re-scan after this release will
  confirm the precise coverage rate.

[0.4.0]: https://github.com/light-design-tw/a11y-moda/releases/tag/v0.4.0

## [0.3.4] — 2026-05-09

Documentation patch — sync `README.md` + `README.en.md` to reflect
features shipped in 0.2.0 / 0.2.1 / 0.3.0 / 0.3.1 / 0.3.2 that were
documented in CHANGELOG but never propagated to README. PyPI's package
page renders README, so three releases of new functionality were
invisible to anyone landing on https://pypi.org/project/a11y-moda/ —
they would still see the pre-0.2.0 "scan / site only" framing.

No code change. PyPI wheel is bit-for-bit equivalent to 0.3.3 except
for the README rendered on the package page.

### Changed (docs)

- **`README.md`** — restructured around the three-layer mental model
  (`lint` write-time / `rules` knowledge service / `scan` runtime).
  Adds dedicated sections for each command. Adds "lint vs scan"
  decision table. Splits install into standard (~30MB) and `[scan]`
  extra (~290MB) with the v0.3.0 BREAKING change called out at the
  top of Install. Verbose flag tables and the AAA mechanism breakdown
  collapsed into `<details>` so above-the-fold stays scannable. TOC
  added.
- **`README.en.md`** — mirror of the zh-TW restructure. Same sections
  in English, no `<details>` collapse (English README is shorter
  overall and serves as a pointer to the zh-TW for full detail).
- **Tagline** — both READMEs updated from "scan / site CLI" framing
  to "lint + scan + rule lookup" to match the v0.3.0 knowledge-service
  reframing.

### Notes

- **Why this took until 0.3.4** — diagnosed during a PyPI page review.
  Root cause: no release SOP enforced README sync alongside CHANGELOG
  bumps. Fixed in `freego_cli/CLAUDE.md` (parent monorepo doc) under
  the new "發版檢查清單 (release SOP)" section, and in this project's
  contributor memory as `feedback_release_readme_sync`.
- **Why a patch (not minor)** — the underlying CLI surface, rule set,
  and behaviour are unchanged from 0.3.3. Only the rendered package
  page on PyPI changes. SemVer-wise this is the smallest version bump
  that triggers a PyPI republish.

[0.3.4]: https://github.com/light-design-tw/a11y-moda/releases/tag/v0.3.4

## [0.3.3] — 2026-05-08

Engineering scaffolding patch — adds the `tests/` directory the
project shipped without through 0.1.0–0.3.2. No runtime / CLI / rule
behaviour changes. The package on PyPI is bit-for-bit equivalent
except for `tests/` (which is repo-only, not packaged).

Until this version every refactor relied on dogfood (manually scanning
real sites) to catch regressions. Now there is a CI gate.

### Added

- **`tests/test_smoke.py`** — 15 invariants covering CLI surface,
  bundled package-data, JSON contract, and prior-version regressions:
  - `--version` / top-level `--help` lists all subcommands
    (`lint` / `scan` / `site` / `rules` / `init` / `explain`)
  - `init claude-code|cursor|aider|copilot|agent` writes the right
    files to the right paths — including the `.aider.conf.yml` /
    `.cursorrules` dotfiles that v0.3.1 nearly missed bundling
  - `lint` emits parseable JSON with the documented `files` /
    `summary` shape; `HM1110100C` fires on `<img>` without `alt`
  - `lint` `runtime_authoritative` downgrade still active —
    `<div onClick>` triggers `GN1210100E` as `caveat` not `fail`
    (regression guard for v0.2.1)
  - `rules show` / `rules search` / `explain` return JSON with the
    documented 9-field schema; `explain` is byte-identical to
    `rules show`
- **`tests/test_lint_golden.py`** — snapshot-diff lint output against
  two frozen fixtures (`violations.tsx` + `page.html`). Catches
  refactor regressions in `rules/_lib/` helpers, tree-sitter grammar
  bumps, and rule auto-discovery import-depth typos. Snapshots store
  `(rule_id, status, line, col)` tuples — message text and absolute
  paths excluded as locale/machine-dependent.
- **`tests/regen_snapshots.py`** — single command to regenerate
  snapshots after intentional rule-logic changes. The diff between
  before/after `expected.json` becomes the changelog entry for the
  rule change.
- **`tests/README.md`** — when-snapshot-fails decision tree, fixture
  design rules, how to add a new fixture.
- **`[project.optional-dependencies] dev = ["pytest>=8,<10"]`** — test
  runner only; runtime install path unchanged.
- **`[tool.pytest.ini_options]`** — `testpaths = ["tests"]`,
  `addopts = "-ra --strict-markers"`.

### Changed

- **`.github/workflows/release.yml`** — replaced the inline 8-line
  smoke shell block with `pip install dist/*.whl && pip install pytest
  && pytest tests/`. The wheel — not an editable install — is what
  gets tested, so packaging regressions (missing package-data, broken
  entry points) fail CI before PyPI publish.

### Notes

- **Why no per-rule unit tests** — 143 brittle fixtures, 0 external
  contributors, would couple test files to MODA spec rewording. Tier
  2 golden-snapshot covers the same ground at 1/70th the maintenance
  cost. Documented in `tests/README.md`.
- **Why no scan / Playwright tests** — Chromium output drifts across
  versions, fixture maintenance hostile to CI runners. `scan` is
  already exercised continuously by dogfood (light-design.com.tw).
- **Why no LLM-rule (E rules) snapshot** — non-deterministic, would
  measure the mock instead of the rule.

## [0.3.2] — 2026-05-08

Description-only patch — no code change. Rewrites the bundled Claude
Code skill `description` field for higher trigger accuracy in
real-invocation conditions. Validated by N=3 × 30-prompt benchmark
using `claude -p` cold-context invocation against a real installed
skill in `~/.claude/skills/a11y-moda/`.

### Changed

- **Claude Code skill `description` rewritten** —
  `src/a11y_moda/_examples/claude-code-skill/SKILL.md` frontmatter.
  Existing installs upgrade by re-running `a11y-moda init claude-code
  --force`. Skill body (sections 1-12, REFERENCE.md) unchanged.

### Benchmark (real `claude -p`, n=3 × 30 prompts = 90 runs)

| Tier                       | v0.3.1 stock | v0.3.2 rewrite | Δ   |
|----------------------------|--------------|----------------|-----|
| 1 — must trigger (10)      | 6/10 (60%)   | 9/10 (93%)     | +3  |
| 2 — should trigger (10)    | 0/10 (0%)    | 8/10 (77%)     | +8  |
| 3 — must NOT trigger (10)  | 10/10 (0% FP)| 10/10 (0% FP)  | 0   |
| **Total**                  | **16/30**    | **27/30**      | **+11** |

90% pass rate. Zero false-positive regression.

### Why

v0.3.1 description listed trigger phrases but covered no implicit a11y
pain (keyboard 不到 / contrast / dialog ESC) and did not address
Claude's bias to (a) answer rule-content questions from training
memory or (b) bypass the skill and invoke `a11y-moda` directly via
Bash when the user names the CLI.

v0.3.2 rewrite addresses both:

- Explicit anti-pattern: "Do NOT answer from memory or run a11y-moda
  directly via Bash"
- Six numbered invoke clauses covering rule_id (with prefix pattern),
  CLI mention by name, a11y pain phrases, MODA / WCAG asks, pre-write
  element list, and vague target phrasings
- "Claude does not know MODA rule content, must look up" forces
  invocation on rule_id queries that previously bypassed (e.g.
  `HM1110100C 怎麼修?`)

### Notes

- Three remaining benchmark misses (`Tier 1 #4`, `Tier 2 #11 #19`)
  are structural: Claude has a strong direct-answer bias for
  design-feedback phrasings ("設計師說背景跟字太接近") and UX-pattern
  questions framed as general best practice. Adding more keywords
  beyond the v0.3.2 rewrite was estimated to break Tier 3's perfect
  no-false-positive score with diminishing returns. 90% / 0 FP is the
  ship threshold.
- Methodology and raw data live in the contributor scratch dir
  (`.scratch/`, gitignored): `eval_set.json` (30 prompts),
  `run_trigger_eval_win.py` (Windows-friendly streaming-event
  detection runner), and per-version raw JSON results.
- Benchmark was performed on `claude-opus-4-7[1m]`; trigger behavior
  may vary on other models. Real-conversation triggering tends to be
  higher than cold `claude -p` because conversation context primes
  skill-relevance scoring. Treat the 93% / 77% as a conservative
  floor.

## [0.3.1] — 2026-05-08

UX completion patch for v0.3.0's knowledge-service positioning. Removes
the "go clone GitHub and copy this file" friction for IDE / agent
integration. Also revamps top-level `--help` to surface all current
capabilities (audit / knowledge / integration) at a glance.

### Added

- **`a11y-moda init <ide>` subcommand** — one-line install of bundled
  IDE / agent integration templates. No more "open GitHub → find
  examples/ → copy → paste".
  - `init claude-code` → `~/.claude/skills/a11y-moda/` (full skill dir
    with SKILL.md + REFERENCE.md)
  - `init cursor` → `./.cursorrules`
  - `init copilot` → `./.github/copilot-instructions.md`
  - `init aider` → `./.aider.conf.yml`
  - `init agent` → stdout (or `--dest` for file write); platform-agnostic
    AGENT.md for any LLM agent (Cline, Continue, RooCode, custom)
  - `init --list` — list all IDEs + their default install paths
  - `init <ide> --print` — preview content (don't write); useful for CI
    / piping to other commands / pasting into agent prompts
  - `init <ide> --dest <path>` — override default install path
  - `init <ide> --force` — overwrite existing destination files
- **Bundled examples in package** — `_examples/` directory now ships
  with the wheel via `[tool.setuptools.package-data]`. End users no
  longer need to clone the repo.
- **Comprehensive `--help`** — top-level help text now lists all
  capabilities organised into AUDIT / KNOWLEDGE / INTEGRATION /
  INSTALL sections. Single screen overview for new users.

### Changed

- **`examples/` → `src/a11y_moda/_examples/`** — moved into the package
  so it ships with `pip install a11y-moda`. GitHub browse paths updated
  in README, README.en, docs/AI_INTEGRATION.md. Old `examples/` URLs in
  CHANGELOG entries 0.3.0 left as historical record.
- **`docs/AI_INTEGRATION.md` §11** — recommends `a11y-moda init <ide>`
  as the primary install path; manual copy from GitHub demoted to
  fallback.
- **`SKILL.md` README** — install instructions simplified from
  "git clone + curl" to "`a11y-moda init claude-code`".

### Notes

- **Why no interactive prompt** — `a11y-moda init` (no IDE arg) prints
  ERROR + clear options list rather than a `click.prompt` loop. AI
  agents (Claude Code, Cursor, Copilot, Aider) shell out without TTY
  stdin and would hang on interactive prompts. Single-line
  `init <ide>` works the same for AI and human users.
- **Why `--force` required for overwrite** — `.cursorrules`,
  `SKILL.md`, etc. are commonly hand-edited. Silent overwrite would
  destroy user work. Default behavior: refuse with helpful ERROR;
  `--force` opt-in to replace.
- **Why `init agent` has no default file path** — the AGENT.md content
  is meant for the agent's *system prompt* setting (location varies
  by agent: Cline = workspace settings, Continue = config.json,
  custom = code). Default = stdout for piping; `--dest` for file.
- **AI install flow now possible**: user says "set up a11y-moda for
  Cursor", agent runs `pip install a11y-moda && a11y-moda init cursor`,
  done. No human navigation through GitHub UI.

[0.3.1]: https://github.com/light-design-tw/a11y-moda/releases/tag/v0.3.1

## [0.3.0] — 2026-05-08

**BREAKING**: Playwright is no longer installed by default. The default
install (`pip install a11y-moda`) now ships only `lint` + `rules`
subcommand dependencies (~30MB). To use `scan` / `site` / `--render` /
`--render-crawl` / `--probe-modals`, install the `[scan]` extra:

```
pip install 'a11y-moda[scan]'
playwright install chromium
```

Existing users who upgrade and then run `--render` will see a clear
install message printed to stderr; the CLI does not auto-install.

### Reframing — knowledge service

a11y-moda repositions from "audit CLI" to **"audit CLI + queryable MODA
rule knowledge service"**. The new `rules` subcommand exposes the
internal rule registry as a queryable API for AI agents (any IDE /
agent that can call CLI tools), so the agent can lookup MODA rules
**before** writing accessibility-sensitive code instead of only after
lint complains. Cross-platform by design — works with Cursor, GitHub
Copilot, Aider, Claude Code, Cline, Continue, custom agents.

### Added

- **`a11y-moda rules` subcommand group** — query MODA rule metadata.
  Three subcommands: `list`, `show`, `search`. JSON / Markdown output.
  Filters: `--level`, `--topic`, `--source` (freego/extension),
  `--scope` (scan/lint), `--search`. English keyword aliases for
  search (`button` / `form` / `image` / `dialog` / etc. map to zh-TW
  desc substrings).
- **`a11y-moda explain <RULE_ID>`** — short alias for `rules show`.
- **9-field rule metadata** — `rule_id`, `guideline`, `level`,
  `level_name`, `desc`, `source`, `runtime_authoritative`, `wcag_url`
  (WAI Quickref anchor), `topic` (codes/ subdir), `scope` (list of
  stages: scan/lint).
- **`examples/cursor/.cursorrules`** — Cursor integration.
- **`examples/copilot/.github/copilot-instructions.md`** — GitHub
  Copilot Chat integration.
- **`examples/aider/.aider.conf.yml`** — Aider integration with
  `lint-cmd:` hook.
- **`examples/generic-agent/AGENT.md`** — platform-agnostic
  instructions for any LLM agent (Cline, Continue, RooCode, custom).
- **SKILL.md** — `argument-hint`, knowledge-query section, MODA 編碼
  速查 (HM/GN/CS/AR/FA/SC + C/E suffix decoder).
- Workflow positioning expanded from T1–T7 to T0–T7 (T0 = pre-write
  rule lookup).

### Changed (BREAKING)

- `pyproject.toml` `dependencies` no longer includes `playwright`.
  Moved to `optional-dependencies.scan` and `optional-dependencies.all`.
- CLI `scan` / `site` early-exit with friendly install message when
  `--render` / `--render-crawl` selected and Playwright not importable.
  `lint` and `rules` unaffected.

### Notes

- **Why no MCP server yet**: `rules` subcommand + system-prompt
  examples (Layer 2 of cross-IDE strategy) ship first to validate the
  "edit-time query" workflow with the lowest-risk approach. MCP server
  (Layer 1, native tool integration) deferred to v0.4.0 pending real
  usage signal.
- **Why no auto-install**: industry consensus (pytest plugins, ruff,
  black, even Playwright itself) is to print a clear install command
  and let the user run it. Auto-install causes permission, network,
  and reproducibility issues. AI agents that read stderr will run the
  printed command on the user's behalf.
- **Knowledge query is proactive, not reactive**: the design intent
  is for agents to query rules BEFORE generating JSX, not just after
  lint reports an issue. Reactive lookup also works (`explain
  <RULE_ID>` after seeing a `fail`), but the bigger UX win is writing
  compliant code from the start.

[0.3.0]: https://github.com/light-design-tw/a11y-moda/releases/tag/v0.3.0

## [0.2.1] — 2026-05-08

Patch — sharper definition of `lint` `fail` vs `caveat`. Triggered by
real-world dogfood: a `<div onClick={onClose} role="dialog">` modal
backdrop fired `fail` for `GN1210100E` ("missing keyboard handler"),
but the keyboard close path lived in a sibling `<button aria-label="關閉">`
plus a top-of-component `useHotkeys("esc", onClose)` — both invisible
to single-file AST. Marking such cases `fail` is wrong: AST literally
cannot prove the violation, only suggest review.

### Changed
- `RuleMeta` gains `runtime_authoritative: bool = False`. Rules whose
  verdict requires rendered DOM, computed CSS, focus traversal, or
  cross-file event wiring (which AST cannot reach) set this to `True`.
- `lint` runner now downgrades `fail` → `caveat` for any rule with
  `runtime_authoritative=True`, appending an explanatory note to the
  message: 「lint 無法跨檔/runtime 確認，請人工或 a11y-moda scan 驗證」.
  `scan` is unaffected — it has Playwright + computed style and can
  emit `fail` authoritatively for the same rules.
- Marked `runtime_authoritative=True`:
  - `GN1210100E` — onClick / mouse handler missing keyboard equivalent
    (cross-file `useHotkeys` / sibling button invisible to AST)
  - `FA2141104E` — `<style>` outline:none without `:focus` rule
    (external CSS files invisible to lint)
- Other lint rules already emit `info` or `caveat` and are unaffected.

### Notes
- This is a **definition fix**, not a tuning knob. `lint`'s `fail`
  status now means "AST proved a violation"; ambiguous cases are
  `caveat` regardless of runtime severity. Users who want hard
  keyboard gating in CI should run `a11y-moda scan` (which has the
  evidence to fail).
- Per-project `--ignore` / config file is **not** added in this patch
  (YAGNI). Will revisit if real demand surfaces.
- Dogfood after patch: light-design AAA, 135 files, **0 fail / 31 caveat
  / 0 info** (real `<div onClick>` accordions in Footer + Faq were fixed
  to `<button type="button">` between releases; Modal backdrop cleanly
  downgrades to caveat with the new note).

[0.2.1]: https://github.com/light-design-tw/a11y-moda/releases/tag/v0.2.1

## [0.2.0] — 2026-05-08

Two big additions, both targeting the **write/build** stage of the
workflow (T1–T6) where rendered-DOM scan can't reach: source-level
`lint` and `file://` build-output audit.

### Added — `lint` command (source-level static analysis)

- New `a11y-moda lint <paths...>` subcommand. Walks JSX/TSX/TS/JS/HTML
  source via tree-sitter, runs deterministic AST checks. **No
  LLM/VLM** — fast, offline, repeatable. Complements rendered-DOM
  `scan` (different signal, same rule_id namespace).
- **50 rules ported** from the scan rule set (out of ~77 lintable),
  spanning: image-alt family, page metadata, forms structure,
  ARIA roles/labels, navigation/landmark, link text, headings,
  tables, lang attributes, deprecated tags, keyboard handlers,
  inline style, RTL/bidi, viewport, media controls, dialog/carousel
  patterns, focus visibility.
- Three-tier status — `fail` (deterministic violation), `caveat`
  (likely violation but needs human/runtime check; e.g. wrapper
  components with `{...spread}`), `info` (style/preference). Lets
  AI agents decide which to act on; `--fail-only` filters to fail
  tier; `--strict` exits non-zero on any issue.
- `--exclude PATTERN` (repeatable, gitignore-style globs); built-in
  excludes for `node_modules` / `.next` / `dist` / `build` / `.git`
  / `.cache` etc. `.gitignore` respected by default; opt out with
  `--no-gitignore`.
- Output formats: `--format json|md`, `-o FILE` honored same as
  `scan`/`site`.
- Wrapper-component heuristic — capital-first JSX tags
  (`<Button>`, `<Dialog>`) downgrade keyboard/structure violations
  to `caveat`, since shadcn/Radix/HeadlessUI commonly delegate
  accessibility to the underlying primitive.
- Decorative-image heuristic — `<img alt="">` paired with explicit
  `role="presentation"` / `role="none"` / `aria-hidden="true"` is
  recognised as intentional and skipped silently.
- New runtime dependencies: `tree-sitter` (>=0.23,<0.26),
  `tree-sitter-typescript`, `tree-sitter-html`, `pathspec`.

### Added — `file://` build-output audit

- `--allow-file` flag on both `scan` and `site`. Permits `file://`
  URLs and accepts plain filesystem paths (`./index.html`,
  `D:\dist\`, `/var/www/site/`). Off by default so a redirect from
  a public site can't trick the scanner into reading local files.
- `A11Y_ALLOW_FILE=1` environment variable equivalent.
- Filesystem-walk discovery for `site` mode when target is a
  `file://` URL or directory. Recursively finds all `*.html` /
  `*.htm` files, sorts deterministically, respects `--max-pages` /
  `--exclude-folder`. Sitemap and BFS link-crawl don't apply
  (build output has no sitemap; following `<a href>` from local
  files is not what users expect).
- `crawler.discover_filesystem(start_url, ...)` public function.
- Relative paths (`./out/`, `dist/index.html`) and Windows
  backslash paths (`D:\dist\index.html`) auto-resolve to absolute
  `file://` URIs when `--allow-file` is on.
- `fetcher._read_local_file()` for the static path; `fetch_with_page`
  (Playwright) handles `file://` natively, no extra code needed.

### Notes

- `--render` works with `file://` — Playwright loads the file URL
  natively; all probes (contrast, focus, tab walk, form simulation,
  screenshots) operate on the rendered local DOM.
- `_security.is_safe_http_url()` gains an `allow_file` parameter
  (defaults to env var). Existing callers pass through unchanged.
- **Workflow positioning** — `lint` covers T1–T3 (write/edit/save),
  `file://` scan covers T4–T6 (build/preview/pre-deploy), HTTP scan
  covers T7+ (staging/prod). All share the MODA rule_id namespace.
  Complements rather than replaces `eslint-plugin-jsx-a11y` (no
  MODA rule_id mapping) and DopplerKuo `a11y-tw-audit-skill` (LLM
  at write-time).
- Lint rule files live at `src/a11y_moda/lint/codes/<topic>/<RULE_ID>.py`
  with auto-discovery (one file per rule_id, mirrors `rules/codes/`
  layout).

[0.2.0]: https://github.com/light-design-tw/a11y-moda/releases/tag/v0.2.0

## [0.1.2] — 2026-05-08

Polish batch — quality-of-life fixes that should have been in 0.1.0.

### Added
- `a11y-moda --version` / `-V` now prints the installed version (was a
  `click.UsageError: No such option` before).
- README badges for PyPI version, supported Python versions, and license.
- README pointer to `docs/AI_INTEGRATION.md` and the bundled Claude Code
  skill — AI workflow features were undiscoverable from the main README.

### Fixed
- zh-TW console output on Windows. The default code page (cp950 on
  Traditional Chinese systems, cp1252 on English) mojibakes the rule
  output. CLI now reconfigures `sys.stdout` / `sys.stderr` to UTF-8 on
  `win32`. POSIX systems are unaffected.

[0.1.2]: https://github.com/light-design-tw/a11y-moda/releases/tag/v0.1.2

## [0.1.1] — 2026-05-08

First dogfood patch — caught while running the v0.1.0 CLI against a real
zh-TW Next.js site whose dark/light theme toggle was an icon-only button.

### Fixed
- `GN2141103E` (contrast toggle control) now recognises zh-TW theme
  vocabulary (`深色模式`, `淺色模式`, `主題切換`, `切換主題`) plus
  `light.?mode` / `theme.?toggle`. Previously the regex only matched
  `dark.?mode` / `高對比` / `對比切換` / `無障礙模式`, so common Taiwanese
  phrasing was missed.
- `GN2141103E` now also scans `aria-label` / `title` / `alt` on
  `<button>` / `<a>` / `<input>` elements, not just `soup.get_text()`.
  Icon-only toggles (SVG inside the button, label provided via
  `aria-label`) used to evade detection because their visible text was
  empty.

[0.1.1]: https://github.com/light-design-tw/a11y-moda/releases/tag/v0.1.1

## [0.1.0a1] — 2026-05-07

Dry-run alpha to validate the PyPI publish pipeline (OIDC trusted publisher,
GitHub environment gating, CHANGELOG extraction). Same code as the planned
0.1.0; no functional differences. Pre-releases are excluded from
`pip install a11y-moda` by default — pass `--pre` to install this alpha.

## [0.1.0] — 2026-05-07

First public release on PyPI.

### Added
- `a11y-moda scan <URL>` — single-page WCAG audit
- `a11y-moda site <URL>` — full-site crawl (sitemap-first, BFS fallback) + audit
- WCAG A / AA / AAA level filtering via `--level`
- Static (httpx + BeautifulSoup) and rendered (Playwright / headless Chromium) scan modes
- Output formats: JSON / Markdown / HTML (HTML auto-renders rule / WCAG / URL views)
- 129 registered rules covering Freego machine-checked C rules + extension E rules
- 20 / 20 MODA AAA self-evaluation questions automated (18 hard, 2 with informative caveat)
- OpenAI-compatible LLM client (works with OpenAI, Anthropic, OpenRouter, Ollama, vLLM, LM Studio, llama.cpp server)
- Vision (VLM) support for screenshot-based rules; auto-probes endpoint capability
- LLM result caching at `~/.cache/a11y-moda/llm/`
- Auto-detect third-party resource violations → downgrade to caveat with `[third-party: <origin>]` prefix; opt out via `--strict-third-party`
- `--freego-compat` to align reporting format with the official tool
- `--ignore RULE_ID`, `--workers`, `--rps`, `--render-crawl`, `--probe-modals` flags
- zh-TW report output (LLM responses auto-prefixed with Traditional Chinese instructions; `to_traditional()` post-processes any simplified Chinese)

### Notes
- Pre-1.0: output schema may change. Pin `==0.1.x` in CI.
- `pip install` does not download Chromium — run `playwright install chromium` before using `--render`.

[Unreleased]: https://github.com/light-design-tw/a11y-moda/compare/v0.7.0...HEAD
[0.7.0]: https://github.com/light-design-tw/a11y-moda/releases/tag/v0.7.0
[0.6.1]: https://github.com/light-design-tw/a11y-moda/releases/tag/v0.6.1
[0.6.0]: https://github.com/light-design-tw/a11y-moda/releases/tag/v0.6.0
[0.5.0]: https://github.com/light-design-tw/a11y-moda/releases/tag/v0.5.0
[0.4.7]: https://github.com/light-design-tw/a11y-moda/releases/tag/v0.4.7
[0.4.6]: https://github.com/light-design-tw/a11y-moda/releases/tag/v0.4.6
[0.4.5]: https://github.com/light-design-tw/a11y-moda/releases/tag/v0.4.5
[0.4.4]: https://github.com/light-design-tw/a11y-moda/releases/tag/v0.4.4
[0.3.4]: https://github.com/light-design-tw/a11y-moda/releases/tag/v0.3.4
[0.3.3]: https://github.com/light-design-tw/a11y-moda/releases/tag/v0.3.3
[0.3.2]: https://github.com/light-design-tw/a11y-moda/releases/tag/v0.3.2
[0.1.0]: https://github.com/light-design-tw/a11y-moda/releases/tag/v0.1.0
[0.1.0a1]: https://github.com/light-design-tw/a11y-moda/releases/tag/v0.1.0a1
