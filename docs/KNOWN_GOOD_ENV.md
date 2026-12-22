# Known-Good Environment Baseline

A snapshot of the **full client+server stack** versions at which the ha-ops-mcp ↔ Claude Code
connection is verified working end-to-end (connectivity + OAuth + all backends).

When the MCP connection breaks "for no reason", **diff the live environment against the most
recent baseline below** before chasing anything. Most "mystery" breakages are an environment
component updating underneath us — the classic being a **terminal-app update resetting macOS
Local Network permission** (see `CONNECTIVITY_TROUBLESHOOTING.md`).

Maintaining this file is an **agent routine, not a user chore** (see CLAUDE.md → "Known-good
environment baseline"). The agent appends a new row automatically — after cutting a release/tag,
or after confirming a clean `haops_self_check` following any environment change — by gathering the
versions and tying the row to the current git tag. **Keep old rows** — the history is the diff.

## Baselines

### `v0.66.15` — verified 2026-12-22 (**Singapore and Poland HA** — HA 2026.12.3)

Same stack as the 0.66.14 row below (HA 2026.12.3, Supervisor 2026.12.4, HAOS 18.4, MariaDB 11.8.9
schema 53; macOS 27.2.1, iTerm2 3.7.10, Bun 1.3.14, Node v26.15.0, Claude Code 2.1.355).

- **Singapore** and **Poland**: `haops_self_check` → `overall: ok`, `ha_ops_version: 0.66.15`;
  `haops_tools_check` → **`all_pass`, 17/17 groups** on both (marketplace: SG 24, PL 16 installed).
- `haops_marketplace_list(query="theme")` on PL still gives `local_path: null` for all 3 themes, as
  expected: they store neither `directory` nor `file_name`. The new `file_name` fallback is covered
  by tests only; no live theme has the field.
- Deltas since the last baseline: ha-ops-mcp 0.66.14 → **0.66.15**.

### `v0.66.14` — verified 2026-12-22 (**Singapore and Poland HA** — HA 2026.12.3)

Server side: HA Core **2026.12.3** on both, Supervisor **2026.12.4**, HAOS **18.4** amd64, MariaDB
**11.8.9** schema **53** on both. Client side: macOS **27.2.1**, iTerm2 **3.7.10**, Bun **1.3.14**,
Node **v26.15.0**, Claude Code **2.1.355**. Transport streamable-http + static Bearer token,
raw-IP URL.

- **Singapore**: `haops_self_check` → `overall: ok`, `ha_ops_version: 0.66.14`;
  `haops_tools_check` → **`all_pass`, 17/17 groups** (new `marketplace` group: 8281 repositories,
  24 installed), `in_window: true`.
- **Poland**: `haops_self_check` → `overall: ok`, `ha_ops_version: 0.66.14`;
  `haops_tools_check` → **`all_pass`, 17/17 groups** (`marketplace`: 8287 repositories, 16 installed).
- Live-verified new in 0.66.14: `haops_dashboard_resources` returns `source: websocket` on both
  (SG 15, PL 11 resources); `haops_marketplace_list` lists both instances' installed repos.
- Found live: Marketplace themes migrated from HACS store neither `directory` nor `file_name`
  (SG 3, PL 3), so their `local_path` is null and HA's own uninstall leaves their files.
- Deltas since the last baseline: ha-ops-mcp 0.66.13 → **0.66.14**; tools_check 16 → 17 groups.
- Not yet exercised live: `haops_marketplace_uninstall` (the one live uninstall today went through
  `haops_ws_command`).

### `v0.66.13` — verified 2026-12-22 (**Singapore and Poland HA** — HA 2026.12.3)

Server side: HA Core **2026.12.3** on both, Supervisor **2026.12.4**, HAOS **18.4** amd64, MariaDB
**11.8.9** schema **53** on both. Client side: macOS **27.2.1**, iTerm2 **3.7.10**, Bun **1.3.14**,
Node **v26.15.0**, Claude Code **2.1.355** (read from `~/.local/bin/claude`). Transport
streamable-http + static Bearer token, raw-IP URL.

- **Singapore**: `haops_self_check` → `overall: ok`, `ha_ops_version: 0.66.13`;
  `haops_tools_check` → **`all_pass`, 16/16 groups, 0 broken tools**, `in_window: true`.
- **Poland**: `haops_self_check` → `overall: ok`, `ha_ops_version: 0.66.13` (also after a Core
  restart). `haops_tools_check` not rerun on this build.
- Scale: Singapore has 2060 states, 3205 entities, 255 devices, 112 config entries and 3,870,296
  `states` rows.
- Deltas since the last baseline: ha-ops-mcp 0.66.12 → **0.66.13**, Claude Code 2.1.354 →
  **2.1.355**.
- Not yet exercised live: the 0.66.13 storage-key → url_path lookup in `haops_dashboard_diff`/`_patch`
  (every call since passed the url_path directly).

### `v0.66.12` — verified 2026-12-22 (**Singapore and Poland HA** — HA 2026.12.3)

Server side: HA Core **2026.12.3** on both, Supervisor **2026.12.4**, HAOS **18.4** amd64, MariaDB
**11.8.9** schema **53** on both. Client side: macOS **27.2.1**, iTerm2 **3.7.10**, Bun **1.3.14**,
Node **v26.15.0**, Claude Code **2.1.354** (read from `~/.local/bin/claude`). Transport
streamable-http + static Bearer token, raw-IP URL.

- **Both boxes** (2026-12-22):
  - `haops_self_check` → `overall: ok`, `ha_ops_version: 0.66.12`.
  - `haops_tools_check` → **`all_pass`, 16/16 groups, 0 broken tools**, `in_window: true`.
- Scale: Singapore has 2075 states, 3218 entities, 256 devices, 112 config entries and 3,857,346
  `states` rows. Poland has 1030 states, 1327 entities, 146 devices, 48 config entries and
  3,239,946 `states` rows.
- Deltas since the last baseline: HA Core 2026.12.2 → **2026.12.3**, ha-ops-mcp 0.66.11 →
  **0.66.12**, Claude Code 2.1.353 → **2.1.354**.
- Known issue on this build: `haops_dashboard_diff`/`_patch` accept the storage key
  (`new_dashboard`) for reads, but the token then fails to save ("Unknown config specified").
  Use the url_path (`new-dashboard`). Fixed in 0.66.13.

### `v0.66.11` — verified 2026-12-22 (**Singapore and Poland HA** — HA 2026.12.2)

Server side: HA Core **2026.12.2** on both, Supervisor **2026.12.4**, HAOS **18.4** amd64, MariaDB
**11.8.9** schema **53** on both. Client side: macOS **27.2.1**, iTerm2 **3.7.10**, Bun **1.3.14**,
Node **v26.15.0**, Claude Code **2.1.353** (read from `~/.local/bin/claude`). Transport
streamable-http + static Bearer token, raw-IP URL.

- **Both boxes** (Singapore checked 2026-12-19, Poland 2026-12-22):
  - `haops_self_check` → `overall: ok`, `ha_ops_version: 0.66.11`.
  - `haops_tools_check` → **`all_pass`, 16/16 groups, 0 broken tools**, `in_window: true`. The
    Zigbee group now reports the device table as `zigbee_devices_v17` (the 0.66.11 fix).
- Scale: Singapore has 2075 states, 3218 entities, 256 devices, 112 config entries and 3,883,285
  `states` rows. Poland has 1031 states, 1327 entities, 146 devices, 48 config entries and
  3,257,359 `states` rows.
- Deltas since the last baseline: Supervisor 2026.12.2 → **2026.12.4**, ha-ops-mcp 0.66.10 →
  **0.66.11**, iTerm2 3.7.9 → **3.7.10**, Node v26.14.0 → **v26.15.0**, Claude Code 2.1.346 →
  **2.1.353**.
- Known issue on this build: the first recorder query after an idle spell fails with "Lost connection
  to MySQL server" (no `pool_pre_ping`); a retry succeeds. Fixed in 0.66.12.
- Poland's Supervisor did not offer 0.66.11 until the Add-on Store was refreshed (⋮ → Check for
  updates).

### `v0.66.10` — verified 2026-12-14 (**Singapore and Poland HA** — HA 2026.12.2)

Server side: HA Core **2026.12.2** on both, Supervisor **2026.12.2**, HAOS **18.4** amd64, MariaDB
**11.8.9** schema **53** on both. Client side: macOS **27.2.1**, iTerm2 **3.7.9**, Bun **1.3.14**,
Node **v26.14.0**, Claude Code **2.1.346** (read from `~/.local/bin/claude`). Transport
streamable-http + static Bearer token, raw-IP URL.

- **Both boxes:**
  - `haops_self_check` → `overall: ok`, `ha_ops_version: 0.66.10`.
  - `haops_tools_check` → **`all_pass`, 16/16 groups, 0 broken tools**, `in_window: true`.
- Scale: Singapore has 2065 states, 3202 entities, 254 devices, 112 config entries and 3,954,699
  `states` rows. Poland has 1030 states, 1327 entities, 146 devices, 48 config entries and
  3,252,534 `states` rows.
