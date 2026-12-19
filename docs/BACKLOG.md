# Approved backlog

Non-critical items that have been discussed, scoped, and approved for
implementation — just not scheduled yet. New items land here after they
survive a triage pass; truly speculative ideas stay in `_gaps/`.

When you pick one up: move it into a change plan, implement, then delete
the entry (not strike-through) on the merge commit.

---

## WebSocket startup race: two concurrent connects → `ConcurrencyError`

Seen 2026-12-05 in the Singapore addon log (0.66.8): one MCP session start logged
"WebSocket authenticated" and "Startup Docker prune" **twice**, then
`websockets.exceptions.ConcurrencyError: cannot call recv while another coroutine is already
running recv` from `WebSocketClient._listen` (`connections/websocket.py:142`). The next tool call
reported "WebSocket connection is dead, reconnecting..." and recovered. So the startup hook runs twice
concurrently (the first client attempt got 400, and its session was torn down), and `connect()` is
not guarded by a lock, so two `_listen` tasks share one socket. Fix: an `asyncio.Lock` around
connect/reconnect in `WebSocketClient`, and run the startup hook once per process, not once per
session. Add a test that calls `connect()` twice concurrently and asserts there is a single listener.

## `haops_ui_perf` cannot see camera decode cost

Found 2026-12-05 while hunting phone tab freezes on SG. Corrected 2026-12-06: the in-image
`chromium-headless-shell` DOES decode H.264 over MSE (`MediaSource.isTypeSupported('avc1…')` is
true; H.265 is false). Camera streams therefore do play in the probe. The gap is reporting:
`haops_ui_perf` returns no per-`<video>` state, and it observes only a short window. A view with
three live cameras showed 2 long tasks and 57 MB heap over 60 s, and we cannot see whether its
streams played, stalled, or dropped frames. Fix: add a `videos` block (readyState, currentTime
progress, `getVideoPlaybackQuality` dropped/total frames, `error`, buffered seconds, walking shadow
DOM) and a pageerror list, plus an optional SPA view-hopping soak mode. Prototype: the SG camperf
soak script, 2026-12-06.

## Fix `haops_config_validate` + close the `tools_check` coverage hole

Found 2026-09-17 on HA 2026.9.2 while doing unrelated recorder work. Full writeup in
`docs/HA_COMPATIBILITY.md` under "`config/check_config` is gone".

`ctx.ws.send_command("config/check_config")` now returns `Unknown command`, so
`haops_config_validate` is dead. `config/core/check_config` fails the same way. The
`homeassistant.check_config` service still exists but returns no response object.

Two pieces of work, and the second matters more than the first:

1. ~~**Find the replacement surface.**~~ DONE in v0.66.5: the tool calls
   `POST /api/config/core/check_config`, and `tools_check` probes that route.

2. **Make `tools_check` cover it.** This broke without any of the three 2026.9.x verifications
   noticing, because no group exercises the command — `websocket` tests ping, `get_config`,
   `dashboards/list`, `lovelace/config` and stops. That makes `all_pass` weaker than the compat
   routine assumes when it treats one `tools_check` call as *the* verification. Audit the
   WS-command and REST-endpoint tables in `HA_COMPATIBILITY.md` for every other row with no
   probe behind it, and add probes. Per `feedback_tools_check_sync`, a tool change requires a
   `tools_check` change — this is the same rule applied to a surface we never wired up.

## UI program (follows the chart de-jag, task 1 — done)

### Task 2 — standing UI performance / freeze-hunting suite

Build on the Playwright capture tools shipped in v0.50.0 (`haops_ui_screenshot`,
`haops_ui_perf`). Goal: catch the **intermittent companion-app freeze** (unknown
which screen/control) and give every view a load-cost baseline.

- **Find-the-freeze first:** load each view, synthetic scroll + tap each control,
  flag main-thread long-tasks, correlate to card type. Suspects: live-stream
  camera cards (frigate/advanced-camera), wallpanel, many-entity history-graph,
  button-card template loops — and now ApexCharts (live signal: Home is **16
  long-tasks / 1845 ms / CLS 0.19**, heavier than the old history-graphs).
