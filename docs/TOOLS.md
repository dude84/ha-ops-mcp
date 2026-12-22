# Tools (90)

All tools are prefixed `haops_` to avoid collisions with other MCP servers.

## Database tools (`haops_db_*`)

| Tool | Type | Description |
|---|---|---|
| `haops_db_query` | Read | Execute read-only SQL. Enforced at connection level. Reports backend type so the LLM can adjust SQL dialect. |
| `haops_db_health` | Read | Health dashboard — table sizes, schema version, InnoDB buffer pool hit rate (MariaDB), cache ratio (PostgreSQL), file size + integrity (SQLite). |
| `haops_db_execute` | Write | Two-phase SQL execution. Preview shows EXPLAIN plan + token. Confirm executes. No safety net beyond two-phase confirmation. For purging old data, prefer `haops_db_purge`. |
| `haops_db_purge` | Write | Managed purge via HA's `recorder.purge` service (handles the self-referential FK in `states` correctly). Dry-run mode shows estimates. |
| `haops_db_statistics` | Read | Statistics table management — list, find orphans (no matching entity), find stale entries, detailed info per statistic_id. |

## Configuration tools (`haops_config_*`)

| Tool | Type | Description |
|---|---|---|
| `haops_config_read` | Read | Read any file under config root. `secrets.yaml` values redacted by default. Path traversal blocked. Supports byte-range and line-range chunking for large files, and `json_path` for walking a JSON file's structure (the way to read `.storage/*`, where the whole registry is one line). |
| `haops_config_patch` | Write | Patch an existing YAML file via unified diff. Two-phase: preview returns diff + token, apply writes. Strict exact-match (no fuzz). Canonicalises YAML to suppress HA's re-wrap churn. Supports `auto_apply` for single-call atomic operations. |
| `haops_config_create` | Write | Create a new file (rejects if path exists). Two-phase with `auto_apply` option. |
| `haops_config_apply` | Write | Apply a change from `config_patch` or `config_create`. Creates rollback savepoint + persistent backup. Preserves YAML comments via ruamel.yaml. |
| `haops_config_validate` | Read | Run HA's config check. Returns valid/invalid with error details. |
| `haops_config_search` | Read | Recursive regex/substring search across `**/*.yaml` under config root. `include_registries=true` also scans `.storage/core.*` **and** `.storage/lovelace*` (storage-mode dashboards exist nowhere else). Matches in single-line JSON are returned as a window around the hit, not the whole line. |

## Dashboard tools (`haops_dashboard_*`)

| Tool | Type | Description |
|---|---|---|
| `haops_dashboard_list` | Read | List all Lovelace dashboards (storage + YAML mode). |
| `haops_dashboard_get` | Read | Get full config, a specific view, or a lightweight summary. Prefers filesystem, falls back to WebSocket. |
| `haops_dashboard_diff` | Write | Preview changes — full config replace, single-view replace, or view append. Returns confirmation token. For surgical edits (one card/field), prefer `haops_dashboard_patch`. |
| `haops_dashboard_patch` | Write | JSON Patch (RFC 6902) input — `add`/`remove`/`replace`/`move`/`copy`/`test`. Shows only the targeted edit in the approval modal. Supports `auto_apply`. For full view rewrites, use `haops_dashboard_diff`. |
| `haops_dashboard_apply` | Write | Apply dashboard changes via WebSocket. Creates rollback savepoint + persistent backup. |
| `haops_dashboard_validate_yaml` | Read | Pre-paste validator — catches structural errors, missing card types, field-type mismatches against bundled card schemas. |
| `haops_dashboard_resources` | Read | List frontend resources (system-wide — applies to all dashboards). Confirm `custom:<card>` modules are loaded before referencing them. Reads HA's live list; the file lags 10 s. |

## Entity tools (`haops_entity_*`)