- Deltas since the last baseline: HA Core 2026.12.0 → **2026.12.2** on both, Supervisor 2026.12.0 →
  **2026.12.2**, ha-ops-mcp 0.66.9 → **0.66.10**, Claude Code 2.1.337 → **2.1.346**.
- Incident this session: Singapore MCP failed with `EHOSTUNREACH` while `curl` got 401 and node/bun
  failed — Local Network Privacy (CONNECTIVITY_TROUBLESHOOTING #1) with **no iTerm2 version change**.
  Quitting and relaunching iTerm2 fixed it. Poland (`10.1.0.150`, routed, off-subnet) was unaffected.

### `v0.66.9` — verified 2026-12-05 (**Singapore and Poland HA** — HA 2026.12.0)

Server side: HA Core **2026.12.0** on both, Supervisor **2026.12.0**, HAOS **18.4** amd64, MariaDB
**11.8.9** schema **53** on both. Client side: macOS **27.2.1**, iTerm2 **3.7.9**, Bun **1.3.14**,
Node **v26.14.0**, Claude Code **2.1.337** (read from `~/.local/bin/claude`). Transport
streamable-http + static Bearer token, raw-IP URL. Checks ran on the deployed 0.66.8; 0.66.9 adds only the
sidebar auth fix and the window bump.

- **Both boxes:**
  - `haops_self_check` → `overall: ok`, `ha_ops_version: 0.66.8`.
  - `haops_tools_check` → **`all_pass`, 16/16 groups, 0 broken tools** (`in_window: false` on
    0.66.8 only because its window ends at 2026.11).
- Scale: Singapore has 2059 states, 3197 entities, 254 devices, 111 config entries and 4,165,759
  `states` rows. Poland has 1032 states, 1332 entities, 148 devices, 48 config entries and
  3,244,164 `states` rows.
- Deltas since the last baseline: HA Core → **2026.12.0** on both, Supervisor 2026.11.0 →
  **2026.12.0**, iTerm2 3.7.7 → **3.7.9**, Node v26.13.1 → **v26.14.0**, Claude Code 2.1.331 →
  **2.1.337**, `zigbee.db` `*_v16` → **`*_v17`**.

### `v0.66.8` — verified 2026-11-24 (**Singapore and Poland HA** — HA 2026.11.3 / 2026.11.2)

Server side: HA Core **2026.11.3** on Singapore and **2026.11.2** on Poland, Supervisor
**2026.11.0**, HAOS **18.4** amd64, MariaDB **11.8.9** schema **53** on both. Client side: macOS
**27.2.1**, iTerm2 **3.7.7**, Bun **1.3.14**, Node **v26.13.1**, Claude Code **2.1.331** (read from
`~/.local/bin/claude`). Transport streamable-http + static Bearer token, raw-IP URL.

- **Both boxes:**
  - `haops_self_check` → `overall: ok`, `ha_ops_version: 0.66.8`.
  - `haops_tools_check` → **`all_pass`, 16/16 groups, 0 broken tools**, `in_window: true`.
- Scale: Singapore has 2054 states, 3193 entities, 255 devices, 111 config entries and 4,452,191
  `states` rows. Poland has 1020 states, 1320 entities, 145 devices, 48 config entries and
  3,233,618 `states` rows.
- Deltas since the last baseline: Singapore HA Core 2026.11.1 → **2026.11.3**, Poland HA Core
  2026.11.0 → **2026.11.2**, ha-ops-mcp 0.66.7 → **0.66.8**, Supervisor 2026.10.5 → **2026.11.0**,
  Poland MariaDB 11.4.10 → **11.8.9**, macOS 27.2 → **27.2.1**, Node v26.13.0 → **v26.13.1**,
  Claude Code 2.1.322 → **2.1.331**.

### `v0.66.7` — verified 2026-11-11 (**Singapore and Poland HA** — HA 2026.11 update)

Server side: HA Core **2026.11.1** on Singapore and **2026.11.0** on Poland, Supervisor
**2026.10.5**, HAOS **18.4** amd64, schema **53**. MariaDB **11.8.9** on Singapore, **11.4.10** on
Poland. Client side: macOS **27.2**, iTerm2 **3.7.7**, Bun **1.3.14**, Node **v26.13.0**, Claude Code
**2.1.322** (read from `~/.local/bin/claude`). Transport streamable-http + static Bearer token,
raw-IP URL.

- **Both boxes:**
  - `haops_self_check` → `overall: ok`, `ha_ops_version: 0.66.7`.
  - `haops_tools_check` → **`all_pass`, 16/16 groups, 0 broken tools** (`in_window: false` before
    the compat bump to 2026.11).
- Scale: Singapore has 2067 states, 3215 entities, 256 devices, 111 config entries and 5,097,975
  `states` rows. Poland has 1036 states, 1326 entities, 145 devices, 48 config entries and
  3,267,299 `states` rows.
- Deltas since the last baseline: HA Core 2026.10.4 → **2026.11.x**, ha-ops-mcp 0.66.5 →
  **0.66.7**, Singapore MariaDB 11.4.10 → **11.8.9**, macOS 27.0.1 → **27.2**, iTerm2 3.7.6 →
  **3.7.7**, Node v26.12.0 → **v26.13.0**, Claude Code 2.1.314 → **2.1.322**.

### `v0.66.5` — verified 2026-10-31 (**Singapore and Poland HA** — HAOS 18.4 + Supervisor 2026.10.5)

Server side: HA Core **2026.10.4** (unchanged), Supervisor **2026.10.5**, HAOS **18.4** amd64,
MariaDB **11.4.10** schema **53**. Client side: macOS **27.0.1**, iTerm2 **3.7.6**, Bun
**1.3.14**, Node **v26.12.0**, Claude Code **2.1.314** (read from `~/.local/bin/claude`, which
bypasses the broken `cc-wrapper` shim). Transport streamable-http + static Bearer token, raw-IP URL.

- **Both boxes:**
  - `haops_self_check` → `overall: ok`, `ha_ops_version: 0.66.5`.
  - `haops_tools_check` → **`all_pass`, 16/16 groups, 0 broken tools**, `in_window: true`.
  - `haops_config_validate` → `valid: true`.
- Note: both MCP sessions were refused (ECONNREFUSED) while the hosts rebooted into HAOS 18.4.
  Claude Code did not reconnect on its own; a manual `/mcp` reconnect fixed it. No server change was needed.
- Scale: Singapore has 2022 states, 3140 entities, 249 devices, 109 config entries and 5,706,909
  `states` rows. Poland has 1029 states, 1317 entities, 140 devices, 48 config entries and
  3,779,283 `states` rows.
- Deltas since the last baseline: HAOS 18.3 → **18.4**, Supervisor 2026.10.3 → **2026.10.5**,
  Claude Code 2.1.310 → **2.1.314**.

### `v0.66.5` — verified 2026-10-26 (**Singapore and Poland HA** — config_validate over REST, batch chaining, add-on option masking)

Server side unchanged from the 2026-10-25 row: HA Core **2026.10.4**, Supervisor **2026.10.3**,
HAOS **18.3** amd64, MariaDB **11.4.10** schema **53**. Client side: macOS **27.0.1**, iTerm2
**3.7.6**, Bun **1.3.14**, Node **v26.12.0**; Claude Code not re-read (`claude --version` hit a
broken local `cc-wrapper` shim), last known **2.1.310**. Transport streamable-http + static Bearer
token, raw-IP URL.

- **Singapore:**
  - `haops_self_check` → `overall: ok`, `ha_ops_version: 0.66.5`.
  - `haops_tools_check` → **`all_pass`, 16/16 groups, 0 broken tools**, `in_window: true`; the new
    `rest_api.check_config_route` probe passes (405 on GET).
  - `haops_config_validate` → `valid: true` (first working run since HA 2026.9.2).
  - `haops_addon_info` → `ha_token`/`auth_token` and MariaDB `logins[].password` come back
    `***masked***`; empty `db_url` stays visible.
  - Scale: 2023 states, 3140 entities, 249 devices, 109 config entries (12 removable), 6,061,750
    `states` rows, 433 `statistics_meta`, refindex 3613/5595, 30 Zigbee devices, 17 ESPHome
    configs, 14 add-ons, 6 users.
- **Poland:**
  - `self_check` → `overall: ok`, `ha_ops_version: 0.66.5`.
  - `tools_check` → **`all_pass` 16/16**, `check_config_route` ok, `in_window: true`.
  - `config_validate` → `valid: true`; `addon_info` masks `ha_token`/`auth_token`.
  - Scale: 1077 states, 1365 entities, 142 devices, 50 config entries (11 removable), 3,746,934
    `states` rows, refindex 1630/2759, 23 Zigbee devices, 8 ESPHome configs, 13 add-ons, 5 users.
- Deltas since the last baseline: ha-ops-mcp 0.66.4 → **0.66.5**; Playwright exclusion dropped
  from the Dockerfile (image now takes the latest Playwright, 1.64.x).

### `v0.66.4` — verified 2026-10-25 (**Singapore and Poland HA** — HA 2026.10.4 patch update)

Server side: HA Core **2026.10.4**, Supervisor **2026.10.3**, HAOS **18.3** amd64, MariaDB
**11.4.10** schema **53**. Client side unchanged from the 2026-10-24 row: Claude Code **2.1.310**,
macOS **27.0.1** (build 26A434), iTerm2 **3.7.6**, Bun **1.3.14**, Node **v26.12.0**. Transport
streamable-http + static Bearer token, raw-IP URL.

- **Singapore:**
  - `haops_self_check` → `overall: ok`, `ha_ops_version: 0.66.4`.
  - `haops_tools_check` → **`all_pass`, 16/16 groups, 0 broken tools**, `in_window: true`.
  - Scale: 2022 states, 3140 registry entities, 249 devices, 109 config entries (12 removable),
    6,158,696 `states` rows, 433 `statistics_meta`, refindex 3613 nodes / 5595 edges, 30 Zigbee
    devices (`*_v15`), 17 ESPHome node configs, 14 add-ons, 6 users.
- **Poland:**
  - `self_check` → `overall: ok`, `ha_ops_version: 0.66.4`.
  - `tools_check` → **`all_pass` 16/16**, `in_window: true`.
  - Scale: 1077 states, 1365 entities, 142 devices, 50 config entries (11 removable), 3,742,578
    `states` rows, refindex 1630/2759, 23 Zigbee devices, 8 ESPHome configs, 13 add-ons, 5 users.
- The first `haops_system_info` on **both** instances returned `database: {"error": "Could not
  connect to database"}`, while `tools_check` run alongside it reported the DB healthy. A retry
  after `self_check` came back clean (MariaDB 11.4.10, schema 53). This is the same
  stale-pooled-connection symptom as on the v0.65.1 row, now seen on both hosts at once after the
  HA restart.
- `haops_config_validate` still fails on both with `config/check_config` → `Unknown command`.
- Deltas since the last baseline: HA Core 2026.10.3 → **2026.10.4**. compat.py unchanged: the
  2026.10 window already covers the patch.

### `v0.66.4` — verified 2026-10-24 (**Singapore and Poland HA** — HA 2026.10.3 patch update)

Server side: HA Core **2026.10.3**, Supervisor **2026.10.3**, HAOS **18.3** amd64, MariaDB
**11.4.10** schema **53**. Client side: Claude Code **2.1.310**, macOS **27.0.1** (build 26A434),
iTerm2 **3.7.6**, Bun **1.3.14**, Node **v26.12.0**. Transport streamable-http + static Bearer
token, raw-IP URL.

- **Singapore:**
  - `haops_self_check` → `overall: ok`, `ha_ops_version: 0.66.4`.
  - `haops_tools_check` → **`all_pass`, 16/16 groups, 0 broken tools**, `in_window: true`.
  - Scale: 2019 states, 3140 registry entities, 249 devices, 109 config entries (12 removable),
    6,256,261 `states` rows, 433 `statistics_meta`, refindex 3613 nodes / 5595 edges, 30 Zigbee
    devices (`*_v15`), 17 ESPHome node configs, 14 add-ons, 6 users.
- **Poland:**
  - `self_check` → `overall: ok`, `ha_ops_version: 0.66.4`.
  - `tools_check` → **`all_pass` 16/16**, `in_window: true`. The first call ended in a client-side
    `ECONNRESET`; the immediate retry passed, and SG was unaffected.
  - Scale: 1076 states, 1365 entities, 142 devices, 50 config entries, 3,740,912 `states` rows,
    refindex 1630/2759, 23 Zigbee devices, 8 ESPHome configs, 13 add-ons, 5 users.
- `haops_config_validate` still fails on both with `config/check_config` → `Unknown command`.
- Deltas since the last baseline: HA Core 2026.10.2 → **2026.10.3**, Claude Code 2.1.308 →
  **2.1.310**. compat.py unchanged: the 2026.10 window already covers the patch.

### `v0.66.4` — verified 2026-10-22 (**Singapore and Poland HA** — ESPHome node-discovery fix)

Server side: HA Core **2026.10.2**, Supervisor **2026.10.3**, HAOS **18.3** amd64, MariaDB
**11.4.10** schema **53**. ESPHome add-on: **2026.10.0** on Singapore, **2026.9.1** on Poland.
Client side: Claude Code **2.1.308**, macOS **27.0.1**, iTerm2 **3.7.6**, Bun **1.3.14**, Node
**v26.12.0**. Transport streamable-http + static Bearer token, raw-IP URL.

- **Singapore:**
  - `haops_self_check` → `overall: ok`, `ha_ops_version: 0.66.4`.
  - `haops_tools_check` → **`all_pass`, 16/16 groups**, `in_window: true`.
  - Scale: 2019 states, 3140 registry entities, 249 devices, 6,422,041 `states` rows, and
    17 ESPHome node configs, up from 16. The new one is `sg-mi-bedside-lamp`, a
    packages-only config that the old parser skipped; `haops_esphome_status` now maps it to
    its HA device.
- **Poland:**
  - `self_check` → `overall: ok`, `ha_ops_version: 0.66.4`.
  - `tools_check` → **`all_pass` 16/16**.
  - Scale: 1077 states, 1365 entities, 142 devices, 3,732,755 `states` rows,
    8 ESPHome configs.
- Client deltas since the last baseline:
  - Claude Code 2.1.302 → **2.1.308**
  - iTerm2 3.7.3 → **3.7.6**
  - Node v26.5.0 → **v26.12.0**
  - Supervisor 2026.10.2 → **2026.10.3**

### `v0.66.3` — verified 2026-10-17 (**Singapore and Poland HA** — HA 2026.10.2 patch update)

Server side: HA Core **2026.10.2**, Supervisor **2026.10.2**, HAOS **18.3** amd64, MariaDB
**11.4.10** schema **53**, Docker socket present (20 containers, all running). Client side: Claude
Code **2.1.302**, macOS **27.0.1** (build 26A434), iTerm2 **3.7.3**, Bun **1.3.14**, Node
**v26.5.0**. Transport streamable-http + static Bearer token, raw-IP URL.

- `haops_self_check` → `overall: ok`, `ha_ops_version: 0.66.3`.
- `haops_tools_check` → **`all_pass`, 16/16 groups, 0 broken tools**, `in_window: true`. Live
  scale: 2020 states, 3138 registry entities, 249 devices, 109 config entries (12 removable),
  6,908,474 `states` rows, 431 `statistics_meta`, refindex 3612 nodes / 5586 edges, 30 Zigbee
  devices (`*_v15`), 16 ESPHome node configs, 14 add-ons, 6 users.
- `haops_config_validate` still fails with `config/check_config` → `Unknown command`.
- **Poland**, same day: HA 2026.10.2, Supervisor 2026.10.2, HAOS 18.3, MariaDB 11.4.10 schema 53.
  `self_check` → `overall: ok`, `ha_ops_version: 0.66.3`; `tools_check` → **`all_pass` 16/16**,
  `in_window: true`. Scale: 1076 states, 1365 registry entities, 142 devices, 50 config entries,
  3,718,824 `states` rows, refindex 1630/2759, 23 Zigbee devices, 8 ESPHome configs, 13 add-ons.
  `config/check_config` → `Unknown command` there too. First Poland run on any 2026.10 release.
- Client deltas since the last baseline: Claude Code 2.1.296 → **2.1.302**, Supervisor 2026.09.3 →
  **2026.10.2**. compat.py unchanged: the 2026.10 window already covers the patch.

### `v0.66.0` → certified `v0.66.1` — verified 2026-10-12 (**Singapore HA** — first baseline on HA 2026.10.1)

Server side: HA Core **2026.10.1**, Supervisor **2026.09.3**, HAOS **18.3** amd64, HA bundled Python
**3.14.6**, MariaDB **11.4.10** schema **53**, Docker socket present (20 containers, all running).
Client side: Claude Code **2.1.296**, macOS **27.0.1** (build 26A434, Darwin 27.0.0), iTerm2
**3.7.3**, Bun **1.3.14**, Node **v26.5.0**. Transport streamable-http + static Bearer token,
raw-IP URL.

- `haops_self_check` → `overall: ok`, `ha_ops_version: 0.66.0`.
- `haops_tools_check` → **`all_pass`, 16/16 groups, 0 broken tools**. Live scale: 1953 states, 3071
  registry entities, 246 devices (0 child devices), 108 config entries (12 removable),
  **7,216,172 `states` rows**, 425 `statistics_meta`, refindex 3540 nodes / 5454 edges, 30 Zigbee
  devices (`*_v15`), 16 ESPHome node configs, 14 add-ons, 6 users. docker `disk_usage`: images
  9.2 GB, ~0.94 GB reclaimable, 0 dangling.
- Device registry is now **3.4** (`child_devices` list) — `all_pass` did not catch that the file
  loader ignored it; fixed in 0.66.1. See `HA_COMPATIBILITY.md`.
- Client deltas since the last baseline: macOS 26.6.2 → **27.0.1**, iTerm2 3.6.11 → **3.7.3**.
  The iTerm update did not drop the Local Network grant this time — the MCP connection held.
- `haops_system_info` reported `database: Could not connect` once while `self_check` and
  `tools_check` read MariaDB fine moments later — the known stale-pooled-connection blip, not a fault.
- Poland not re-run on 2026.10 in this pass.

- **Deployed as v0.66.3** (2026-10-13). 0.66.1 and 0.66.2 never deployed: the on-host image build
  failed on Playwright 1.63.0's broken Chrome download, so 0.66.3 builds with `playwright!=1.63.0`
  and the image carries Playwright **1.62.0**. `self_check` → `overall: ok`, `ha_ops_version: 0.66.3`.
  `tools_check` → **`all_pass` 16/16**, `in_window: true`, `ui.browser_available: true`. Live scale:
  1955 states, 3072 registry entities, 246 devices, 7,149,602 `states` rows, refindex 3541/5457.

### `v0.65.1` → certified `v0.66.0` — verified 2026-09-03 (**Singapore HA** — first baseline on HA 2026.9.0)

Server side: HA Core **2026.9.0**, Supervisor **2026.08.0**, HAOS **18.2** amd64, HA bundled Python
**3.14.6**, MariaDB **11.4.10** schema **53**, Docker socket present (20 containers, all running).
Client side: Claude Code **2.1.259**, macOS **26.6.2** (build 25G83, Darwin 25.6.0), iTerm2
**3.6.11**, Bun **1.3.14**, Node **v26.5.0**. Transport streamable-http + static Bearer token,
raw-IP URL.

- `haops_self_check` → `overall: ok`, `ha_ops_version: 0.65.1` (the running addon; the compat
  constants certifying 2026.9 ship as 0.66.0).
- `haops_tools_check` → **`all_pass`, 16/16 groups, 0 broken tools**. Live scale: 1993 states, 3050
  registry entities, 246 devices, 108 config entries (12 removable), **8,819,661 `states` rows**,
  1340 `statistics_meta`, refindex 3519 nodes / 5427 edges, 30 Zigbee devices (`*_v15` tables), 16
  ESPHome node configs, 14 add-ons, 6 users. docker `disk_usage`: images 9.2 GB, ~0.93 GB
  reclaimable, 0 dangling.
- **First baseline on HA 2026.9.0.** All 8 of its breaking changes are integration-level and none
  touches this server's API surface — see the 2026.9 section of `HA_COMPATIBILITY.md`. Recorder
  schema held at 53 and the bundled Python stayed on 3.14, both checked explicitly because HA does
  not reliably announce either.
- The instance was given time to settle before the suite ran, per the v0.64.1 note below — counts
  came back at pre-upgrade levels (1993 states / 51 automations).

- **Re-verified on HA 2026.9.1 at addon v0.66.0** (2026-09-09, same git tag `v0.66.0`): `self_check`
  → `overall: ok`, `tools_check` → `all_pass` 16/16 again. Deltas from the row above: HA Core
  2026.9.0 → **2026.9.1**, Supervisor 2026.08.0 → **2026.09.0**, deployed addon 0.65.1 → **0.66.0**,
  Claude Code 2.1.259 → **2.1.265**. Unchanged: HAOS 18.2, MariaDB 11.4.10 schema **53**, 20/20
  containers, macOS 26.6.2, iTerm2 3.6.11, Bun 1.3.14, Node v26.5.0. Live scale drifted only as
  expected (1994 states, **8,585,228 `states` rows** after purge, 3519 refindex nodes). No separate
  row — an HA patch bump inside the certified 2026.9 window, so `compat.py` stays at 2026.9.0.

- **Re-verified on HA 2026.9.2 at addon v0.66.0** (2026-09-13, same git tag `v0.66.0`): `self_check`
  → `overall: ok`, `tools_check` → **`all_pass` 16/16**, 0 broken tools. Deltas from the bullet
  above: HA Core 2026.9.1 → **2026.9.2**, Claude Code 2.1.265 → **2.1.269**. Unchanged: deployed
  addon **0.66.0**, Supervisor **2026.09.0**, HAOS 18.2, MariaDB 11.4.10 schema **53**, 20/20
  containers, macOS 26.6.2 (25G83, Darwin 25.6.0), iTerm2 3.6.11, Bun 1.3.14, Node v26.5.0. Live
  scale: 1890 states, 3051 registry entities, 246 devices, 108 config entries (12 removable),
  **8,495,683 `states` rows**, 1340 `statistics_meta`, refindex 3520 nodes / 5429 edges, 30 Zigbee
  devices, 16 ESPHome node configs, 14 add-ons, 6 users. docker `disk_usage`: images 11.5 GB,
  ~0.93 GB reclaimable, 0 dangling. No separate row — HA patch bump inside the certified 2026.9
  window, `compat.py` stays at 2026.9.0.

- **Re-verified on HA 2026.9.3 at addon v0.66.0** (2026-09-19, same git tag `v0.66.0`): `self_check`
  → `overall: ok`, `tools_check` → **`all_pass` 16/16**, 0 broken tools. Deltas from the bullet
  above: HA Core 2026.9.2 → **2026.9.3**, Supervisor 2026.09.0 → **2026.09.2**, Claude Code 2.1.269
  → **2.1.276**. Unchanged: deployed addon **0.66.0**, MariaDB 11.4.10 schema **53**, 20/20
  containers, macOS 26.6.2 (25G83, Darwin 25.6.0), iTerm2 3.6.11, Bun 1.3.14, Node v26.5.0. Live
  scale: 1995 states, 3065 registry entities, 246 devices, 108 config entries (12 removable),
  **8,410,546 `states` rows**, **420 `statistics_meta`** (was 1340 — the 2026-09-17 orphan cleanup
  cleared 921 ids), refindex 3534 nodes / 5447 edges, 30 Zigbee devices, 16 ESPHome node configs,
  14 add-ons, 6 users. docker `disk_usage`: images 9.3 GB, ~0.93 GB reclaimable, 0 dangling. No
  separate row — HA patch bump inside the certified 2026.9 window, `compat.py` stays at 2026.9.0.
- **An HAOS update splits the version in two until the host reboots.** Caught on Singapore here:
  `update.home_assistant_operating_system_update` reported installed **18.3**, state `off` (nothing
  pending), while Supervisor's own `supervisor_info` still reported `hassos_version: 18.2` — and
  Poland, updated in the same window but already rebooted, reported **18.3** from both. A host
  reboot closed the gap: Singapore's `supervisor_info` then read **18.3** and `tools_check` returned
  `all_pass` 16/16 again. Read the Supervisor value as what is *running* and the update entity as
  what is *on disk*; while they disagree, the reboot is still owed. The reboot itself is also
  distinguishable from a mid-boot instance — it refuses the socket outright
  (`Unable to connect`), where a booting instance answers HTTP with zeroed counts (see above).

- **Re-verified on HA 2026.9.4 at addon v0.66.0** (2026-09-28, same git tag `v0.66.0`):
  `tools_check` → **`all_pass` 16/16**, 0 broken tools. Deltas from the 2026.9.3 bullet: HA Core
  → **2026.9.4**, Claude Code 2.1.276 → **2.1.283**, **macOS 26.6.2 → 27.0 (26A428)**, **iTerm2
  3.6.11 → 3.7.3**. Unchanged: addon **0.66.0**, HAOS **18.3**, Supervisor **2026.09.2**, MariaDB
  11.4.10 schema **53**, 20/20 containers. Live scale: 1995 states, 3065 registry entities, 246
  devices, 108 config entries (12 removable), **7,998,050 `states` rows**, 420 `statistics_meta`,
  refindex 3534 / 5447, 30 Zigbee, 16 ESPHome, 14 add-ons, 6 users. `config/check_config` still
  `Unknown command`. No separate row — patch bump inside the 2026.9 window, `compat.py` unchanged.
- **Local Network Privacy struck again — and this time it only hit one instance.** After the
  macOS 27.0 + iTerm2 3.7.3 upgrades, `ha-ops-sg` failed to connect with `EHOSTUNREACH` while
  `ha-ops-pl` kept working. `curl` to the same `10.0.0.150:8901/mcp` returned `401` and HA's
  `:8123` returned `200`, ping 4 ms — the textbook LNP signature from
  `CONNECTIVITY_TROUBLESHOOTING.md`. The asymmetry is the new lesson: LNP only gates the **local
  subnet**. Singapore (`10.0.0.150`) is on-link from this Mac; Poland (`10.1.0.150`) is routed, so
  LNP never applies to it. **One instance down + the other fine is not evidence against LNP.** Fix
  was the usual: grant Local Network to iTerm, then `/mcp` → reconnect (the session holds the
  failed connection until reconnected).
- **Mid-restart reads look like a dead instance, not a slow one.** Both instances were caught
  mid-upgrade on the first attempt: Singapore's `haops_system_info` returned `entity_count: 0`,
  empty `domain_counts` and `database: {"error": "Could not connect to database"}` while still
  reporting the new `ha_version`, and Poland failed outright with
  `Cannot connect to host homeassistant:8123 ... Connect call failed ('172.30.32.1', 8123)`. Both
  are boot-order artifacts, distinct from the stale-pooled-connection symptom below. Wait for
  `/api/` to answer on both hosts plus ~45 s of settle before running the suite, or the counts in
  the baseline row will be garbage.

### `v0.65.1` → certified `v0.66.0` — verified 2026-09-03 (**Poland HA** — HA 2026.9.0)

Server side: HA Core **2026.9.0**, Supervisor **2026.08.0**, HAOS **18.2** amd64, MariaDB
**11.4.10** schema **53**, Docker socket present (18 containers, all running). Client side identical
to the Singapore row above. Transport streamable-http + static Bearer token, raw-IP URL.

- `haops_self_check` → `overall: ok`, `ha_ops_version: 0.65.1`.
- `haops_tools_check` → **`all_pass`, 16/16 groups, 0 broken tools**. Live scale: 1096 states, 1359
  registry entities, 142 devices, 50 config entries (11 removable), **2,748,689 `states` rows**, 241
  `statistics_meta`, refindex 1624 nodes / 2749 edges, 23 Zigbee devices, 8 ESPHome node configs, 13
  add-ons, 5 users.
- **`haops_system_info` reported `database: {"error": "Could not connect to database"}` once**,
  immediately before a `haops_self_check` on the same instance returned the DB healthy (MariaDB
  11.4.10, schema 53). Same stale-pooled-connection symptom already noted on the v0.37.0 row below,
  seen here through `system_info` rather than `self_check`. It recovers on retry — do not read a
  single DB error after an idle period as a real outage.

- **Re-verified on HA 2026.9.1 at addon v0.66.0** (2026-09-09): `self_check` → `overall: ok`,
  `tools_check` → `all_pass` 16/16. Deltas from the row above: HA Core 2026.9.0 → **2026.9.1**,
  deployed addon 0.65.1 → **0.66.0**, Claude Code 2.1.259 → **2.1.265**. Supervisor stayed on
  **2026.08.0** here while Singapore moved to 2026.09.0 — the two instances are not in lockstep, so
  read the Supervisor version per instance. MariaDB 11.4.10 schema **53**, 18/18 containers. Live
  scale: 1097 states, 1363 registry entities, **2,936,746 `states` rows**, 241 `statistics_meta`,
  refindex 1628 nodes / 2757 edges, 23 Zigbee devices, 8 ESPHome nodes, 13 add-ons, 5 users. The
  stale-DB-connection symptom noted above did **not** recur this time.

- **Re-verified on HA 2026.9.2 at addon v0.66.0** (2026-09-13): `self_check` → `overall: ok`,
  `tools_check` → **`all_pass` 16/16**. Deltas from the bullet above: HA Core 2026.9.1 →
  **2026.9.2**, Supervisor 2026.08.0 → **2026.09.0** (PL has now caught up with Singapore — both
  instances are on the same Supervisor for the first time since 2026-09-03), Claude Code 2.1.265 →
  **2.1.269**. Unchanged: deployed addon **0.66.0**, HAOS 18.2, MariaDB 11.4.10 schema **53**, 18/18
  containers, macOS 26.6.2 (25G83, Darwin 25.6.0), iTerm2 3.6.11, Bun 1.3.14, Node v26.5.0. Live
  scale: 1096 states, 1363 registry entities, 142 devices, 50 config entries (11 removable),
  **3,051,080 `states` rows**, 241 `statistics_meta`, refindex 1628 nodes / 2757 edges, 23 Zigbee
  devices, 8 ESPHome nodes, 13 add-ons, 5 users. No separate row — HA patch bump inside the
  certified 2026.9 window, `compat.py` unchanged.

- **Re-verified on HA 2026.9.3 at addon v0.66.0** (2026-09-19): `self_check` → `overall: ok`,
  `tools_check` → **`all_pass` 16/16**. Deltas from the bullet above: HA Core 2026.9.2 →
  **2026.9.3**, HAOS 18.2 → **18.3**, Supervisor 2026.09.0 → **2026.09.2**, Claude Code 2.1.269 →
  **2.1.276**. Unchanged: deployed addon **0.66.0**, MariaDB 11.4.10 schema **53**, 18/18
  containers, macOS 26.6.2 (25G83, Darwin 25.6.0), iTerm2 3.6.11, Bun 1.3.14, Node v26.5.0. Live
  scale: 1097 states, 1363 registry entities, 142 devices, 50 config entries (11 removable),
  **3,248,789 `states` rows**, 241 `statistics_meta`, refindex 1628 nodes / 2757 edges, 23 Zigbee
  devices, 8 ESPHome nodes, 13 add-ons, 5 users. Poland had already completed the HAOS 18.3 reboot
  when this ran; Singapore had not — see the note on the Singapore bullet above. No separate row — HA patch bump inside the
  certified 2026.9 window, `compat.py` unchanged.
- **`haops_config_validate` is broken here too**, identically: `Command config/check_config failed:
  Unknown command.` Both instances, same release — not a per-instance fault.

- **Re-verified on HA 2026.9.4 at addon v0.66.0** (2026-09-28): `tools_check` → **`all_pass`
  16/16** on the second run. The first run failed the `database` group only, on `basic_query`
  (`Lost connection to MySQL server during query ([Errno 104] Connection reset by peer)` at `SET
  SESSION TRANSACTION READ ONLY`) while the other three DB subtests in the same run passed — the
  stale-pooled-connection symptom above, not a regression. Deltas: HA Core → **2026.9.4**, Claude
  Code → **2.1.283**, macOS → **27.0**, iTerm2 → **3.7.3**. Unchanged: HAOS 18.3, Supervisor
  2026.09.2, MariaDB 11.4.10 schema **53**, 18/18 containers. Live scale: 1096 states, 1363
  registry entities, 142 devices, 50 config entries, **3,532,973 `states` rows**, 241
  `statistics_meta`, 23 Zigbee, 8 ESPHome, 13 add-ons, 5 users. `config/check_config` still gone.

### `v0.64.1` — verified 2026-08-22 (**Singapore HA** — HA 2026.8.3 + config-entry flow tools)

Server side: HA Core **2026.8.3**, Supervisor **2026.07.5**, HAOS **18.2** amd64, MariaDB
**11.4.10** schema **53**, Docker socket present (21 containers, 20 running). Client side: Claude
Code **2.1.239**, macOS **26.5.2** (build 25F84, Darwin 25.5.0), iTerm2 **3.6.11**, Bun **1.3.14**,
Node **v26.5.0**. Transport streamable-http + static Bearer token (`auth_mode: token`,
`token_source: configured`), raw-IP URL.

- `haops_self_check` → `overall: ok`, `ha_ops_version: 0.64.1`.
- `haops_tools_check` → **`all_pass`, 16/16 groups, 0 broken tools** — first baseline with the
  `config_flow` group (`POST /api/config/config_entries/flow` probed with an un-creatable handler,
  plus the WS `config_entries/flow/progress` listing). Live scale: 1969 states, 3026 registry
  entities, 247 devices, 106 config entries (12 removable), **9,279,803 `states` rows**, refindex
  3493 nodes / 5400 edges, 30 Zigbee devices, 15 ESPHome node configs. docker `disk_usage`: images
  9.0 GB, ~0.93 GB cache reclaimable, 0 dangling.
- **First baseline on HA 2026.8.3.** `BUILT_AGAINST_HA` bumped to match. Release notes carry no
  changes to the WS command set, `.storage` schemas, recorder schema, or the REST endpoints we use
  — integration-level fixes only. Entity/automation counts returned to exactly pre-upgrade levels
  (1969 / 50) once the instance settled; they read 1604 / 0 mid-boot, so **let an instance settle
  before trusting any count or `tools_check` after an HA upgrade**.
- 90 tools. One pending config flow existed during verification (an `espsomfy_rts` zeroconf
  discovery) — `flow_progress` reporting `pending_flows: 1` is a healthy pass, not a problem.
- **Re-verified at v0.64.3** (same day, same HA / client stack): `all_pass` 16/16 again on both
  instances, `built_against_ha` now equal to live (2026.8.3). No separate row — the only delta from
  the rows above is the addon patch version. 0.64.2 was never deployed: the self-update path could
  not fire it (see the v0.64.3 CHANGELOG entry), so both instances went 0.64.1 → 0.64.3 via the UI.

### `v0.64.1` — verified 2026-08-22 (**Poland HA** — HA 2026.8.3)

Server side: HA Core **2026.8.3**, Supervisor **2026.07.5**, HAOS **18.2** amd64, MariaDB
**11.4.10** schema **53**, Docker socket present (19 containers, all running). Client side
identical to the Singapore row above. Transport streamable-http + static Bearer token, raw-IP URL.

- `haops_self_check` → `overall: ok`, `ha_ops_version: 0.64.1`.
- `haops_tools_check` → **`all_pass`, 16/16 groups, 0 broken tools**. Live scale: 1093 states,
  1356 registry entities, 142 devices, 50 config entries (11 removable), **2,368,386 `states`
  rows**, refindex 1621 nodes / 2750 edges, 23 Zigbee devices, 8 ESPHome node configs.
- Entity count settled at 1093 (was 1094 pre-upgrade — one entity gone, not investigated;
  automations unchanged at 30). Mid-boot it read 924, same settle-first caveat as above.

### `v0.62.2` — verified 2026-08-24 (**Singapore HA** — static Bearer token auth + concurrency hardening)

Server side: HA Core **2026.8.2**, Supervisor **2026.07.5**, HAOS **18.2** amd64, MariaDB
**11.4.10** schema **53**, Docker socket present (21 containers, 20 running). Client side: Claude
Code **2.1.235+** (post-OAuth-TLS-guard), macOS. Transport **streamable-http + static Bearer
token** (`auth_mode: token`), **raw-IP URL** `http://10.0.0.150:8901/mcp` with
`Authorization: Bearer` header — first baseline off OAuth and off the mDNS-hostname requirement.

- `haops_self_check` → `overall: ok`, `ha_ops_version: 0.62.2`.
- `haops_auth_status` → `mode: token`, `token_source: configured` (generated token was prefilled
  into the addon Configuration by run.sh, v0.62.1).
- `haops_tools_check` → **`all_pass`, 15/15 groups, 0 broken tools**. Live scale: 1962 states,
  3020 registry entities, 247 devices, 104 config entries (12 removable), **9,156,990 `states`
  rows**, refindex 3485 nodes / 5398 edges. docker `disk_usage`: images 9.0 GB, ~0.93 GB cache
  reclaimable, 0 dangling.
- Auth migration verified end-to-end: OAuth token expired (renewal blocked by the client TLS
  guard), re-added the server with the Bearer header over a raw IP, 87 tools reconnected. IP URL
  works because the header suppresses OAuth discovery + resource matching.
- SSE transport deprecated this release (warned, removal next minor); this baseline is
  streamable-http.

### `v0.62.2` — verified 2026-08-24 (**Poland HA** — token auth, second instance migrated)

Server side: HA Core **2026.8.2**, Supervisor **2026.07.5**, HAOS **18.2** amd64, MariaDB
**11.4.10** schema **53**, Docker socket present (19 containers, all running). Transport
streamable-http + static Bearer token (`auth_mode: token`, `token_source: configured`).

- `haops_self_check` → `overall: ok`, `ha_ops_version: 0.62.2`.
- `haops_tools_check` → **`all_pass`, 15/15 groups, 0 broken tools**. Live scale: 1094 states,
  1356 registry entities, 142 devices, 50 config entries (11 removable), **2,300,401 `states`
  rows**, refindex 1621 nodes / 2750 edges, 23 Zigbee devices, 8 ESPHome node configs.
- Both instances are now off OAuth entirely; this is the first PL baseline on token auth.

### `v0.61.1` — verified 2026-08-15 (**Singapore HA** — HA 2026.8.2 + docker_prune)

Server side: HA Core **2026.8.2** (today's patch), Supervisor **2026.07.5**, HAOS **18.2** amd64,
Docker **29.6.2**, MariaDB **11.4.10** schema **53**. Client side: Claude Code **2.1.233**,
iTerm2 **3.6.11**, macOS **26.5.2** (build 25F84), Bun **1.3.14**, Node **v26.5.0**. Transport
streamable-http + OAuth, mDNS URL.

- `haops_self_check` → `overall: ok`, `ha_ops_version: 0.61.1`, `docker: ok` (21 containers, 20
  running).
- `haops_tools_check` → **`all_pass`, 15/15 groups, 0 broken tools**, including the new
  `docker_prune` group (`disk_usage` probe: images 8.87 GB, ~0.93 GB build cache reclaimable,
  0 dangling). Live scale: 1964 states, 3017 registry entities, 246 devices, 104 config entries
  (12 with `supports_remove_device`), **9,020,651 `states` rows**, refindex 3481 nodes / 5393 edges.
- **HA 2026.8.2 is API-clean for us** — the 2026.8 device-registry split is handled
  (`config_entries_live` returns 104 via `config_entries/get`, 12 removable), schema still 53, ZHA
  WS `reconfigure` probe rejects the bogus IEEE (alive). Window unchanged (2026.6–2026.8); the
  built-against patch advanced 2026.8.1 → 2026.8.2 in `compat.py`.
- Prune-on-start (default ON since 0.61.1) is live; the ~0.93 GB reclaimable is build cache tied to
  the *current* image build, which `/build/prune` won't reclaim without `all=true` — conservative
  by design, not a miss.

### `v0.60.2` — verified 2026-08-13 (**Poland HA** — first baseline with the ESPHome tools)

Stack unchanged from the `v0.57.0` row below except macOS and Node: HA **2026.8.1**, Supervisor
**2026.07.5**, HAOS **18.2**, Docker **29.6.2**, MariaDB schema **53**, Claude Code **2.1.226**,
iTerm2 **3.6.11**, macOS **26.5.2** (build 25F84), Bun **1.3.14**, Node **v26.5.0**.

- `haops_self_check` → `overall: ok`, `ha_ops_version: 0.60.2`, `docker: ok` (19/19 containers).
- `haops_tools_check` → **`all_pass`, 15/15 groups, 0 broken tools** — first run including the new
  `esphome` group (8 node configs parsed, builder container found). Live scale for reference:
  1089 states, 1352 registry entities, 142 devices, 50 config entries (11 with
  `supports_remove_device`), 2,088,704 `states` rows, refindex 1617 nodes / 2745 edges.
- **Device registry is storage v3.2** on this instance (migrated 2026-08-05). Anything reading a
  device's config entries must go through `storage_registry.device_config_entry_ids()` — see
  HA_COMPATIBILITY.md. This is the first baseline verified against the post-split schema.
- ESPHome toolchain reachable at `app_5c53de3b_esphome` (ESPHome **2026.7.4**). A live cold compile
  of `pl-office-powerstrip` took **251 s** — hence the 110 s default timeout on
  `haops_esphome_build`, which sits under the ~120 s MCP client limit so the call returns
  "still compiling" instead of dying. Build artifacts land in
  `/config/esphome/.esphome/build/<node>/` on this version, not the add-on's `/data/build`.

### `v0.58.0` — verified 2026-08-12 (**Poland HA**)

Whole stack **identical to the `v0.57.0` row below** — HA 2026.8.1, Supervisor 2026.07.5, HAOS 18.2,
Docker 29.6.2, MariaDB schema 53, Claude Code 2.1.226, iTerm2 3.6.11, macOS 26.5.2, Bun 1.3.14,
Node v26.5.0. Only the add-on version moved. Deliberately kept as its own row rather than folded
into the one below, because a row per shipped tag is what makes the history diffable.

- `haops_self_check` → `overall: ok`, and it now includes
  **`docker: ok — /run/docker.sock, 19 containers, 19 running`** (new in v0.57.1).
- `haops_addon_update` exercised live on both a third-party add-on and our own slug; both correctly
  reported `already_latest` with no rebuild fired. The self-refusal branch can't be exercised while
  we're current — `already_latest` short-circuits ahead of it by design.

### `v0.57.0` — verified 2026-08-12 (**Poland HA** — first baseline with Docker socket access)

| Component | Version | How to check |
|---|---|---|
| ha-ops-mcp (addon) | **0.57.0** (tag `v0.57.0`) | `haops_self_check` → `ha_ops_version` |
| Home Assistant Core | **2026.8.1** | `haops_self_check` → `rest_api.ha_version` |
| Supervisor / HAOS | **2026.07.5** / **18.2** | `haops_tools_check` → `supervisor` |
| Docker Engine (host) | **29.6.2** | `haops_container_list`, or Supervisor `/docker/info` |
| HA DB backend | **MariaDB 11.4.10-MariaDB**, schema **53** | `haops_system_info` → `database` |
| Add-on protection mode | **OFF** (required for container tools) | `/addons/self/info` → `protected: false` |
| Claude Code CLI | **2.1.226** | `claude --version` |
| Terminal host | **iTerm2 3.6.11** | iTerm → About / `$TERM_PROGRAM_VERSION` |
| macOS | **26.5.2** (25F84, Darwin 25.5.0) | `sw_vers` |
| Bun (CC runtime) | **1.3.14** | `bun --version` |
| Node (local) | **v26.5.0** | `node --version` |
| MCP server name | `ha-ops-pl` (Singapore instance is `ha-ops`) | `claude mcp list` |

Notes:
- `haops_tools_check` → **`all_pass`, 14/14 groups** (the new `docker` group included), 0 broken tools.
- **Container access verified working**: socket at `/run/docker.sock`, 19/19 containers listed, and
  `exec` returning `exit_code: 0`. Confirmed against the ESPHome add-on
  (`app_5c53de3b_esphome`, ESPHome **2026.7.4**, Python **3.14.6**), which is the toolchain this
  capability exists to borrow.
- **`docker_api` is NOT read-only, despite HA's wording** — see HA_COMPATIBILITY.md. Full Engine API
  including exec. `full_access: true` is not needed.
- **Two gates, and the second one bites:** Supervisor evaluates
  `if not protected and access_docker_api` when it *creates* the container, so turning Protection mode
  off does nothing until the add-on is restarted. On this baseline the update recreated the container
  while still protected, and the socket only appeared after an explicit restart.
- HA Core, Supervisor, HAOS, DB and all client-side versions unchanged from the `v0.56.0` row — the
  only moving parts were the add-on and its protection setting.

### `v0.56.0` — verified 2026-08-11 (**Poland HA** — first baseline on HA 2026.8)

| Component | Version | How to check |
|---|---|---|
| ha-ops-mcp (addon) | **0.56.0** (tag `v0.56.0`) | `haops_self_check` → `ha_ops_version` |
| Home Assistant Core | **2026.8.1** | `haops_self_check` → `rest_api.ha_version` |
| Supervisor / HAOS | **2026.07.5** / **18.2** | `haops_tools_check` → `supervisor` |
| HA DB backend | **MariaDB 11.4.10-MariaDB**, schema **53** | `haops_system_info` → `database` |
| Claude Code CLI | **2.1.226** | `claude --version` |
| Terminal host | **iTerm2 3.6.11** | iTerm → About / `$TERM_PROGRAM_VERSION` |
| macOS | **26.5.2** (Darwin 25.5.0) | `sw_vers` |
| Bun (CC runtime) | **1.3.14** | `bun --version` |
| Node (local) | **v26.5.0** | `node --version` |
| MCP server name | `ha-ops-pl` (Singapore instance is `ha-ops`) | `claude mcp list` |

Notes:
- **HA Core jumped 2026.7.4 → 2026.8.1** since the v0.55.1 row. `haops_tools_check` → `all_pass`,
  **13/13 groups, 0 broken tools**, so the compatibility window was bumped to **2026.6 – 2026.8**
  (`compat.py` + README + DOCS + HA_COMPATIBILITY together).
- Recorder schema **still 53** — unchanged across four HA releases now.
- New in this build: `haops_entity_rename` (bulk two-phase renames). Exercised immediately on the
  PL plug fleet: 84 entities renamed in 4 calls, 0 errors.

### `v0.55.1` — verified 2026-08-02 (**Poland HA** — first PL baseline)

| Component | Version | How to check |
|---|---|---|
| ha-ops-mcp (addon) | **0.55.1** (tag `v0.55.1`) | `haops_self_check` → `ha_ops_version` |
| Home Assistant Core | **2026.7.4** | `haops_self_check` → `rest_api.ha_version` |
| HA DB backend | **MariaDB 11.4.10-MariaDB**, schema **53** | `haops_system_info` → `database` |
| Claude Code CLI | **2.1.220** | `claude --version` |
| Terminal host | **iTerm2 3.6.11** | iTerm → About / `$TERM_PROGRAM_VERSION` |
| macOS | **26.5.2** (Darwin 25.5.0) | `sw_vers` |
| Bun (CC runtime) | **1.3.14** | `bun --version` |
| Node (local) | **v26.5.0** | `node --version` |
| MCP server name | `ha-ops-pl` (Singapore instance is `ha-ops`) | `claude mcp list` |
| MCP transport | streamable-http, OAuth on | `claude mcp list` |
| PL HA host | HAOS 18.1 OVA in a KVM VM, 2 vCPU `kvm64`, 8 GB RAM | `haops_exec_shell` / Supervisor |

**Notes for this baseline:**
- **This is the Poland instance**, not Singapore — separate HA, separate addon install, separate
  OAuth store. All other rows in this file are Singapore. Same client stack, so client drift is shared.
- **v0.55.1 is the fix for the mcp 2.0 dependency break** — every release before it is marked broken
  (see `962dd9a`). Verified here after the user updated the addon: `haops_self_check` → `overall: ok`,
  all five backends (REST, WebSocket, MariaDB, filesystem, backup dir) green on the first call.
- PL instance shape at verification: **875 entities**, 30 automations, `PL Home`, `Europe/Warsaw`.
- Compatibility window satisfied: live 2026.7.4, window 2026.5 → 2026.7, `in_window: true`.

### `v0.55.0` — verified 2026-08-02 (Singapore HA)

| Component | Version | How to check |
|---|---|---|
| ha-ops-mcp (addon) | **0.55.0** (tag `v0.55.0`) | `haops_self_check` → `ha_ops_version` |
| Home Assistant Core | **2026.7.4** | `haops_self_check` → `rest_api.ha_version` |
| HA Supervisor | **2026.07.5** | `haops_tools_check` → `supervisor.tests.supervisor_info` |
| HA OS | **18.2** (amd64) | `haops_tools_check` → `supervisor.tests.supervisor_info` |
| HA DB backend | **MariaDB 11.4.10-MariaDB**, schema **53** | `haops_system_info` → `database` |
| Claude Code CLI | **2.1.220** | `claude --version` |
| Terminal host | **iTerm2 3.6.11** | iTerm → About / `$TERM_PROGRAM_VERSION` |
| macOS | **26.5.2** (build 25F84, Darwin 25.5.0) | `sw_vers` |
| Bun (CC runtime) | **1.3.14** | `bun --version` |
| Node (local) | **v26.5.0** | `node --version` |
| Addon base image | **Debian trixie** + Playwright chromium-headless-shell (~1.5 GB) — unchanged since v0.53.3 | `haops_exec_shell "chromium --version"` |
| MCP transport | streamable-http, OAuth on | `claude mcp list` |
| MCP URL | `http://homeassistant.local:8901/mcp` | must stay mDNS — OAuth resource is pinned to this host |
| HA host LAN IP | `10.0.0.150` (stable) | `dscacheutil -q host -a name homeassistant.local` |

**Notes for this baseline:**
- **First baseline taken on HA 2026.7.x.** `haops_tools_check` → `all_pass`, **13/13 groups, 0 broken
  tools**. HA Core jumped **2026.6.3 → 2026.7.4** since the v0.54.0 row; nothing in 2026.7's breaking
  changes touches our API surface (all integration-level, plus automation trigger-key renames).
- **v0.55.0 adds `src/ha_ops_mcp/compat.py`** — the HA compatibility window is now declared in code,
  logged at startup when the live instance falls outside it, and reported by `haops_system_info` and
  `haops_tools_check`. The prose version with the full API-surface inventory is `docs/HA_COMPATIBILITY.md`;
  **that file is the one to read after an HA update**, this one is for client/connectivity drift.
- **ZHA WebSocket commands verified live** on 2026.7.4: `zha/devices/reconfigure` and
  `zha/topology/update` both still exist (the `zha/*/remove` commands do not — see HA_COMPATIBILITY.md).
  `haops_tools_check`'s zigbee group now probes the reconfigure command every run, so a future removal
  fails a check instead of silently breaking a tool.
- **Client drift since v0.54.0:** Claude Code **2.1.177 → 2.1.220**, node **v26.0.0 → v26.5.0**,
  macOS **26.5.1 → 26.5.2** (build 25F80 → 25F84). Connection stayed healthy across all of it.
- **Forward-looking:** HA **2026.8 lands 2026-08-05** with a device-registry change (one device entry
  per integration) that will change device counts. Re-verify after updating; don't take it on day one.

### `v0.54.0` — verified 2026-06-13 (Singapore HA)

| Component | Version | How to check |
|---|---|---|
| ha-ops-mcp (addon) | **0.54.0** (tag `v0.54.0`, `e9577b6`) | `haops_system_info` / `git describe --tags` |
| Home Assistant Core | **2026.6.3** | `haops_self_check` → `rest_api.ha_version` |
| HA DB backend | **MariaDB 11.4.10-MariaDB**, schema **53** | `haops_system_info` → `database` |
| Claude Code CLI | **2.1.177** | `claude --version` |
| Terminal host | **iTerm2 3.6.11** | iTerm → About / `$TERM_PROGRAM_VERSION` |
| macOS | **26.5.1** (build 25F80, Darwin 25.5.0) | `sw_vers` |
| Bun (CC runtime) | **1.3.14** | `bun --version` |
| Node (local) | **v26.0.0** | `node --version` |
| Addon base image | **Debian trixie** + Playwright chromium-headless-shell (~1.5 GB) — unchanged from v0.53.3 (no Dockerfile/base change in v0.54.0) | `haops_exec_shell "chromium --version"` |
| MCP transport | streamable-http, OAuth on | `claude mcp list` |
| MCP URL | `http://homeassistant.local:8901/mcp` | must stay mDNS — OAuth resource is pinned to this host |
| HA host LAN IP | `10.0.0.150` (stable) | `dscacheutil -q host -a name homeassistant.local` |

**Notes for this baseline:**
- **v0.54.0 ships shell-output persistence** — `haops_exec_shell` now saves full stdout/stderr to
  a `ShellOutputStore` (`<backup.dir>/shell_output`, manifest + per-run JSON, retention prune, 1 MB/stream
  cap) and stamps an `output_id` into its audit row; the sidebar Timeline lazy-loads + renders it inline
  on row-expand. **No new MCP tool** (store is ha-ops-admin data, not HA state — still **78 tools**).
- **Verified live end-to-end this session:** ran `dmesg` (full buffer, ~50k+ chars). The MCP client
  capped/offloaded the *model-facing* result, but the **full output persisted to the store and rendered
  untruncated in the Timeline sidebar** — the exact "model view ↔ human view decoupled, output durable
  either way" behavior the feature exists for. `haops_self_check` `overall: ok` (all backends).
- **HA Core updated** this session: **2026.6.1 → 2026.6.3**. Stack otherwise unchanged from v0.53.3
  (MariaDB 11.4.10 schema 53, Debian+Playwright image, same client host / mDNS URL / LAN IP).
- **Client drift since v0.53.3:** Claude Code **2.1.166 → 2.1.177** (connection stayed healthy across it).

### `v0.53.3` — verified 2026-06-07 (Singapore HA)

| Component | Version | How to check |
|---|---|---|
| ha-ops-mcp (addon) | **0.53.3** (tag `v0.53.3`, `d33c0fd`) | `haops_system_info` / `git describe --tags` |
| Home Assistant Core | **2026.6.1** | `haops_self_check` → `rest_api.ha_version` |
| HA DB backend | **MariaDB 11.4.10-MariaDB**, schema **53** | `haops_system_info` → `database` |
| Claude Code CLI | **2.1.166** | `claude --version` |
| Terminal host | **iTerm2 3.6.11** | iTerm → About / `$TERM_PROGRAM_VERSION` |
| macOS | **26.5.1** (Darwin 25.5.0) | `sw_vers` |
| Bun (CC runtime) | **1.3.14** | `bun --version` |
| Node (local) | **v26.0.0** | `node --version` |
| Addon base image | **Debian trixie** + Playwright chromium-headless-shell (~1.5 GB) | `haops_exec_shell "chromium --version"` |
| MCP transport | streamable-http, OAuth on | `claude mcp list` |
| MCP URL | `http://homeassistant.local:8901/mcp` | must stay mDNS — OAuth resource is pinned to this host |
| HA host LAN IP | `10.0.0.150` (stable) | `dscacheutil -q host -a name homeassistant.local` |

**Notes for this baseline:**
- First baseline on the **Debian + Playwright** stack (the v0.50.0 base-swap line) with the full UI
  suite live: `haops_ui_screenshot`/`perf`/`interact`/`trace` + `haops_capture_show` + the Captures
  sidebar gallery (v0.52.0–v0.53.3). 78 tools.
- UI capture defaults settled here: viewport **1280×800** (16:10, `full_page` grows to content),
  `device="mobile"` preset = iPhone-17-Pro-class **402×874 @3× touch**. Source-map/`/node_modules/`
  requests are stubbed with an empty 204 so headless renders log **0 console errors** (verified live:
  walkin desktop `console_errors: []`).
- **Capture view model** (v0.53.3): screenshots are human-viewed in-browser by default (Captures tab /
  `…/ui#capture=<id>` deep-link, 0 model tokens); `haops_ui_screenshot` no longer inlines base64.
  `haops_capture_show` (pixels→model, JPEG 768px/q70) is opt-in for model-side visual analysis only.
  See [[feedback_capture_view_model]]. Verified live: screenshot returns tiny JSON + view_hint, no inline image.
- `haops_self_check` `overall: ok` (all backends) on 0.52.3. Stack otherwise unchanged from v0.40.0
  (HA 2026.6.1, MariaDB 11.4.10 schema 53, same client host).

### `v0.40.0` — verified 2026-06-06 (Singapore HA)

| Component | Version | How to check |
|---|---|---|
| ha-ops-mcp (addon) | **0.40.0** (tag `v0.40.0`, `cf6070d`) | `haops_system_info` / `git describe --tags` |
| Home Assistant Core | **2026.6.1** | `haops_self_check` → `rest_api.ha_version` |
| HA DB backend | **MariaDB 11.4.10-MariaDB**, schema **53** | `haops_system_info` → `database` |
| Claude Code CLI | **2.1.166** | `claude --version` |
| Terminal host | **iTerm2 3.6.11** | iTerm → About / `$TERM_PROGRAM_VERSION` |
| macOS | **26.5.1** (build 25F80, Darwin 25.5.0) | `sw_vers` |
| Bun (CC runtime) | **1.3.14** | `bun --version` |
| Node (local) | **v26.0.0** | `node --version` |
| MCP transport | streamable-http, OAuth on | `claude mcp list` |
| MCP URL | `http://homeassistant.local:8901/mcp` | must stay mDNS — OAuth resource is pinned to this host |
| HA host LAN IP | `10.0.0.150` (stable) | `dscacheutil -q host -a name homeassistant.local` |

**Notes for this baseline:**
- v0.40.0 relocated the OAuth store from `/data` → `/backup/ha-ops-mcp/auth/` (survives addon
  uninstall/slug-change). Migration verified live: 6 clients / 3 tokens carried over, **no re-auth**;
  legacy `/data/oauth.json` left in place. Audit log already lived under `/backup` (intact, 501 ops).
- HA OS update landed this session: Core **2026.6.0 → 2026.6.1**. `haops_self_check` `overall: ok`
  (all backends) after the update + addon update.
- Captured as the clean reference point immediately before the Debian base-swap / Playwright work
  (branch `feat/debian-playwright-ui-suite`).

### `v0.38.0` — verified 2026-06-05 (Singapore HA)

| Component | Version | How to check |
|---|---|---|
| ha-ops-mcp (addon) | **0.38.0** (tag `v0.38.0`, `3e2c57c`) | `haops_system_info` / `git describe --tags` |
| Home Assistant Core | **2026.6.0** | `haops_self_check` → `rest_api.ha_version` |
| HA DB backend | **MariaDB 11.4.10-MariaDB**, schema **53** | `haops_system_info` → `database` |
| Claude Code CLI | **2.1.162** | `claude --version` |
| Terminal host | **iTerm2 3.6.11** | iTerm → About / `$TERM_PROGRAM_VERSION` |
| macOS | **26.5.1** (build 25F80, Darwin 25.5.0) | `sw_vers` |
| Bun (CC runtime) | **1.3.14** | `bun --version` |
| Node (local) | **v26.0.0** | `node --version` |
| MCP transport | streamable-http, OAuth on | `claude mcp list` |
| MCP URL | `http://homeassistant.local:8901/mcp` | must stay mDNS — OAuth resource is pinned to this host |
| HA host LAN IP | `10.0.0.150` (stable) | `dscacheutil -q host -a name homeassistant.local` |

**Notes for this baseline:**
- v0.38.0 added `usb: true` + `uart: true` to the addon manifest — the addon can now reach USB/serial
  devices (used to flash the Zigbee coordinator in place). Required an addon **rebuild** to take effect.
- Zigbee coordinator (Sonoff ZBDongle-P / CC2652P) flashed **Z-Stack 20240710 → 20250321** this session;
  ZHA auto-restored the network after the mass-erase (no re-pair).
- `haops_self_check` returned `overall: ok` (all backends) right after the flash + core restart.

### `v0.37.0` — verified 2026-06-04 (Singapore HA)

| Component | Version | How to check |
|---|---|---|
| ha-ops-mcp (addon) | **0.37.0** (tag `v0.37.0`, `41eaa63`) | `haops_system_info` / `git describe --tags` |
| Home Assistant Core | **2026.5.4** | `haops_self_check` → `rest_api.ha_version` |
| HA DB backend | **MariaDB 11.4.10-MariaDB**, schema **53** | `haops_system_info` → `database` |
| Claude Code CLI | **2.1.162** | `claude --version` |
| Terminal host | **iTerm2 3.6.11** | iTerm → About / `$TERM_PROGRAM_VERSION` |
| macOS | **26.5.1** (build 25F80, Darwin 25.5.0) | `sw_vers` |
| Bun (CC runtime) | **1.3.14** | `bun --version` |
| Node (local) | **v26.0.0** | `node --version` |
| MCP transport | streamable-http, OAuth on | `claude mcp list` |
| MCP URL | `http://homeassistant.local:8901/mcp` | must stay mDNS — OAuth resource is pinned to this host |
| HA host LAN IP | `10.0.0.150` (stable) | `dscacheutil -q host -a name homeassistant.local` |

**Notes for this baseline:**
- `haops_self_check` database check may transiently fail with `Lost connection ... Connection reset by peer`
  on the first call after a long idle/disconnect (stale pooled MariaDB connection). It recovers on retry;
  `haops_system_info` reading the DB confirms it's healthy.
- The MCP URL **must** use the mDNS hostname `homeassistant.local`, not the IP — HA's OAuth protected-resource
  metadata is `http://homeassistant.local:8901/` and an IP URL fails RFC-8707 resource matching.