- **Capture primitives all shipped** — `haops_ui_screenshot` + `haops_ui_perf`
  (v0.50.0), `haops_ui_interact` (scroll/tap/click + during-interaction jank
  capture) + `haops_ui_trace` (CDP trace) (v0.51.0). The building blocks exist;
  this task is the *harness* + analysis around them.
- **Standing suite:** per-view load-time baselines, jank/FPS, screenshot diffs, a
  results/baseline store for regression.
- Keep tools as eyes/hands only (raw metrics + image; scoring stays in the
  controller). Related: [[project_ui_suite_program]].

### Task 3 — design-system dashboard rebuild

Rebuild the dashboard look on a proper design system. Reuse the task-1 chart
recipe (ApexCharts avg-30min + smooth + CO2 bands, legends off) and the room
colour map (Office #2196F3, Bedroom #FFB300, Living #EF5350, Walkin #26A69A,
Kitchen #AB47BC, Roof #42A5F5, Open #FFA726) as design tokens. The task-2
screenshot-diff + perf baselines become the **visual-regression gate** for the
rebuild — build task 2 component-aware with this in mind.

**This is a maintainability/consistency project, NOT a perf one** (the row
controls are not a measured bottleneck — see `docs/UI_PERF_BASELINE.md`; the perf
lever is the ApexCharts, separate work).

**Investigation 2026-06-08 — `new-dashboard` already ~30% a proto-DS:**
- Component layer = decluttering templates: `ac_room_row` (×11), `ac_mini_card`
  (×4) **+ forked `ac_mini_card_livingroom` variant** (×1), `plug_control` (×4).
  Informal but real reusable components.
- Card vocabulary: 7 custom types — button-card (~50), decluttering (~25),
  apexcharts (11), advanced-camera (11), mini-climate (2), scheduler, weather-radar
  — mixed visual languages.
- De-facto tokens copy-pasted, not centralized: room colour map hardcoded in all
  11 ApexCharts series; chart recipe duplicated across all 11; spacing/typography
  inline via button-card `styles` + `grid-template-*`.

**What the rebuild does:** (1) centralize tokens (colours/spacing/type/chart
recipe) — today a colour change = editing 11 charts; (2) de-dupe forked
components (parameterize, don't fork); (3) unify card chrome; (4) kill JS-in-JSON
button-card templates; (5) add the visual-regression gate.

**Open decisions:** substrate — formalize decluttering+button-card with
token-via-variables (cheapest) vs **native card library** (cleanest; the room row
+ chart wrapper as Lit components — note: no off-the-shelf HACS card cleanly does
the multi-entity + column-aligned room row, flex-table is one-entity-per-row,
multiple-entity-row is 2yr stale; source-checked 2026-06-08) vs migrate to
mushroom (maintained, themable). Also: tokens as HA theme CSS-vars? Scope:
`new-dashboard` only or also the older `lovelace` overview (17 views)?
Increment (tokenize-in-place) vs big-bang.

### Cap the Timeline shell-output served body (DOM weight)

`GET /api/ui/timeline/shell_output` (shipped with shell-output persistence)
serves the **full** stored output; `ShellOutputStore` caps each stream at 1 MB,
so a maximally-verbose run can push ~2 MB of text into a single Alpine
`<pre x-text>` node on row-expand (the `max-h-96 overflow` clips *painting*, not
the DOM text node). This is asymmetric with the diff lazy-load surface, which
caps the wire/DOM payload at 60 KB (`_TIMELINE_INLINE_DIFF_CAP`) and shows a
"truncated — full patch in the audit dir" footer. **Low priority** — real shell
output rarely approaches 1 MB, and `x-text` (not `x-html`) means it's only a
weight concern, not correctness/XSS. Fix when convenient: serve a ~256 KB inline
slice with a "truncated — full output persisted" note, mirroring the diff cap.

## Auth & users

### Dedicated `ha-ops-user` service account for addon auth

Instead of the addon authenticating as the owner (LLAT in `ha_token`), use a
dedicated **admin** HA user `ha-ops-user`. Same visibility (admin sees all), but
cleaner: actions/UI sessions attribute to `ha-ops-user` in the logbook (separable
from the owner); one-switch revoke; no owner-profile clutter.

- One-time manual setup (create admin user → one LLAT → `ha_token`), unless UAM
  (below) lands first and bootstraps it via the WS admin API. Addon must NOT
  self-create by editing `.storage/auth` (lockout risk).
- ⚠️ **Profile must mirror the owner** — headless UI capture renders as this
  user, so its theme / dark-light / default dashboard / locale must match the
  owner's, else screenshots show a different UI. Copy
  `.storage/frontend.user_data.<user_id>` + theme, or add a per-call theme
  override on the UI tools. Resolve before relying on it for visual work.

**Priority: LOW — deprioritized 2026-06-07.** Discussed: it's a modest
convenience, not important. The only solid win is HA-logbook attribution, which
is partly redundant with the addon's own `operations.jsonl` audit; "security /
least-privilege" is illusory (addon is already root-on-HA via exec_shell +
config:rw, regardless of which HA user the token names); and naive adoption
**degrades UI capture** (screenshots render as this user → must mirror the
owner's theme/locale/default-dashboard forever). If ever revisited, do the
**split**: `ha_token` = `ha-ops-user` for actions, pass the **owner** LLAT to the
UI tools via their `access_token` param (add `ui.access_token` defaulting to
`ha.token`) — clean attribution without the profile-mirror tax. Not naive #2.
Approved-but-parked. Related: [[project_ui_suite_program]].

_(Native user-account-management — `haops_user_*` — **shipped v0.51.0**. The
`ha-ops-user` bootstrap it enabled is now mechanically possible; revisit only if
that account is ever pursued.)_

---

## Zigbee radio ops (first-class tools for coordinator-level work)

Moved here 2026-08-22 from `_gaps/session_gaps_2026-06-05.md`, where it sat as
a trailing FEATURE note. Not a gap — the user explicitly parked it ("wants this
in the haops implementation stream, NOT now"), so it is approved-in-principle
work awaiting a scope decision.

Three radio-level ops that ZHA and zha_toolkit do not cover for a **TI CC2652 /
zigpy-znp** coordinator, all done by hand in the 2026-06-05 session via
`exec_shell` plus a pip-installed `zigpy-znp` — **which is wiped on every addon
rebuild**, so none of it survives an update:

- coordinator firmware flash (`cc2538-bsl`) — kit vendored at
  `/config/zigbee_fw_flash/`
- energy scan (`zigpy_znp.tools.energy_scan`) — channel selection
- **channel change** (`ControllerApplication.move_network_to_channel`) —
  zha_toolkit's only channel service is `ezsp_set_channel`, which is
  EZSP/Silabs **only** and useless on znp

Proposed shape: `haops_zigbee_energy_scan`, `haops_zigbee_change_channel(target)`,
`haops_zigbee_network_backup` / `_restore`, each orchestrating the existing
`haops_system_core` stop → op → start (+ watchdog) flow.

**Open questions to resolve before building:**

- **Optional dependency, size-gated.** `zigpy-znp` pulls `zigpy` plus a few
  pure-Python deps (modest, no heavy C), but it must be an extra rather than a
  base-image dependency, and only after the image-size cost is measured. The
  image is already ~1.5 GB.
- **Radio-specific.** znp assumes TI; a Silabs stick needs `bellows`. Either
  abstract the radio layer or declare the assumption and pick the library at
  build/config time.
- **Scope call pending** — how much radio management belongs in an *ops* MCP
  server at all, versus staying as the `/config/zigbee_fw_flash/` kit.

**Two hard-won facts to keep** (both cost a wasted attempt in 2026-06-05):

- A standalone `move_network_to_channel(25)` **does** retune a running znp
  coordinator. The failure mode is *persistence*: the last line of that
  function is `await self.backups.create_backup()`, so an app with no
  `database_path` writes the new-channel backup to a throwaway store and ZHA
  reverts to its old `network_backups_v15` row on next start. Point
  `database_path` at `<config>/zigbee.db` and it persists. This is **not** a
  "needs a live-app tool" problem — that was a misdiagnosis.
- `zigpy.config` double-validation: pass a **raw dict** to
  `ControllerApplication.new(...)`. Pre-running `.SCHEMA()` makes the
  OTA-provider validator throw `'ZigpyOtaProvider' object has no attribute
  'get'` on the second pass.

Related: [[project_zigbee_coordinator_flash]], [[project_zigbee_channel_migration]].

---


## Fleet ops: move every ESPHome node from OTA password to OTA encryption

Not urgent, but every item below has a deadline. This is home-fleet work done
through ha-ops-mcp, not a code change in this repo. Found 2026-10-22 while
fixing the SG bedside lamp build (bslamp2 fork, ESPHome 2026.10).

**Scope.** `esphome config` was run on all 25 configs:

- SG: 17 configs, ESPHome 2026.10.0.
- PL: 8 configs, ESPHome 2026.9.1.

All 25 warn "'ota' password wastes significant flash and RAM". Every one already
has `api: encryption: key`, which OTA encryption reuses, so no new secret is needed.

**What it buys.**

- Encrypted uploads. With a password, the image goes in plain text, and the
  image contains the wifi credentials and the api key.
- One less secret, since `ota_password` is no longer used.
- About 3.5 KB of flash and about 60 B of RAM per node, according to ESPHome's
  own estimate (not measured). That only matters on the 1 MB ESP8266s.

**Recipe.** Each node needs two installs:

1. Migration install, sent once over the old plaintext path:
   ```yaml
   ota:
     - platform: esphome
       password: !secret ota_password
       encryption:
         allow_plaintext_upload: true
   ```
2. Final install: drop `password` and `allow_plaintext_upload`, leaving a bare
   `encryption:` that inherits the api key.

A bare `encryption:` on firmware older than 2026.9 makes the uploader refuse
("refusing to send the image in plaintext"). No harm is done, but the node
needs step 1 first.

**Where the `ota:` block lives.**

- Inline in the node yaml: 15 nodes. Edit them directly.
- Inside a package repo, passed in through the `ota_password` substitution.
  A change here needs a repo change plus a version bump, and every consumer
  picks it up.
  - `dude84/esphome-co2`: sg-co2-bedroom, sg-co2-livingroom, sg-co2-office,
    sg-co2-walkin.
  - `dude84/ESP32-CO2-LCD`: pl-co2-lcd-kitchen, sg-co2-lcd-office,
    pl-co2-lcd-livingroom.
  - `dude84/esphome-audio-sentinel`: sg-baby-audio-sentinel-s3.

**Deadlines found in the same scan.**

| What | Nodes | Breaks in |
|---|---|---|
| Password field redacted by the legacy substring heuristic (from the `ESP32-CO2-LCD` package) | the 3 CO2-LCD nodes | 2026.12.0 (heuristic removed) |
| `parse_esphome_version()`: use `cv.require_esphome_version` instead (bslamp2 fork, `components/xiaomi_bslamp2/__init__.py:53`) | sg-mi-bedside-lamp | 2027.2.0 |
| `rgb_order`: use `channel_colors: GRB` instead | sg-baby-audio-sentinel-s3, sg-electric-desk | 2027.3.0 |
| Plaintext fallback for an install without `ota: encryption:` | all | 2027.3.0 |

pl-ir-blaster-up fails config; that device is known dead, so skip it.

**Stages.**

1. **Canary:** sg-mi-bedside-lamp. Fix `parse_esphome_version` in the fork in
   the same pass.
2. **Simple SG inline nodes:** sg-ir-livingroom, sg-bambulamp-bedroom,
   sg-mi-desk-lamp-pro, sg-electric-desk (fix `rgb_order` too).
3. **Flash-tight ESP8266s:** sg-mi-desk-lamp-1 (esp8285) and
   smart-powerstrip-office (esp01_1m). Before installing, check fit with
   `haops_esphome_build` and `target_free_bytes`.
4. **SG package groups:** `esphome-co2`, then `ESP32-CO2-LCD`. The
   `ESP32-CO2-LCD` change also fixes the redaction warning. Do this before
   2026.12.
5. **PL:** 7 nodes, with no physical access if a flash fails. pl-smart-water-tank
   goes last, because its relays don't survive a reboot.
6. **Risky or offline nodes, done when in hand:**
   - sg-baby-audio-sentinel-s3: has had OTA brown-outs, so be ready for USB.
   - sg-co2-lcd-office: offline.
   - sg-microscope-led, sg-n20-motor, sg-bl-proxy-and-inkbird: never adopted.