| Tool | Type | Description |
|---|---|---|
| `haops_entity_state` | Read | Full state + attributes for one or more entities. |
| `haops_entity_list` | Read | Filter by domain, area, state, integration, staleness. Pagination, projection, count_only. |
| `haops_entity_find` | Read | Fuzzy search across entity_id, friendly_name, device name, area name. |
| `haops_entity_audit` | Read | Health report — unavailable, orphaned, stale, duplicate names, area:device ratio outliers. |
| `haops_entity_remove` | Write | Two-phase entity removal with backup and rollback savepoints. |
| `haops_entity_toggle` | Write | Two-phase bulk enable/disable (symmetric `disabled_by` flip) with rollback savepoints. |
| `haops_entity_rename` | Write | Two-phase BULK rename — entity_id, name override, area — validated up front (existence, domain, collisions), rollback savepoints per item. `rewrite_references=true` also rewrites every YAML + Lovelace reference to the renamed ids in the same transaction (preview shows diffs; unrewritable refs are listed, not skipped silently). |
| `haops_monitor_entity` | Read | Poll one entity (or attribute) live for a fixed window; returns time series + stats (min/max/mean/stdev, change count). For averaging noisy reads / catching transients. |

## Registry tools

| Tool | Type | Description |
|---|---|---|
| `haops_registry_query` | Read | Generic access to `.storage/core.*` registries: devices, entities, areas, floors, config_entries. Filter, project, paginate. Reports `provenance` (file vs live, file age) and auto-reads live when the `.storage` file predates a write this session made; `fresh=true` forces live. |
| `haops_device_info` | Read | Device lookup by ID or name — full record + linked entities with state + area resolution. |
| `haops_device_remove` | Write | Two-phase device deletion via the config-entry unlink path (what the UI's Delete button does). Preview lists the entities that disappear and `supports_remove_device` per entry, naming the working route when an integration doesn't support it (ZHA → `zha.remove`). **Irreversible** — not rollbackable. |

## ESPHome tools (`haops_esphome_*`)

| Tool | Type | Description |
|---|---|---|
| `haops_esphome_status` | Read | Node inventory: each `esphome/*.yaml` mapped to its HA config entry, device, entity count and online state, plus the last build's artifacts and sizes. All filesystem+registry — **no special access needed**, including artifacts (current ESPHome builds land in `<config>/esphome/.esphome/build/`). The Docker socket only adds the legacy `/data/build/` tree from older add-on versions; when both hold the same artifact the newest wins. |
| `haops_esphome_build` | Write | Compile a node by running `esphome compile` inside the ESPHome add-on's container — borrowing its PlatformIO/xtensa toolchain instead of shipping one. Reports artifacts, PlatformIO's flash/RAM usage, and with `target_free_bytes` a fits/doesn't-fit verdict against the device's free program space. Touches no device; writes only the builder's cache. Slow — the default timeout (110s) sits under the usual MCP client limit so a long build returns "still compiling" instead of a dead call; the compile is abandoned, not killed, so calling again reports the finished artifact. |

## Helper tools (`haops_helper_*`)

Wraps HA's collection-helper WebSocket API for `input_boolean`, `input_number`, `input_text`, `input_select`, `input_datetime`, `counter`, `timer`, `schedule`. These helpers live in `.storage/<domain>` and cannot be created by inserting into the entity registry — `<domain>/create` is the only API that works. YAML-defined helpers are read-only via this surface; edit `configuration.yaml` with `haops_config_patch` instead.

| Tool | Type | Description |
|---|---|---|
| `haops_helper_list` | Read | List collection helpers per domain (or all 8). Returns id, name, full payload. |
| `haops_helper_create` | Write | Two-phase create. Optional `entity_id` triggers in-transaction registry rename. |
| `haops_helper_update` | Write | Two-phase update by `entity_id` — resolves to collection id via registry's `unique_id`, with slug-of-name fallback. Merges with current payload. |
| `haops_helper_delete` | Write | Two-phase bulk delete by `entity_id`. Persistent payload backup before removal. |
| `haops_marketplace_list` | Read | Repositories from HA's built-in Marketplace (2026.12+): installed cards/integrations/themes, versions, install path. |
| `haops_marketplace_uninstall` | Write | Two-phase uninstall through the Marketplace (files + dashboard resource). The install folder is archived to `backups/files/` first. |

## System tools (`haops_system_*`)

| Tool | Type | Description |
|---|---|---|
| `haops_system_info` | Read | HA version, DB backend/schema, entity counts, timezone, and the HA compatibility window this build was verified against. |
| `haops_system_logs` | Read | Filtered error log — by level, integration, regex, line count. |
| `haops_system_reload` | Write | Targeted domain reload (automations, scripts, scenes, core, all) without restart. Optional post-reload entity verification. |
| `haops_system_restart` | Write | Two-phase HA restart. Last resort — prefer `haops_system_reload` for individual domains. |
| `haops_system_core` | Write | Two-phase Supervisor-driven Core stop/start/restart. Stop disables the watchdog first (re-enabled on start) — needed to free a resource HA holds, e.g. a serial port for in-place Zigbee flashing. HA OS / Supervised only. |
| `haops_system_backup` | Write | Trigger a full HA backup via Supervisor or Core API. |
| `haops_self_check` | Read | Validate all connections — REST, WebSocket, database, filesystem, backup directory, Docker socket. Run first to diagnose connectivity. |
| `haops_tools_check` | Read | Passive integration test — exercises each tool group with real read-only operations, and reports the HA compatibility window under `summary.compatibility`. **Run after every HA upgrade** — each failing group names the tools it affects. |

## Zigbee / ZHA tools

Ground truth is `<config_root>/zigbee.db` (the zigpy SQLite DB — separate from the HA recorder, so `haops_db_*` don't touch it) plus `core.device_registry` for names. Table suffixes (`devices_v15`…) are discovered at runtime.

| Tool | Type | Description |
|---|---|---|
| `haops_zigbee_info` | Read | Coordinator firmware/metadata + per-device last_seen, LQI-at-coordinator, parent/relationship, stale list. No HA API call. |
| `haops_zigbee_scan` | Read | Force a fresh zigpy topology/neighbor scan (LQI snapshot is otherwise hours stale). Re-read `haops_zigbee_info` after ~30-60s. |
| `haops_zha_reconfigure_device` | Write | Two-phase ZHA "Reconfigure device" (re-interview + re-bind reports) by ieee/device_id/entity_id. Recovers devices wedged by a ZHA reload (e.g. Aqara FP1). |

## Service tools

| Tool | Type | Description |
|---|---|---|
| `haops_service_call` | Write | Generic HA service call — the "everything else" escape hatch (REST services). Captures before/after state. |
| `haops_ws_command` | Write | Escape hatch for WS-only commands (registry updates, zha/*, lovelace/*, diagnostics). No allowlist (power-user tool). Read-shaped types run immediately; others are two-phase for audit. |

## Backup & rollback tools

| Tool | Type | Description |
|---|---|---|
| `haops_backup_list` | Read | List persistent backups with type, timestamp, size, originating operation. |
| `haops_backup_revert` | Write | Two-phase revert from backup. Shows diff, annotates intended_revert vs drift. For in-session changes, prefer `haops_rollback`. |
| `haops_backup_prune` | Write | Two-phase prune per retention policy. |
| `haops_rollback` | Write | Two-phase undo of any committed transaction from the current session. Per-target diffs in preview. Preferred over `haops_backup_revert` for recent changes. |

## Batch tools

| Tool | Type | Description |
|---|---|---|
| `haops_batch_preview` | Write | Atomic multi-target preview — compose config patches and dashboard patches into a single diff + token. |
| `haops_batch_apply` | Write | Apply a batch with per-item savepoints. Rolls back on mid-batch failure. |

## Reference graph tools

Stateless typed graph rebuilt per query — registries, structured YAML, dashboards (storage + YAML mode), loose YAML scan, and Jinja template refs.

| Tool | Type | Description |
|---|---|---|
| `haops_references` | Read | Incoming + outgoing refs for a node. Accepts typed ids or bare entity_ids. |
| `haops_refactor_check` | Read | "What breaks if I rename/delete X?" — per-file ref counts + edit pointers. |

## Debugger tools

| Tool | Type | Description |
|---|---|---|
| `haops_entity_history` | Read | Recorder history over a time window. |
| `haops_logbook` | Read | Narrative event stream — automation triggers, script runs, status changes. |
| `haops_template_render` | Read | Preview Jinja template output against live HA state. |
| `haops_service_list` | Read | Service schemas — field names, descriptions, required flags. |
| `haops_automation_trace` | Read | Per-step execution data for debugging automations. |

## Ergonomic wrappers

| Tool | Type | Description |
|---|---|---|
| `haops_automation_trigger` | Write | Fire an automation. |
| `haops_script_run` | Write | Run a script. |
| `haops_scene_activate` | Write | Activate a scene. |
| `haops_integration_reload` | Write | Reload a config entry. |
| `haops_integration_flow_start` | Write | Open a config flow to ADD an integration instance — the only way to create a config entry. Returns the step's `data_schema`. Runs immediately (opens pending state, creates nothing). |
| `haops_integration_flow_step` | Write | Answer one flow step — the call that creates the entry. Two-phase; preview shows the step's schema beside your input. Flow validation errors (`already_configured`, …) come back in `errors`. |
| `haops_integration_flow_abort` | Write | Discard a pending flow. Cannot touch an already-created entry. |
| `haops_entities_assign_area` | Write | Bulk area reassignment. Two-phase. |
| `haops_entity_customize` | Write | Update entity registry options (name, icon, unit, device_class). Two-phase. |

## Superuser tools

| Tool | Type | Description |
|---|---|---|
| `haops_exec_shell` | Write | Two-phase shell execution. No safety net beyond two-phase confirmation. |
| `haops_container_list` | Read | List containers on the HA host. Needs the Docker socket (see below). |
| `haops_container_logs` | Read | Recent stdout/stderr from another container. Prefer `haops_addon_logs` for add-ons. |
| `haops_container_exec` | Write | Two-phase command execution **inside another container**. Token is bound to command *and* container. Timeout abandons, not kills. |
| `haops_docker_prune` | Write | Two-phase reclaim of **dangling images + unused build cache** on the HA host. Never touches tagged/in-use images or volumes; never `system prune -a`. Preview reports reclaimable bytes. `docker_prune_on_start` (on by default, fires only when the socket is present) runs it at each addon start. Needs the Docker socket. |
| `haops_addon_list` | Read | List installed add-ons. Requires Supervisor API. |
| `haops_addon_info` | Read | Add-on details + live resource stats. |
| `haops_addon_logs` | Read | Add-on log output. |
| `haops_addon_restart` | Write | Two-phase add-on restart. |
| `haops_addon_update` | Write | Two-phase add-on update (reloads the store index first). Updating **this** add-on needs `allow_self=true` — the session drops and a non-booting build is only recoverable from the HA UI. |

**Container tools need the Docker socket, which is opt-in.** `docker_api: true` is in the manifest (v0.57.0+), but Supervisor strips it while **Protection mode** is ON — and it defaults to ON. Turn it off in the add-on's Info tab and restart. Until then the three tools return instructions on how to enable them rather than failing opaquely, and `haops_tools_check`'s `docker` group reports `skip`, so `all_pass` is still reachable without opting in. The socket reaches *every* container on the host — read [SECURITY.md](../SECURITY.md) before enabling.

## OAuth management tools

| Tool | Type | Description |
|---|---|---|
| `haops_auth_status` | Read | OAuth status — enabled/disabled, registered clients (with `registered_at`), active access + refresh tokens (masked prefix, `issued_at`, `expires_at`, `ttl_seconds`, scopes). |

To clear the OAuth store when MCP dispatch is unreachable (wedged auth, expired tokens), use the addon's `clear_oauth_on_next_boot` Configuration checkbox — tick it, Save, the addon restarts, `/data/oauth.json` is wiped, the checkbox auto-resets to unchecked. The MCP tool that previously did this (`haops_auth_clear`) was removed in v0.33.7 because calling it terminated the very session making the call.
