## 0.66.15

**Fixed: Marketplace themes installed under a file name had no install path.**
HA finds a theme's folder from its stored `directory`, or else from the stem
of its `file_name`. `haops_marketplace_list` and `haops_marketplace_uninstall`
only checked `directory`, so a theme with just a `file_name` showed
`local_path: null` and could not be uninstalled. They now follow HA's rule.
Themes migrated from HACS often store neither field (all 6 on the two test
instances). HA's own uninstall leaves their files behind, and the tool still
refuses them.

## 0.66.14

**Fixed: `haops_dashboard_resources` showed resources that were already gone.**
HA saves the resource list to `.storage/lovelace_resources` about 10 s after a
change (`SAVE_DELAY` in `helpers/collection.py`). The tool read that file
first, so right after a resource was added or deleted it reported the old
list. Seen on Poland, where a deleted resource was still listed. It now reads
HA's live list over WebSocket first, and uses the file only when WebSocket
is unavailable (`source: "filesystem"` in the result).

**Added: `haops_marketplace_list` and `haops_marketplace_uninstall`** for
HA 2026.12's built-in Marketplace, the successor to HACS. `_list` reads
`.storage/marketplace.repositories` and returns installed cards, integrations,
themes and templates with their versions and install paths. `_uninstall`
removes one in two steps (preview, then confirm) through the Marketplace's
own WebSocket command, which deletes the files and the dashboard resource
together. Before sending, it archives the install folder to
`backups/files/*.tar.gz`. Deleting the files by hand, the only option before
this, leaves the Marketplace still listing the card as installed.
`haops_tools_check` has a new `marketplace` group, which reports `skip`
before HA 2026.12.

## 0.66.13

**Fixed: dashboard edits failed to save when given the storage name.**
`haops_dashboard_diff` and `haops_dashboard_patch` read dashboards from
`.storage/lovelace.<key>`, where HA turns `-` into `_`, so the storage name
(`new_dashboard`) previewed fine. The save then went to HA under that name and
failed with "Unknown config specified: new_dashboard", because HA only knows
the url_path (`new-dashboard`). Previews now look up the real url_path before
issuing the token.

## 0.66.12

**Fixed: the first database query after a quiet spell failed.** MariaDB closes
idle connections (`wait_timeout`), and the recorder connection pool handed the
dead connection to the next query, which failed with "Lost connection to MySQL
server during query". A retry worked, so every first call after a pause cost an
error. The pool now checks a connection before using it (`pool_pre_ping`) and
replaces connections older than 30 minutes, on MariaDB and Postgres. SQLite is
unchanged.

## 0.66.11

**Fixed: `haops_zigbee_info` returned no addresses or last-seen times on zigpy
schema v17.** zigpy v17 moved nwk, status and last_seen out of `devices_v17`
into a new `zigbee_devices_v17` table. The tool kept reading the old table, so
every device came back with a null address and last-seen time (and the stale
check flagged nothing). It now reads `zigbee_devices_vN` when present.
Devices also get a `parent` field, and their relationship is taken from the
router that lists them as a child, instead of from whichever neighbour table
happened to mention them first.

**Fixed: `haops_registry_query` returned `id: null` for areas on live reads.**
HA's WebSocket area list names the field `area_id`, while `.storage` uses `id`.
Reads with `fresh=true`, and reads that switch to the live registry right after a
registry write, now carry `id` as well.

## 0.66.10

**Fixed: the addon image would not build.** Playwright 1.65 bundles a Node
binary that needs `libatomic.so.1`, which HA's Debian base image does not ship.
`playwright install --with-deps` runs on that Node, so it exited 127 before it
could install anything, and the Supervisor update failed ("An unknown error
occurred while trying to build the image"). The image now installs `libatomic1`
first. Includes the 0.66.9 sidebar auth fix, which never reached a box because
of this.

## 0.66.9

**Security fix: sidebar API auth bypass.** The `/ui` and `/api/ui/*` routes
trusted any request that carried an `X-Ingress-Path` header. A client on the LAN
could send that header to port 8901 directly and read the panel APIs, or prune
backups, without a token. Ingress is now recognised only by the Supervisor proxy
address (172.30.32.2), so the sidebar keeps working through HA and direct calls
need the Bearer token. Home Assistant 2026.12 deprecates `X-Ingress-Path` anyway.

**Verified against Home Assistant 2026.12.** `haops_tools_check` passes all 16
groups on 2026.12.0 (Singapore and Poland). The supported window is now
2026.6 – 2026.12. `.storage` formats are unchanged; `zigbee.db` tables are now
`*_v17`.

## 0.66.8

**Verified against Home Assistant 2026.11.** `haops_tools_check` passes all 16
groups on 2026.11.1 and 2026.11.0. The supported window is now 2026.6 – 2026.11,
so the "newer than the newest verified release" warning stops on 2026.11. The
entity registry moved to version 1.24; it adds no new record list, so the
file-first registry reads are unaffected.

## 0.66.7

**Fixed: the 0.66.6 build.** The new `haops_tools_check` probe was missing a
type annotation, so the strict type check failed and 0.66.6 never produced
release assets. No behaviour change; install this instead of 0.66.6.

## 0.66.6

**Fixed: `haops_integration_reload` works.** It sent the WebSocket command
`config_entries/reload`, which Home Assistant answers with "Unknown command", so
every reload failed. It now calls the `homeassistant.reload_config_entry`
service over REST. `haops_tools_check` now looks that service up in its
`rest_api` group, so if HA removes it, the check fails and names the tool.

## 0.66.5

**Fixed: `haops_config_validate` works again.** HA 2026.9.2 removed the
WebSocket `config/check_config` command, so the tool had returned "Unknown
command" ever since. It now calls the REST endpoint
`POST /api/config/core/check_config`, which HA still serves and which returns
the same valid/invalid verdict with errors and warnings. `haops_tools_check`
now probes that route in its `rest_api` group, so if HA removes it, the check
fails and names the tool.

**Fixed: several batch items on the same target failed.** `haops_batch_preview`
prepared every item against the live file or dashboard. A second patch to the
same dashboard was diffed against the original, so at apply time the drift check
saw the first item's write and failed the whole batch. Without that check the
second write would have silently undone the first. Items are now prepared in
order, each on top of what the earlier items leave behind. Two patches to one
dashboard or file now apply together, a `config_create` can be followed by a
`config_patch` of the same file, and two creates of one file are refused at
preview.

**Security: `haops_addon_info` masks credentials in add-on options.** Values
that the add-on schema marks as passwords, values under token, password,
secret or key names, and passwords inside URLs such as `db_url` are now
returned as `***masked***`. Empty values stay visible, so you can still see
that an option is not set. Before this, the tool returned every option in
plain text, including this add-on's own `ha_token`.

**Build: the Playwright 1.63.0 exclusion is gone.** 1.64.0 and 1.64.1 have
shipped, so the build installs the latest Playwright again without skipping
any release.

## 0.66.4

**Fixed: `haops_esphome_status` and `haops_esphome_build` missed nodes built
entirely from remote packages.** A node was only recognised by a top-level
`esphome:` block, but configs like the Xiaomi bslamp2 lamps get that block from
the package and pass the node name as a `name` substitution. Such files were
treated as package fragments, so the node was not listed and could not be
compiled ("No ESPHome node config matches"). A yaml with `packages:` now counts
as a node, and its name comes from the `name` substitution when there is no
`esphome.name`.

## 0.66.3

**Fixed: the add-on image failed to build on slower connections.** The cause is
a bug in Playwright 1.63.0. Its browser downloader follows `cdn.playwright.dev`'s
redirect without clearing the first request's timeout. About 5 seconds later
that stale timeout fires and aborts the real download, which shows up as a
misleading "timed out after 30000ms". Any Chrome download that takes longer than
about 5 seconds failed every time, so on-host builds on slower links could not
complete. The build now skips that one release (`playwright!=1.63.0`). This is
not a pin: 1.63.1 and later are picked up as soon as they ship.

0.66.2's IPv4-first change is reverted. It was based on a wrong diagnosis and
had no effect.

## 0.66.2

**Fixed: the add-on image failed to build on hosts with broken IPv6.** The
on-host build downloads Chrome for Playwright, and Playwright's downloader
connects to the first address DNS returns with no fallback. Where the network
hands out IPv6 addresses but cannot route IPv6, every attempt hung until it timed
out and the update to 0.66.1 failed. The install step now prefers IPv4
(`NODE_OPTIONS=--dns-result-order=ipv4first`). Playwright stays unpinned.

## 0.66.1

**Certified against Home Assistant 2026.10.1. Supported window is now 2026.6 – 2026.10.**

`haops_tools_check` returns `all_pass` (16/16 groups, 0 broken tools) on the Singapore
instance running 2026.10.1. Recorder schema still 53, bundled Python still 3.14.6.

**Fixed: child devices were invisible to every device tool.** The device registry
is now version 3.4: HA 2026.9 added child devices and stores them in a separate
top-level `child_devices` list. HA's `config/device_registry/list` returns both
lists chained together, but our filesystem-first loader only read `devices`, so a
child device was missing from `haops_device_info`, `haops_registry_query`,
`haops_entity_find`, the reference graph and the ESPHome device mapping. The loader
now reads both lists, and so does the `tools_check` registry count. `all_pass` did
not catch this because the registry group only counts records.

2026.10's breaking changes are otherwise integration-level. The two worth knowing
are recorded in `docs/HA_COMPATIBILITY.md`: usernames are now normalised (which
matters to `haops_user_create`), and more service actions are admin-gated.

## 0.66.0

**Certified against Home Assistant 2026.9.0. Supported window is now 2026.6 – 2026.9.**

`haops_tools_check` returns `all_pass` — 16/16 groups, 0 broken tools — on both
production instances (Singapore and Poland), so the startup warning that fired
for every 2026.9 user is now silent by default.

No code changed beyond the compatibility constants. That is the finding, not an
omission: 2026.9's 8 breaking changes (Flexit Nordic, KNX, LLM APIs, Persistent
Notification, UniFi Protect, Update, Vacuum, Z-Wave JS) plus the VLC removal and
Configurator deprecation are all integration-level, and none touches a
WebSocket command, REST endpoint, Supervisor endpoint, `.storage` layout or
recorder table this server depends on.

Verified alongside, because HA does not reliably announce these:

- Recorder schema is **still 53** on both instances (unchanged since 2026.5).
- HA's bundled Python is **still 3.14** (3.14.6). An interpreter bump is the
  category of breakage that appears in no changelog — 2026.7's move to 3.14
  broke an `IntEnum.__str__` assumption and caused a reconnect storm.
- The 2026.8 device-registry split did not move again — still version 3, minor 2.

`docs/HA_COMPATIBILITY.md` gains a 2026.9 section recording all of the above,
including one trend worth watching: HA is progressively admin-gating service
actions (2026.9 does it to `update` install/skip and Z-Wave JS lock credential
management). Nothing here calls those, but `haops_service_call` is a generic
passthrough, so a deliberately non-admin token now degrades in more places.

## 0.65.1

**Supervisor forbids add-on self-update. `haops_addon_update` now says so
instead of pretending it worked.**

The cause of the silent no-ops across 0.64.1 → 0.64.2 and 0.64.3 → 0.65.0,
finally captured by the log added in 0.64.3:

```
HTTP 403 {"result":"error","message":"App f5a4c56f_ha_ops_mcp can't update itself!"}
```

It is an upstream guard, not a permission this server can be granted —
`hassio_role: manager` and a valid `SUPERVISOR_TOKEN` make no difference
(Supervisor 2026.07.5). **Updating ha-ops-mcp is a Home Assistant UI action,
permanently.**

The old implementation was wrong in both halves of its premise. It fired the
POST from a `setsid`-detached child on the theory that Supervisor would accept
the request and tear our container down before the HTTP response could flush —
so the response had to be returned first, and the child's output went to
`/dev/null`. In reality Supervisor refuses instantly, nothing is torn down,
and discarding the output was the only reason the 403 stayed invisible for
three releases while the tool answered `triggered: true`.

- **No more detached child.** The POST runs inline (there is no teardown to
  race) and Supervisor's actual status and message are returned. A dropped
  socket or timeout is still treated as `initiated`, the way
  `haops_system_restart` handles its own teardown, so a future Supervisor that
  lifts the guard is detected rather than assumed.
- **`triggered: true` is gone from the self path** — it was a fiction. A
  regression test now asserts the tool never claims it.
- **Refusal without `allow_self` names the real cause** and the only route
  that works (Settings → Add-ons → HA Ops MCP → Update), instead of implying
  the flag would help. `allow_self=true` now only means "attempt it anyway and
  show me Supervisor's refusal".
- **Documented in `docs/HA_COMPATIBILITY.md`** under the Supervisor endpoints,
  next to the endpoint it constrains, so nobody rebuilds the workaround.

## 0.65.0

Maintenance release — **no runtime behaviour change**. Cut so the 0.64.x
documentation corrections ship, and so the self-update path added in 0.64.3
has something to actually update *to*.

- **Corrected a `run.sh` comment that contradicted our own CHANGELOG.** It
  claimed Supervisor drops saved options when a key leaves the schema. It does
  not — it stops validating and rendering them, but keeps the stored values
  verbatim. Verified on both instances: `transport: streamable-http` was still
  present in the saved options of two installs upgraded from ≤0.62.x, months
  after v0.63.1 removed the option. v0.63.0's entry had this right all along
  ("stored option values survive a schema change"); only the comment was
  wrong. Behaviour was always correct — the transport export is
  unconditional and the stored value decides nothing.
- **Recorded the v0.64.3 re-verification** on HA 2026.8.3: `all_pass` 16/16 on
  both instances, `built_against_ha` equal to live. Noted inline on the
  existing baseline rows rather than duplicating a near-identical entry whose
  only delta is a patch version. Also records that **0.64.2 was never
  deployed** — the self-update path could not fire it, so both instances went
  0.64.1 → 0.64.3 through the UI.

## 0.64.3

**A refused self-update is no longer silent.** `haops_addon_update` with
`allow_self=true` hands the Supervisor POST to a detached child so the warning
reaches the caller before the container is torn down — but that child sent its
output to `/dev/null`. When Supervisor declines the request (or accepts it and
the on-host build fails), the tool still answered `triggered: true`, nothing
restarted, and there was no way to find out why.

Observed on 0.64.1 → 0.64.2: two `triggered: true` responses, the container
never recreated, `state: started` and `version` unchanged both times. The
detach mechanism itself was verified working (a detached child runs as uid 0
and writes its output fine), so the rejection is Supervisor-side — precisely
the status code that was being discarded.

The child now appends its response *and* `HTTP_CODE=` to
`<backup_dir>/self_update.log`, and the tool returns that path as
`outcome_log` plus a line in the warning telling you to read it if nothing
restarts at all. `curl -sS` instead of `-s`, so transport errors are recorded
rather than swallowed too.

Note for anyone hitting this: a self-update that Supervisor refuses still
needs the Home Assistant UI (Settings → Add-ons → HA Ops MCP → Update), which
also shows the build error directly. The fix here buys diagnosis, not a
workaround.

## 0.64.2

**Compatibility bumped to HA Core 2026.8.3.** Both instances were upgraded and
`haops_tools_check` returns **`all_pass`, 16/16 groups, 0 broken tools** on each
— the first verification pass that includes the `config_flow` group. Release
notes carry no changes to the WebSocket command set, `.storage` schemas, the
recorder schema (still 53) or the REST endpoints we use; the changes are
integration-level. `BUILT_AGAINST_HA` moves 2026.8.2 → 2026.8.3;
`MIN_SUPPORTED_HA` / `MAX_TESTED_HA` are unchanged, since a patch release
cannot move the minor-granular window.

- **The config-flow endpoints are now in the API-surface inventory** in
  `docs/HA_COMPATIBILITY.md`, listed *per method* because the method is the
  part that bites: `POST /api/config/config_entries/flow` starts a flow,
  `GET|POST|DELETE .../flow/<flow_id>` reads / answers / discards one, and
  `GET` on the index is **not a route** (405). That inventory is the list HA's
  release notes get diffed against, so a surface missing from it is a surface
  nobody checks.
- **Two `KNOWN_GOOD_ENV.md` baseline rows** (Singapore + Poland, v0.64.1 on HA
  2026.8.3) with the full client stack: Claude Code 2.1.239, macOS 26.5.2
  (25F84), iTerm2 3.6.11, Bun 1.3.14, Node v26.5.0.
- **Settle-first caveat recorded.** Read mid-upgrade, SG reported 1604 entities
  and `automation_count: 0` (against 1969 / 50), PL 924 (against 1094) — those
  are integrations still loading, not losses, but any count comparison or
  `tools_check` run against a booting instance lies. Both settled to
  pre-upgrade levels (PL is 1093, one entity gone, not investigated).

## 0.64.1

**Fixes the `config_flow` check group shipped broken in 0.64.0.** It probed
`GET /api/config/config_entries/flow`, which does not exist: the REST index is
POST-only and answers **405 Method Not Allowed**, so the group reported `fail`
on every healthy instance and dragged `haops_tools_check` to
`partial_failure` (15/16). Verified against HA 2026.8.2 on both instances.
Config-entry *creation* was never affected — that path is a POST and works.

The endpoint reality, now pinned by tests:

| Surface | Verdict |
|---|---|
| `POST /api/config/config_entries/flow` (start a flow) | works |
| `POST /api/config/config_entries/flow/<flow_id>` (answer a step) | works |
| `GET /api/config/config_entries/flow/<flow_id>` (read pending step) | works |
| `GET /api/config/config_entries/flow` (list flows) | **405 — not a route** |
| WS `config_entries/flow/progress` (list flows) | works |

- **The check group now probes both halves properly.** The creation route is
  probed with a handler that cannot exist (`__haops_probe_nonexistent__`): HA
  answers `404 Invalid handler specified` before touching any integration, so
  the POST route is proven alive without a flow ever being created — the same
  trick `_probe_zha_ws` plays with an all-zero IEEE. The pending-flow listing
  is probed separately over WS. Losing only the listing now reports `partial`
  rather than `fail`, because creation still works without it. The group also
  fails loudly if HA ever *accepts* the impossible handler, since the probe
  would no longer be honest.
- **`flow_start`'s duplicate-flow warning actually works now.** It listed
  pending flows via the 405 endpoint, and the failure was swallowed by design
  (the listing is a convenience, not a precondition), so `in_progress` was
  silently always empty. It uses the WS command now, and names discovered
  flows from their `title_placeholders` — a zeroconf/dhcp flow is otherwise
  unidentifiable in a list.
- **Corrected a wrong claim in the tool docs.** `haops_integration_flow_start`
  said config flows are "REST, not WebSocket". The API is split: creating and
  answering are REST, the pending-flow listing is WS. The reason
  `haops_ws_command` still can't substitute is narrower and now stated —
  listing progress cannot create anything.

## 0.64.0

**Config entries can be created now.** ha-ops could read config entries, reload one and remove a
device, but nothing could *create* one — so any multi-entry integration was untestable end-to-end
from here, and the workarounds were all bad: `haops_ws_command` can't reach config flows (they're a
REST surface, not WS), `curl` with a Bearer token through `haops_exec_shell` is shaped exactly like
credential exfiltration and gets blocked by client-side permission classifiers, and hand-editing
`.storage/core.config_entries` means minting a ULID by hand, matching a sibling entry's key order,
taking a full Core restart, and skipping every validation the flow performs. Three new tools cover
the lifecycle generically, for every integration:

- **`haops_integration_flow_start(domain)`** — opens the flow, returns `flow_id` plus the step's
  `data_schema` (the exact fields it wants). Runs immediately: a pending flow creates nothing. Also
  lists other pending flows for that domain so you don't stack duplicates. If the flow needs no
  input at all, HA creates the entry during this call — unavoidable, since it happens server-side
  before we see a response, so the result flags `created_on_start` and audits it as the mutation it
  was.
- **`haops_integration_flow_step(flow_id, user_input)`** — the call that creates the entry, so this
  is the two-phase one. The preview shows the step's own `data_schema` next to what you're about to
  submit, and names any missing required field, so a typo costs a preview instead of a token. Flow
  validation (`already_configured`, slug checks) comes back in `errors` with `success: false` and
  nothing created.
- **`haops_integration_flow_abort(flow_id)`** — discards a pending flow, so an abandoned one stops
  showing up in Settings > Devices & Services. Can never touch an already-created entry. An
  already-gone flow reports `aborted: false` rather than erroring.

New `config_flow` group in `haops_tools_check` (16 groups now) probes only the flow *index*
endpoint — a plain GET that proves the route exists and we're authorised — because starting a real
flow would leave pending state in a user's HA, which a read-only health check must never do. A 404
there means HA moved the endpoint and entry creation is broken; that's the silent post-upgrade
breakage the group exists to catch.

**`haops_config_read` learned `json_path`.** Byte and line ranges are the wrong tool for a
`.storage` file: the whole registry is one line, so `lines` returns everything and `chunk` cuts
mid-token. `json_path` walks the parsed structure instead — `json_path=''` returns the top-level
shape (type + keys, no content), then `data` → `data.entities` → `data.entities.0.entity_id`, with
numeric segments indexing lists. Every response carries the node's keys / list length / item_keys,
so you can navigate a multi-MB registry without ever dumping it, and a truncated subtree says
"narrow the path" instead of pointing at byte offsets. The default oversized-file hint now points at
`json_path` for JSON rather than suggesting byte ranges.

**`haops_config_search(include_registries=true)` now covers storage-mode dashboards.** It globbed
`.storage/core.*` only, so a search for a card type or an entity used exclusively by a UI-created
dashboard came back empty — and an empty result reads as authoritative. `.storage/lovelace*` is
included now. Matches in single-line JSON are returned as a 400-char window centred on the hit
(with `match_offset`, `line_length`, `content_truncated`) instead of the entire line, which would
otherwise have dragged megabytes into a single result.

**`haops_ws_command` no longer implies a command exists.** It previews any `command_type` string,
because HA publishes no way to enumerate its WS commands — but a normal-looking preview + token
reads as "this will work", and an unrecognised type only fails at send time. The preview now carries
`command_type_verified: false` and says so. Deliberately still no allowlist: this is the documented
power-user escape hatch.

**Stale-session symptom documented.** After an addon restart or update the client holds a session
bound to the dead process, and every call — even parameterless ones — fails as
`-32602 Invalid request parameters`, which reads like a malformed call. README and
`docs/CONNECTIVITY_TROUBLESHOOTING.md` (new section #4) now name the symptom and the one-command
fix. The tool previews already warned about it for self-restart and self-update.

**`RestClient.delete` accepts 204.** A no-body success is a legitimate DELETE response; insisting on
200-plus-JSON turned a successful delete into an error. Non-JSON bodies on a success status are
tolerated too.

## 0.63.1

**The `transport` option is gone.** After v0.63.0 removed `sse` it was a radio group with a single
choice — pure noise in the Configuration tab. streamable-http on `/mcp` is now implicit. A stored
value from an older install is read only to log that it's being ignored. **And the option's
user-visible description was still telling people to keep `sse` as "the tested path"** — the
translation file was missed in v0.63.0, so the UI contradicted every other doc.

**`translations/en.yaml` was several releases stale in general** — it described `auth_enabled` as an
OAuth browser flow (static Bearer token has been the default since v0.62.0), gave the wrong
`backup_dir` default, and had no entry at all for `auth_mode`, `auth_token`,
`clear_oauth_on_next_boot`, `docker_prune_on_start`, `audit_log_reads` or the two backup-retention
options, so those rendered in the addon UI with bare key names and no help text. All present and
current now.

**Protection mode is documented where people actually look.** Turning Protection mode off (and
restarting the add-on) is what grants the Docker socket, but README and `docs/INSTALL.md` — the two
docs a new install reads — had a parenthetical and nothing respectively. Both now carry the enable
steps, the mandatory restart and *why* it's mandatory (Supervisor evaluates the mount at container
creation), plus a table of exactly what degrades if you leave protection on: the three
`haops_container_*` tools unavailable, `haops_esphome_build` unable to compile while
`haops_esphome_status` keeps working from the filesystem, `haops_docker_prune` and the startup
auto-prune skipped with nothing else reclaiming dangling images or BuildKit cache, and `docker`
reporting `skip` (never `fail`) in `haops_self_check` / `haops_tools_check` so `all_pass` stays
reachable. Same table added to `DOCS.md`.

Also corrected two stale lines in `docs/INSTALL.md`'s OAuth section: it still claimed OAuth was
enabled by default (static Bearer token has been the default since v0.62.0) and still described
"SSE or streamable-http" plus a plain-http issuer example.

## 0.63.0

**BREAKING: the `sse` transport is removed.** `streamable-http` is now the only HTTP transport.
SSE is the MCP spec's legacy transport, and its long-lived streams dropping on Supervisor-proxy
idle was the root cause of the pre-v0.34.0 "re-auth on every launch" symptom — it has been the
non-default since v0.34.0 and deprecated since v0.62.2.

- The addon Configuration's `transport` option no longer offers `sse`. An addon updated from
  ≤0.62.x whose stored options still say `sse` **starts normally on streamable-http** with a
  warning (stored option values survive a schema change, so failing to boot would be hostile);
  same fall-forward in the standalone entry point for a stale `config.yaml`. `serve_http()` itself
  refuses `sse` outright, and a test asserts no module calls `sse_app()` again.
- **If your MCP client points at `/sse`, re-add it against `/mcp`** — that endpoint is gone.

**OAuth setup is now documented properly.** OAuth stayed experimental but under-explained since
v0.62.0; the README's Authentication section now lists all five requirements (TLS terminator or a
localhost tunnel, a certificate-matching hostname resolvable from every client, `auth_issuer_url`
set to the exact HTTPS origin, `auth_mode: oauth`, and a client URL whose host matches the issuer
per RFC 8707), the client command, how to verify with `haops_auth_status`, and the operational
notes (store clearing, DCR caps). Also corrected a stale claim in `docs/INSTALL.md`: it told
Gemini CLI users that a static Bearer token was "not a workaround" and to set `auth_enabled: false`
— since v0.62.0 the token is a plain non-expiring header, so Gemini CLI (and any non-DCR client)
can authenticate normally. Its config example now shows the `headers` block.

## 0.62.2

**The `sse` transport is deprecated and will be removed in the next minor release.** It is the
MCP spec's legacy transport (replaced by streamable-http in the 2025-03 spec revision), and its
long-lived streams dropping on proxy idle was the root cause of the pre-v0.34.0 re-auth symptom.
It still starts, with a deprecation warning in both the addon log and the server log; the addon
default has been streamable-http since v0.34.0. If you're on `transport: sse`, switch to
`streamable-http` in the addon Configuration and re-add the server in your MCP client with
endpoint `/mcp`. Docs updated (the DOCS.md transport section still described sse as the
recommended default — stale since v0.34.0).

## 0.62.1

**Auto-generated Bearer token is now prefilled into the addon Configuration.** When `auth_token`
is blank in token mode, `run.sh` resolves the persisted token (or generates one), then writes it
back into the addon options via the Supervisor self-options API — same pattern as the
`clear_oauth_on_next_boot` self-reset. You copy the token from the Configuration tab's masked
field instead of fishing it out of a log line that scrolls away. Falls back gracefully (token
stays in `<backup_dir>/auth/static_token` + log) when the Supervisor call fails. Same trust
boundary as before: addon options and addon logs are both Supervisor-admin-gated.

## 0.62.0

**BREAKING: static Bearer token replaces OAuth as the default auth mode — adapting to Claude
Code's OAuth 2.0 TLS enforcement.** Claude Code ~v2.1.234+ (Aug 2026) began enforcing the OAuth
2.0 requirement (RFC 6749 §3.2) that token endpoints use TLS: it no longer sends OAuth token
requests to plain-`http` endpoints (localhost exempt; intended behavior upstream,
[claude-code#3320](https://github.com/anthropics/claude-code/issues/3320)). A fresh OAuth flow
against `http://<host>:8901` fails client-side with `Refusing to send credentials to non-https
token endpoint`; existing clients keep working on cached tokens until a full re-auth. Plain HTTP
on a trusted LAN is this addon's typical deployment, so the default moved to a mechanism that
conforms: a pre-supplied Bearer header involves no OAuth credential exchange.

- **`auth_mode: token` (new default).** Set `auth_token` in the addon Configuration (masked
  password field) or leave blank to auto-generate — persisted to `<backup_dir>/auth/static_token`
  (0600) and printed **once** to the addon log at generation. Connect:
  `claude mcp add --transport http ha-ops http://<host>:8901/mcp --header "Authorization: Bearer <token>"`.
  The header suppresses OAuth discovery entirely, which also lifts the hostname/resource-matching
  restriction — **raw-IP URLs now work** (VPN use). Enforced by a pure-ASGI constant-time
  middleware outside the MCP SDK auth stack; the sidebar panel (`/ui`, `/api/ui/*`) stays on HA
  ingress auth.
- **`auth_mode: oauth` is now EXPERIMENTAL** (default v0.27.0–v0.61.x, implementation unchanged).
  Only viable behind a TLS reverse proxy (+ `auth_issuer_url`) or from localhost.
- **Migration:** after updating, existing OAuth-connected clients get 401s. Grab the token from
  the addon Configuration/log and re-add the server with the `--header` flag (or set
  `auth_mode: oauth` to keep the old behaviour where TLS/localhost makes it possible).

**Multi-client concurrency hardening.** A shared static token makes several simultaneous Claude
Code sessions routine, so the races a single-client deployment never hit were found and closed
(full audit in the commit history):

- **Atomic confirmation-token claim.** Apply tools previously validated the token, awaited
  (backup/write), then consumed it — two concurrent applies with one token could both pass
  validation and run the mutation twice (duplicate SQL, duplicate shell commands). New
  `claim_token()` validates and consumes in one synchronous step; 29 apply sites across 18 tool
  files migrated. A failed mutation no longer re-arms the token — re-preview.
- **Staleness recheck on config writes.** `haops_config_apply` / `haops_batch_apply` now re-read
  the target under a per-file lock and refuse when it no longer matches the previewed content —
  previously a concurrent session's write was silently clobbered. Dashboard applies hold a
  per-dashboard lock across their drift recheck (was check-then-act across an await).
- **Atomic file writes** (tmp + `os.replace`) so HA never reads a half-written YAML.
- **Session attribution.** Audit/activity entries and confirmation tokens now carry a short
  per-connection session key — with one shared bearer token, "which client did this" stays
  answerable. Cross-session token claims log a warning.
- Smaller fixes: WS disconnect now fails in-flight commands immediately (was: every concurrent
  caller stalled to its 30s timeout); reference-index cache invalidated per request (was stale
  after any config edit — a live bug even single-client); backup filenames/ids collision-proof
  under same-second concurrent backups; ESPHome builds hold a per-node lock; Playwright captures
  capped to one concurrent Chromium.

## 0.61.2

**Verified against HA Core 2026.8.2** (today's patch). `haops_tools_check` → `all_pass`, 15/15 groups, 0 broken tools on the live Singapore instance — including the new `docker_prune` group. The 2026.8 device-registry split stays handled (`config_entries/get` → 104 entries, 12 removable), recorder schema still 53, ZHA WS commands alive. `BUILT_AGAINST_HA` advanced 2026.8.1 → 2026.8.2; the supported window is unchanged (2026.6–2026.8). Record-only — no behaviour change.

## 0.61.1

**`docker_prune_on_start` now defaults ON.** Prevention should be the default, not something you remember to enable. The safety envelope is unchanged and makes default-on correct: it fires **only** when the Docker socket is present (`docker_api` + Protection mode OFF — already a deliberate opt-in), and even then removes only dangling images and unused build cache, never a tagged image or a volume. Any install without the socket skips it entirely. Set `docker_prune_on_start: false` to disable.

## 0.61.0

**New `haops_docker_prune` — reclaim the disk that repeated addon rebuilds leave on the HA host.** Every `dev-deploy` / addon update leaves the host holding artifacts nothing references: dangling `<none>` images from superseded builds and, on BuildKit hosts, unused build cache. Over a dev stretch that grows to many GB.

- **Two-phase, dangling-only.** Preview reports reclaimable bytes (dangling image size + unused build-cache size) and a token; confirm prunes and returns `images_deleted` / `caches_deleted` / `space_reclaimed_bytes`. It only ever removes images referenced by no tag and no container, and cache referenced by no live image — **never a tagged image (HA Core, other add-ons, the current addon), never a volume, never `docker system prune -a`.** The dangerous "prune all unused images" mode exists in `DockerClient` as an explicit `dangling_only=False` flag that no tool path calls.
- **Opt-in `docker_prune_on_start` (default off).** A successful dev-deploy restarts the addon, so on a dev box turning this on makes each rebuild self-clean the image it just orphaned. Best-effort at startup: no socket / Protection mode on / an Engine error all skip cleanly, never blocking boot.
- **Health-visible.** `haops_tools_check`'s docker group now includes a read-only `disk_usage` probe, so reclaimable space shows up in a health run.
- Needs the Docker socket like the other container tools: `docker_api: true` (already declared) **and** Protection mode OFF.

Note: this is prevention, not a fix for existing bloat — Docker's own `system df` on a clean host shows nothing prunable. The `DockerClient` speaks the Engine API directly over the existing unix socket; no `docker` CLI involved.

## 0.60.3

Honesty fixes in the new ESPHome tool — both cases of reporting a value we hadn't actually established. Neither breaks anything; they make the output trustworthy.

- **`has_api` / `has_ota` are now null, not false, for package-based configs.** A node that pulls remote packages defines `api:` and `ota:` *inside* the package, which we deliberately don't fetch — so their absence from the local file proves nothing, and `false` was a claim we couldn't support. Nodes with a plain local config still report a real boolean, and a new `uses_packages` flag says which situation you're in.
- **`builder` reports `{checked: false}` when `include_builds=false`.** It previously said `available: false`, i.e. "the builder is missing", when the caller had simply asked us not to look.

Verified against the live instance: `haops_tools_check` → `all_pass`, 15/15 groups including the new `esphome` group.

## 0.60.2

More live-verification fallout, including one real bug in 0.60.0 and a documented "fact" that was simply wrong.

- **`haops_esphome_status` reported stale artifacts.** ESPHome's build path moved: current versions build into `<config>/esphome/.esphome/build/<node>/`, older ones into `/data/build/<node>/` inside the add-on's private volume. 0.60.0 looked only at `/data/build`, and the old tree is not cleaned up on upgrade — so after a successful compile the tool reported the *previous* build's artifacts. Here the sizes happened to be identical, which is exactly how this kind of bug survives review. Both locations are now checked and the newest mtime wins, with a `location` field naming which tree each artifact came from.
- **Artifacts no longer need Docker.** Because the current build path is under the config root, firmware sizes are a plain file read. The socket now only adds the legacy tree, and only `haops_esphome_build` (compiling) genuinely requires it — so a status call on a Protection-mode-on install gets real data with a scoped `impact` note instead of "unavailable". The claim in 0.60.0's docs and CHANGELOG that build output is unreachable without Docker was wrong, and is corrected in HA_COMPATIBILITY.md.
- **Default build timeout 600s → 110s.** MCP clients commonly give up at ~120s, so the old default guaranteed the *client* killed the call before the tool could answer — the caller got nothing, even though the compile was still running fine. 110s returns a real "still compiling, call again" response instead. Verified against a live cold build that took 251s. The response also now says that any artifacts listed alongside a timeout are from the previous build.

## 0.60.1

Two fixes from verifying 0.60.0 against the live instance — both found by reading the tool's own output rather than by a failure.

- **Nested substitutions now resolve.** A real node has `name: "pl-co2-lcd-${room_id}"` *inside* its substitutions block and `esphome.name: ${name}`, so one expansion pass stopped at `pl-co2-lcd-${room_id}`. Two nodes were consequently reported as "not adopted in HA" when both are adopted — a false negative that looks like a finding. Expansion now iterates to a fixed point, capped at 8 passes so a self-referential substitution terminates instead of spinning. References that can't be resolved (they come from a remote package we don't fetch) are left as visible raw text rather than blanked.
- **`entry_state` was always null.** A config entry's runtime state (`loaded` / `setup_retry`) exists only in HA's memory; `.storage/core.config_entries` has no such field, so reading it from the file could only ever report nothing. It now asks HA over the WebSocket and falls back to the file, matching how `haops_device_remove` gets `supports_remove_device`. Same lesson as the device-registry split, in the other direction: not everything the API returns is in the file.

## 0.60.0

**Device registry reads were broken on HA 2026.8 — found before shipping the upgrade.** Probing the live PL instance for the ESPHome work turned up something bigger: the device registry migrated to **storage version 3, minor 2** on 2026-08-05, and the plural `config_entries` list is **gone from storage**, replaced by singular `config_entry_id` / `config_subentry_id` plus `primary_config_entry`, `composite_device_id`, `split_at`.

- `haops_device_remove` as shipped in 0.59.0 read only the plural list, so on 2026.8 it would have refused **every** device with "no config entry supports removal". `haops_device_info` returned `config_entries: null`, and the refindex silently stopped drawing device→config-entry edges.
- The reason it went unnoticed: **HA's WebSocket payload still carries `config_entries`**, emitted by `DeviceEntry.dict_repr` and marked deprecated-but-kept. A compat shim on the API hides a storage break from anyone testing through the API — while a filesystem-first reader takes it head-on. Worth remembering as a category, not just this instance.
- Fixed with `storage_registry.device_config_entry_ids()`, which accepts both shapes; every caller goes through it. It ignores `composite_primary_config_entry` on purpose: that names the pre-split composite's former primary, not an entry the record belongs to, so unlinking it would target the wrong thing.
- `haops_device_info` now also reports `composite_device_id` / `split_at`, and the `devices` summary projection includes the new fields. Details and the verification in docs/HA_COMPATIBILITY.md.

**New tools: `haops_esphome_status` and `haops_esphome_build`** — closes the last of the rename-session gaps. `/config/esphome/*.yaml` was reachable only through the generic config tools, which can say what a file contains but not which node maps to which HA device, whether it's online, or how big its firmware is.

- `haops_esphome_status` maps every node config to its config entry, device, entity count and online state. Node parsing tolerates ESPHome's custom tags (`!secret`, `!lambda`, `!include`) and resolves `${substitutions}`; package fragments without an `esphome:` block are correctly not listed as nodes. The HA join is by **slug**, because case drifts between the config entry title and the device name (`pl-ir-blaster-down` vs `Pl-Ir-Blaster-Down`).
- `haops_esphome_build` runs `esphome compile` inside the ESPHome add-on's own container over the Docker socket — borrowing its PlatformIO/xtensa toolchain rather than adding hundreds of MB to this image to duplicate an add-on the user already runs.
- **`target_free_bytes` gives a fits/doesn't-fit verdict**, which is the point. The NOUS A5T (ESP8285, 1 MB) reported 372 KB free under Tasmota; its ESPHome image compiles to 483,296 bytes. That is a 110 KB overflow which otherwise only shows up as a failed flash — the tool now says so before anyone touches the device.
- Two builder facts corrected against the live container, both previously assumed wrong in the backlog: build output is in **`/data/build/<node>/`** (the add-on's private volume, so invisible to our filesystem and reachable only over Docker — not `/config/esphome/.esphome/` as planned), and the artifact layout differs by framework (`.pioenvs/<node>/` for Arduino/ESP8266, `build/` for ESP-IDF/ESP32).
- Timeouts abandon rather than kill, inherited from `haops_container_exec` — so the response says the compile is still running in the builder and a later call will report the finished artifact, instead of implying it stopped.
- `haops_tools_check` gains an `esphome` group: node parsing (filesystem, always checkable) plus builder reachability. `skip` when there is no `esphome/` directory, `partial` when nodes parse but the builder is unreachable — half the tool still works in that state.

## 0.59.0

Three gaps found during the PL plug-fleet rename, closed together. They came from one session that renamed ~90 entities across 22 plugs, so each is evidenced rather than speculative.

**`haops_entity_rename` can now rewrite its own references (`rewrite_references=true`).** A registry rename used to leave every dashboard card, automation, script and template pointing at the dead id — silently. It bit twice in that session, and both times only because `haops_dashboard_patch` happens to validate entity refs as a side effect; nothing would have caught a stale ref in an automation.

- Preview lists the rename **and** every file/dashboard it would change, with a unified diff per file. Apply does registry updates and rewrites in ONE rollback transaction, so `haops_rollback` undoes the whole thing.
- **Discovery is textual, not graph-based.** The reference index knows which files reference an entity, but only as well as its extractors do, and a missed extraction would mean a silently skipped rewrite — the exact failure being fixed. So the scan covers the file *universe* the index defines and a boundary-anchored regex decides. The index is still used, for the opposite job: naming references that live somewhere we refuse to write.
- **YAML is rewritten as text, not re-emitted**, so comments, quote style and blank lines stay byte-identical. A YAML round-trip can't promise that. Rollback of these edits restores the captured bytes verbatim for the same reason (new `verbatim` flag on FILE undo entries).
- Boundary rules that matter: `sensor.old` does not match inside `sensor.old_2`, `sensor.older`, or `weird.sensor.old`; the Jinja attribute form `states.sensor.old.state` gets its own pass since its leading dot is exactly what the main pattern rejects; and simultaneous renames don't chain (a→b plus b→c never turns a into c).
- Refuses to write a file that changed between preview and apply, rather than clobbering an edit made in between.
- Reports rather than touches: ESPHome node configs (a text edit there does nothing until recompile + flash), HA-managed `.storage` such as the Energy dashboard's prefs, and ids composed at runtime by a template.
- Off by default. The rename tool's old behaviour is unchanged when the flag is absent.

**`haops_registry_query` can no longer be confidently wrong.** It once returned two devices the live registry had already dropped; three removal attempts then failed with `Unknown device`. The backlog blamed a stale cache of ours — there wasn't one. The cause is that HA persists `core.*_registry` through a **debounced** `Store` save, so the file lags live state after any change, and the delay restarts on each further change.

- New `storage_registry.py`: reads report `provenance` (`source: file|websocket`, `file_age_seconds`, notes), and a read whose file mtime predates a registry write **this session made** is served from the live WebSocket registry instead. `fresh=true` forces live on demand.
- The write clock is stamped in the WebSocket client, matching any `config/*_registry/<write>` command — so no tool can forget to mark its own mutation, including registries HA adds later.
- Entity and device registry readers share the same loader, which also means a rename preview immediately after a rename batch no longer validates against a stale file (it would have rejected a valid target as "already exists").

**New tool: `haops_device_remove`.** Deleting a device was UI-only. It takes the config-entry unlink path — what the UI's Delete button does — and HA drops the device once its last entry is gone.

- Preview lists every entity that will disappear and `supports_remove_device` per config entry. When no entry supports it the tool refuses and **names the route that works** (ZHA → the `zha.remove` service; ESPHome → delete the node's config entry) instead of failing opaquely.
- States the discovery caveat up front: an MQTT/Tasmota device returns on the next announce unless the retained discovery topic is cleared.
- Token is bound to the previewed device id, so it can't be redirected at another device. Verification reads the live registry, since the `.storage` file cannot have caught up yet by definition.
- **Not rollbackable**, and it says so — a device can't be recreated from a savepoint.

`haops_tools_check`'s registries group gained a `config_entries/get` probe, because `supports_remove_device` is a runtime capability of the loaded integration and is absent from `.storage/core.config_entries` — the file cannot answer the question `haops_device_remove` has to ask.

## 0.58.0

**New tool: `haops_addon_update`** — update add-ons without leaving the session. It reloads the add-on store index first, which is the "Check for updates" click in the UI and the reason a release published moments earlier otherwise reports as already-latest.

- Two-phase confirmed, and the token is bound to the **slug** — a token minted for one add-on can't update another.
- Reports `already_latest` and does nothing when there's no update, rather than firing a no-op rebuild.
- **Self-update is refused unless `allow_self=true`.** Updating the add-on that hosts the MCP session can't return normally: Supervisor stops the container to rebuild, so the response never reaches the caller. With the flag set, the POST is handed to a detached child that waits ~2s, so the tool returns its "session will drop" warning *first* and Supervisor tears us down after.
- The reason for the flag rather than plain two-phase: v0.55.1 is precedent that an add-on update can produce a build that doesn't start (the MCP SDK 2.0 break). If that happens to a self-update, there is no way back in through MCP — recovery is the Home Assistant UI only. The warning says so in those words.
- Audit is written **before** firing a self-update: once Supervisor stops the container there's no chance to log, and an unlogged self-update is exactly the entry you'd go looking for when the add-on doesn't come back.

## 0.57.1

**`haops_self_check` now reports Docker access**, so the healthcheck answers "can I reach other containers?" without needing `haops_tools_check`. It also appears in the sidebar's Health tab automatically — that panel renders any check with a `status`, so no UI change was needed.

- `ok` with socket path + container/running counts when enabled; `skip` (never `fail`) when the socket is absent, since that is the default state and must not drag `overall` down to `issues_found`. A socket that is *present but unusable* is a genuine `fail`.
- The skip reason is deliberately terser than the container tools' — the Health tab truncates values at 200 chars.

**Docker access verified live** (see docs/HA_COMPATIBILITY.md): `docker_api` is **not** read-only. `read_only=True` is a bind-mount flag on the socket inode, not an API restriction, so `exec` works and `full_access: true` is unnecessary. The sharp edge is that Supervisor evaluates the mount at *container creation*, so turning Protection mode off has no effect until the add-on restarts.

## 0.57.0

**New tools: `haops_container_list`, `haops_container_logs`, `haops_container_exec` — reach other containers on the HA host.** This closes a gap between design and manifest: `haops_exec_shell` was always intended to be able to escalate to sibling containers (borrow the ESPHome toolchain, inspect a container with no API, debug another add-on), but `docker_api` was simply never declared, so Supervisor reported `docker_api: False` and there was no `/var/run/docker.sock` to talk to. It wasn't policy — it was an omission.

- `docker_api: true` added to the add-on manifest. **This grants nothing on its own:** Supervisor strips the capability while Protection mode is ON, and it defaults to ON. Each installation must deliberately turn protection off (Info tab) and restart. That checkbox is the opt-in gate, so the capability stays inert for everyone who doesn't want it.
- No docker CLI in the image — `connections/docker.py` drives the Engine API directly over the unix socket via aiohttp's `UnixConnector`, pinned to API `v1.41`.
- When the socket is absent the tools return the **remedy** ("turn off Protection mode, restart"), not a generic failure. The fix is a checkbox the user has to find, so the error has to name it.
- `haops_container_exec` is two-phase confirmed, and the token is bound to **both** the command and the target container — a token minted for a harmless command in one container can't be replayed against another.
- Docker's frame-multiplexed output is demuxed into separate stdout/stderr, tolerating both TTY-mode (unframed) output and a truncated final frame rather than raising.
- **Timeouts abandon, they don't kill:** the Engine API has no cancel-exec, so a timed-out command keeps running inside the target container. The response says so explicitly instead of implying it stopped.
- `haops_tools_check` gains a `docker` group that probes list + exec (execing against our own container, touching nothing else). It reports `skip` — not `fail` — when the socket is absent, so an install that never opts in still reaches `all_pass`.
- Security trade-off documented rather than buried: the socket reaches *every* container on the host, widening the add-on's blast radius from "all of Home Assistant" to "all containers on the machine". See SECURITY.md.

## 0.56.1

**Compatibility window moved to HA 2026.6 – 2026.8.** `haops_tools_check` returned `all_pass` (13/13 groups, 0 broken tools) against live **HA Core 2026.8.1**, so the window was bumped rather than left to warn on every startup. Recorder schema is **still 53** — unchanged across four HA releases. `compat.py`, the README/DOCS/HA_COMPATIBILITY tables, the verification history and a new `KNOWN_GOOD_ENV` baseline row all moved together.

## 0.56.0

**New tool: `haops_entity_rename` — bulk entity renames in one two-phase call.** Born from a real session: migrating the PL plug fleet to a `plug_<role>` naming convention took ~60 registry renames at two `haops_ws_command` calls each, and an attempt to script the bulk change via `haops_exec_shell` was (correctly) blocked by the safety classifier. Renaming is a first-class, common operation and now has a first-class tool.

- Each item: `{entity_id, new_entity_id?, name?, area_id?}` — any mix, many entities per call. `name`/`area_id` set to explicit `null` clear the override.
- All-or-nothing validation before a token is issued: existence, entity_id format, same-domain rule, collision checks against the registry **and** against other targets in the same batch.
- Per-item rollback savepoints; the returned `transaction_id` works with `haops_rollback` (new `rename` undo action restores the old id/name/area).
- Tool description spells out the sharp edges: HA migrates long-term statistics automatically, short-term history stays under the old id, and automation/dashboard references are NOT rewritten — sweep with `haops_references`/dashboard `entity_warnings` afterwards.

`haops_tools_check` and the audit classifier cover the new tool.

## 0.55.1

**Fixed: the addon failed to start after any rebuild, with `ModuleNotFoundError: No module named 'mcp.server.fastmcp'`.** The MCP SDK released **2.0.0**, which removes `mcp.server.fastmcp` entirely — `FastMCP` is renamed to `McpServer` under `mcp.server.mcpserver`. Every dependency was declared as an unbounded `>=`, and the addon image is built **on the HA host** at install/update time with no lockfile and no pre-built wheel, so the next rebuild resolved `mcp` to 2.0.0 and died on import before reaching any of our code. Nothing in ha-ops-mcp changed to cause this; the ground moved.

- **Every runtime dependency now has an upper bound** — capped below the next major for 1.0+ packages, below the next minor for 0.x packages (where 0.x projects put their breaking changes). `mcp` resolves to 1.29.0, the last 1.x, which still ships `FastMCP`. This is the actual fix: an on-host-built addon with unbounded dependencies is a time bomb, and this was it going off.
- **Import failure now explains itself.** A dependency `ImportError` at startup exits with a message naming the cause and what to do about it, instead of a bare traceback that reads like the addon is broken.

Migrating to the MCP SDK 2.x API is deliberately **not** part of this fix — it's a rename across the whole server surface and needs its own release.

## 0.55.0

> **⚠️ Broken on a fresh build — use 0.55.1 or later.** This and every earlier release fail to start with `ModuleNotFoundError: No module named 'mcp.server.fastmcp'` when the addon image is rebuilt after 2026-07-28, the day the MCP SDK published 2.0.0. Rolling back does not help — an older tag rebuilds against the same broken dependency resolution. See 0.55.1 above.

**The HA version this server works against is now recorded, checked, and reported.** Nothing in the tree said which Home Assistant release ha-ops-mcp was built or verified against, so "it broke after an HA update" had no baseline to diff against and the supported-window warning CLAUDE.md has always specified was never implemented.

- **New `src/ha_ops_mcp/compat.py`** — declares the built-against HA version (**2026.7.4**), the recorder DB schema seen there (**53**), and the supported window (**2026.5 – 2026.7**). One module, no enforcement: an out-of-window HA logs a warning and the server carries on. A newer HA is reported as *untested*, explicitly **not** as broken — HA ships monthly and any release will outlive its window within weeks.
- **Checked at startup.** The lifespan now resolves the live HA version (`.HA_VERSION` first, `GET /api/config` as fallback), stores it on the context — `ctx.ha_version` existed but was never populated — and logs a warning if it falls outside the window. Best-effort: an unreachable HA at boot is not a startup failure.
- **Reported by two tools.** `haops_system_info` gains a `compatibility` block, and `haops_tools_check` reports the same under `summary.compatibility`, so the model can see the version relationship without being told about it.
- **New `docs/HA_COMPATIBILITY.md`** — the prose half, and the thing to read after an HA update. Includes a full inventory of the HA API surface we actually depend on: 20 WebSocket command types, 9 REST endpoints, 10 Supervisor endpoints, 10 `.storage` files, 7 recorder tables. HA's breaking-change lists are overwhelmingly integration-level; this is the list to diff them against. Also records version-specific behaviour we've hit (ZHA removal on 2026.7, the Python 3.14 bump, the 2026.8 device-registry split).

**`haops_tools_check` now probes the ZHA WebSocket commands.** The zigbee group only ever read `zigbee.db`, which proves ZHA is installed and nothing about the WS surface — so when HA silently deleted `zha/devices/remove` and `zha/device/remove` (both answer "Unknown command" as of 2026.7), the same class of removal hitting `zha/devices/reconfigure` or `zha/topology/update` would have broken `haops_zha_reconfigure_device` and `haops_zigbee_scan` with no signal. The group now sends `zha/devices/reconfigure` with an all-zero IEEE: a live command rejects it before touching hardware, a removed one answers "Unknown command". `zha/topology/update` is deliberately not probed — it kicks off a 30-60s mesh walk, which is not health-check behaviour. Both commands verified live on 2026.7.4.

**HA Core's port is no longer assumed to be 8123.** HA 2026.8 changes the default for *new* HA OS installs to port 80 (existing installs keep whatever they had). `run.sh` hardcoded `http://homeassistant:8123` on the long-lived-token path, which would have left a fresh 2026.8 install unable to connect. It now probes 8123 then 80 and logs which it found, falling back to 8123 with a warning if neither answers. The Supervisor-token path (`http://supervisor/core`) was never affected.

## 0.54.3

**Fixed a WebSocket reconnect storm on Python 3.11+.** `_is_conn_alive()` tested the connection state with `str(state).endswith("OPEN")`, which relied on the pre-3.11 `IntEnum.__str__` returning `"State.OPEN"`. Python 3.11 changed `IntEnum.__str__` to return the integer, so `str(State.OPEN) == "1"` and the check was **always False** — every `send_command()` tore down and re-authenticated the socket, flooding the log with `connection is dead, reconnecting…` / `authenticated` cycles (up to ~10/s under load) and causing intermittent `HTTP 504` on the ingress UI Health tab (`GET /api/ui/self_check`) plus `close code=1000` clean-closes in HA's own WS health check. Latent since written; exposed when HA Core's bundled Python moved to 3.14. Now compares `state.name == "OPEN"`, which is stable across the `__str__` change and all supported `websockets` versions. Also **guarded the reconnect path with an `asyncio.Lock`** (double-checked) so concurrent `send_command()` callers can't each reconnect and clobber `self._conn`, orphaning each other's socket. Fixes #2.

## 0.54.2

**Orphan store files are now reaped.** Completes the manifest↔file reconciliation started in 0.54.1. A blob written to a store's `files/` dir *before* its manifest line was appended (e.g. a crash in that window) was invisible to the gallery/Timeline and never cleaned — slow wasted disk. Both the shell-output store and the capture store now **sweep orphan files** (any blob with no manifest entry) on init and after every save, logging a `WARNING` per removed file. Save is synchronous and single-threaded, so a just-written file is always already manifested by the time the sweep runs — no in-flight artifact is removed. Together with 0.54.1, both inconsistency directions are now handled: dangling entry (file gone) → warn; orphan file (no entry) → reap + warn.

## 0.54.1

**Dangling store entries warn instead of failing silently.** When a manifest entry survives but its backing file is gone (manual delete, volume hiccup), both the shell-output store and the capture-gallery store already soft-failed to `None` (the UI shows a 404 on expand/view) — but said nothing in the log. Now they emit a `WARNING` naming the id + path, so the manifest↔file inconsistency is visible instead of silent. Warn-only: no self-heal, no orphan sweep, never raises — the read path stays a soft-fail, not a crash.

## 0.54.0

**`haops_exec_shell` output is now persisted and visible in the Timeline.** Shell output used to be returned to the model and then lost — once the context rolled over, there was no record of what a command actually printed, and nothing for a human to look back at. Now every run is saved durably and surfaced inline on its existing Timeline row.

- **New `ShellOutputStore`** — a managed `shell_output/` dir (manifest + per-run `files/<id>.json`), mirroring the captures store: append-only manifest, retention prune (newest `max_count`, older than `max_age_days`), 1 MB-per-stream cap. Defaults to `<backup.dir>/shell_output`; tunable via `shell_output.*` config or `HA_OPS_SHELL_OUTPUT_*` env (`max_count=500`, `max_age_days=30`).
- **Each run persists + audits a link.** `haops_exec_shell` saves full stdout/stderr and stamps an `output_id` into its audit entry. Persistence is best-effort — a store failure never breaks the tool's return.
- **Timeline shows it inline.** Expanding an `exec_shell` row lazy-loads the output (`GET /api/ui/timeline/shell_output?id=…`) and renders stdout / stderr boxes + an exit-code chip, mirroring the diff lazy-load. Legacy rows (no `output_id`) degrade cleanly — no box, no error.
- **Timeout path hardened.** On timeout the run now persists partial output, records `exit_code=None`, and the best-effort output drain is **bounded** so a grandchild process holding the pipes can't re-introduce a hang.

The tool's MCP response shape is unchanged (the model still gets stdout/stderr inline, capped at 50k). Output rendering uses `x-text` (no markup injection). Storage is ha-ops-admin data, not HA state, so it stays out of the MCP surface — managed in the ingress UI, audit-logged for traceability.

## 0.53.3

**Captures are human-viewed by default; model-vision is opt-in.** Pushing image bytes into the model's context costs tokens (vision tokens + the client's base64 text-echo). Routine "show me this view" shouldn't pay that — the ingress gallery already serves the image in your browser for free.

- **Captures-tab deep-link.** `…/ui#capture=<id>` opens the Captures tab and auto-opens that capture in the lightbox. The newest capture is always card #1, so "just took it" needs no link at all; the deep-link is for pointing at a specific older capture.
- **`haops_ui_screenshot` view_hint reworded** to lead with the browser path (0 model tokens), with `haops_capture_show` flagged as the token-costing fallback.
- **`haops_capture_show` description reframed** as "only when the model must analyze the pixels" (visual-regression / chart-jaggedness checks), not the default viewer.

No behavior change to capture/render; this is about *who looks* and the token cost of each path.

## 0.53.2

**`haops_capture_show` payload trimmed further.** The MCP client renders the returned image *and* echoes its bytes as a text block; at JPEG q82 / 900px even that echo could exceed the client's text-output cap. Lowered the defaults to **768px / quality 70** — still legible for layout/value checks, with a meaningfully smaller payload. `max_px` remains overridable for more detail.

## 0.53.1

**`haops_capture_show` now returns JPEG, not PNG.** The MCP client echoes the returned image bytes as text as well as rendering them; a full-page dashboard PNG (multi-hundred-KB) blew that text budget. `capture_show` now downscales to **JPEG (q82, default long-edge 900px)** — a fraction of the size, still perfectly legible for visual review. Raise `max_px` for more detail.

## 0.53.0

**See captures without the base64/shell dance.** Viewing a screenshot used to mean either an inline base64 that blew the response token cap, or shelling into the host with `haops_exec_shell` (which also littered the audit Timeline with shell mutations). Both gone.

- **New `haops_capture_show(capture_id, max_px=1100)`** — returns a stored screenshot as a **native MCP image** content block, downscaled server-side (Pillow) to fit the budget. The read-only, one-call way for the assistant to *see* a capture. Errors cleanly on an unknown id or a trace zip (open those in the Playwright trace viewer). Classified `read/captures`; added to the `haops_tools_check` ui group (with a `pillow_available` probe).
- **`haops_ui_screenshot` no longer inlines base64 by default.** It returns `capture_id` + `saved_path` + metadata (tiny) and a `view_hint` pointing at `haops_capture_show`. Pass `inline=true` to force the old inline behavior (still capped — over-cap images point you at `capture_show` regardless).
- New dep: **Pillow** (manylinux/Debian wheel) for the downscaler.

Tool count 77 → **78**. 694 tests green, ruff + mypy --strict clean.

## 0.52.3

**Captures show the actual console errors, not just a count.** "1 err" told you nothing actionable. Captures now store the real console-error **messages** (`CaptureEntry.errors`, capped 20), and the Captures-tab "N err" badge is a toggle that expands the message list inline. The count (`console_errors`) is still kept as the quick badge. Captures taken before this version show a "count only — predates message capture" note when expanded.

## 0.52.2

**Sourcemap-noise fix, take 2.** v0.52.1 aborted the source-map / `/node_modules/` requests to kill the 404 — but an *aborted* request itself logs `net::ERR_FAILED` to the console, so the capture error-count still read "1 err", just for a different phantom. The driver now **fulfills those requests with an empty 204** instead of aborting, so nothing is logged and the console-error count reflects real errors only.

## 0.52.1

**Screenshot defaults + console-noise fix.** Tuning after the v0.52.0 shakedown.

- **Default viewport is now 16:10 desktop (1280×800)** instead of 1280×2400. The old tall default padded short views with a big black band under `full_page`; `full_page` still grows the capture to the real content height, so nothing is cut — short views just stop at their content instead of a fixed 2400 px. Applies to all `haops_ui_*` tools; override per-call with `viewport_width`/`viewport_height`.
- **Mobile preset.** All `haops_ui_*` tools gained a `device` param. `device="mobile"` (aliases `iphone`/`phone`) renders at iPhone-17-Pro-class **402×874 @3× DPR with touch**, so captures match the single-column mobile layout the HA companion app shows. Default `""` = desktop. A preset overrides the viewport for that call.
- **Source-map 404s muted.** Headless Chromium resolved `//# sourceMappingURL` references shipped in some HACS card bundles (e.g. `@webcomponents/scoped-custom-element-registry` → a `.ts` under `/node_modules/`); those sources aren't published, so every capture logged one harmless 404 and the console-error count read "1 err" on every shot. The capture driver now aborts `**/node_modules/**` and `**/*.map` requests (served card JS lives under `/frontend_latest/` and `/hacsfiles/`, never `/node_modules/`), so the error count reflects real errors only.

## 0.52.0

**Capture gallery in the sidebar.** The screenshots and traces produced by `haops_ui_screenshot` / `haops_ui_trace` now have a home: a new **Captures** tab in the HA Ops ingress UI to view, download, annotate, select/delete, and prune them. No new MCP tools — capture artifacts are ha-ops-admin storage (the addon's own files), not Home Assistant state, so management lives in the ingress UI, not behind MCP.

- **`CaptureStore`** (`safety/captures.py`) — manifest+files store mirroring `BackupManager`'s append-only-jsonl + atomic-rewrite + retention pattern. Lives under `<backup.dir>/captures` by default (override `captures.dir` / `HA_OPS_CAPTURES_DIR`); retention is newest-`max_count` (200) + `max_age_days` (30), enforced on init and after every save. Adds the gallery operations backups don't have: read-bytes (download), delete-by-id, annotate (note / change-link), lookup-by-transaction.
- **Captures tab** — thumbnail grid (screenshots inline, traces as download cards) with per-item metadata (view, timestamp, size, nav ms, console-error count, change-link), editable notes, click-to-zoom lightbox, multi-select + bulk delete, and two-phase **Prune / Clear all** mirroring the Backups tab. New ingress endpoints: `GET /api/ui/captures`, `GET /api/ui/captures/{id}` (inline/download), `POST /api/ui/captures_delete|captures_annotate|captures_prune`. Mutations are audit-logged with `source: "sidebar"`.
- **Timeline ↔ capture link.** `haops_ui_screenshot` / `haops_ui_trace` gained `note` + `transaction_id` params; pass a change's transaction_id and the capture is tied to it. The Timeline then renders a thumbnail (or trace-download link) on the matching change row — visual before/after right in the audit feed.

No new MCP tools (still 77). Full suite green (added `tests/test_captures.py` + capture-route tests in `tests/test_ui_routes.py`); UI verified headless (Captures tab + lightbox, light/dark, zero console errors).

## 0.51.0

**Drift guard + headless interaction/trace + native user management.** Three independent additions (71 → 77 tools).

- **`haops_dashboard_apply` stale-token drift guard.** Apply now re-fetches the live dashboard and compares it to the token's `old_config`; if it changed since the preview, the apply **refuses** (doesn't save, doesn't consume the token) instead of silently clobbering the newer edit — re-preview to proceed. (Proceeds if the re-fetch returns nothing, so a transient read doesn't block a legit apply.) See HA_QUIRKS → "Confirmation tokens are NOT auto-invalidated".
- **`haops_ui_interact`** — drive a Lovelace view through scroll / click / tap actions (default: a full-page scroll sweep) and capture the main-thread long-tasks + console errors that occur *during* interaction. The core of the UI freeze-hunting work. Read-only/diagnostic.
- **`haops_ui_trace`** — record a Playwright CDP performance-trace (zip) of a view load, saved under the tool-results dir, for deep profiling. Read-only.
- **Native user management** via the HA admin WebSocket API (`config/auth/*`) — no `.storage/auth` editing, no restart:
  - `haops_user_list` (read)
  - `haops_user_create` (two-phase) — name, admin, local_only, optional password
  - `haops_user_update` (two-phase) — rename / group / `is_active` (disable–enable)
  - `haops_user_delete` (two-phase, destructive) — refuses owners; backs up the auth entry first
  New `user` op-area; `haops_tools_check` gains a `user` group.

Built in parallel by subagents, integrated + committed per-feature. Full suite 655 green; Debian image smoke green.

## 0.50.0

**Debian base + server-side Playwright UI suite.** Major shift: the addon image moves off Alpine to Debian so it can run Playwright + Chromium (Alpine/musl is unsupported by Playwright), unlocking server-side dashboard screenshots and load-performance capture. The version jump to 0.50.0 marks the base-image change.

- **Debian base swap.** `Dockerfile` → `ghcr.io/home-assistant/{arch}-base-debian:trixie` (Python 3.13 via apt), `build.yaml` updated. Wheels-only install (`--only-binary=:all:`, no compiler toolchain); **Chromium-headless-shell** (not full Chromium) via `playwright install --with-deps`. The browser layer is installed *before* the project source so code changes don't re-download Chromium. Image ≈ 1.5 GB. ⚠️ The Supervisor rebuilds this **on the HA host** — first build pulls the base + browser (several minutes; slower on low-power hosts).
- **`haops_ui_screenshot`** — render a Lovelace view headless and return a PNG (saved path + base64) + capture metadata. For visual checks / before-after comparisons.
- **`haops_ui_perf`** — load-performance metrics for a view (nav timing, FCP/LCP, CLS, long-tasks, JS heap, shadow-DOM-aware DOM/card counts), raw and unscored. Both are read-only and require a Home Assistant **long-lived access token** in `ha_token` (the frontend session; Supervisor tokens aren't accepted by the frontend). Auth is injected via `localStorage['hassTokens']`.
- **`scripts/smoke.sh`** — in-image runtime/contract test (every tool module imports, DB drivers import, real Chromium launch). Catches base-image-swap breakage the mock-based pytest can't. Gate for the swap.
- **`dev-deploy.sh --ref <branch|tag|sha>`** — deploy a feature branch's working tree as the local addon without cutting a public release: PEP 440-valid dev version (`<base>.dev<YYYYMMDDHHMMSS>`), `ha store reload && ha apps update` so the shown version tracks the deployed code.
- **Docs.** HA_QUIRKS: confirmation-token staleness semantics; `custom:apexcharts-card` rejects `layout_options` ("Configuration error" — wrap in a stack for full-width in sections). BACKLOG: dedicated `ha-ops-user` service account; native user-account-management feature.

New tests: UI capture tools, supervisor-token regression, oauth migration. Full suite 624 green; Debian image smoke green (real Chromium launch).

## 0.40.1

**Supervisor API auth fix — use `SUPERVISOR_TOKEN`, not the configured HA token.** Every `http://supervisor/*` call (`haops_addon_list/info/logs/restart`, `haops_system_core`, core-log fetch, the tools_check supervisor probe) authenticated with `ctx.config.ha.resolve_token()`. That only worked because `run.sh` aliases an **empty** `ha_token` to `SUPERVISOR_TOKEN`. The moment a real HA **long-lived access token** is set in `ha_token` (e.g. to give a tool a frontend session, or for a dedicated service user), those calls sent a *Core user token* to the Supervisor → **HTTP 403** ("supervisor_info HTTP 403", addon tools + core power dead). New `addon._supervisor_token()` prefers the `SUPERVISOR_TOKEN` env var (always present in the addon) and falls back to the configured token only for non-addon/dev runs. Applied across `addon.py`, `utils/logs.py`, and the tools_check probe. + regression test. Found on a live deploy that set a custom token; everything else (HA Core REST/WS/DB/filesystem) was unaffected.

## 0.40.0

**OAuth store moved to a survival volume + a dev-deploy branch mode.** Groundwork so a future base-image migration (and any addon reinstall/slug-change) doesn't cost data or client re-auth.

- **OAuth store now defaults under `<backup_dir>/auth/` (i.e. `/backup/ha-ops-mcp/auth/oauth.json`), not `/data`.** `/data` is the addon's private volume — the Supervisor **wipes it on uninstall or a slug change**, so the old default meant every MCP client had to re-register (re-auth) after a reinstall. `/backup` is a mapped volume that survives uninstall *and* isn't swept into HA snapshots, so tokens stay both durable and out of backups. `auth.data_dir` resolution mirrors the existing `audit.dir` pattern (empty config value → derived from `backup.dir`); set `auth.data_dir` explicitly to override. (The audit log already lived under `backup_dir` and already survived — this brings OAuth in line.)
- **One-time legacy migration.** On startup, if the new location has no store but a legacy `/data/oauth.json` exists, it's copied over once (logged). Existing clients keep their registrations/tokens seamlessly across the update — no re-auth. The `clear_oauth_on_next_boot` wipe in `run.sh` was repointed to the new path (kept in sync with the Python derive).
- **`dev-deploy.sh --ref <branch|tag|sha>` (dev mode).** Deploys the working tree against a feature branch without cutting a public release: skips the strict "HEAD == latest tag" guard and stamps a **unique** dev version (`<base>-dev.<sha>.<time>`) so the Supervisor always rebuilds. For iterating on a branch (e.g. the upcoming Debian base swap) against a local addon while `main` stays the shippable build.

New tests: OAuth migration (copy-when-absent / noop-when-present / noop-when-no-legacy), `auth.data_dir` default. Full suite 615 green.

## 0.39.3

**`haops_system_core` reported `success: false` on a restart that actually worked.** Live test: `haops_system_core(restart)` bounced Core correctly (verified — REST/WS went 502 while down, then HA 2026.6.0 came back clean) but the tool returned failure. Root cause: Supervisor's `/core/{restart,stop,start}` endpoints **block until the operation completes**, so the POST exceeds `_supervisor_post`'s 30s timeout → `asyncio.TimeoutError` (whose `str()` is empty) → `{"error": "Supervisor API unavailable: "}`. The tool treated any error as failure; `haops_system_restart` already treats a drop/timeout as "initiated" — `system_core` now does the same. A timeout/connection-drop reads as `status: "initiated"` (success); only a real HTTP-status error (e.g. `HTTP 401/403` — auth/permission) is reported as `status: "failed"`. New `_core_post_outcome` classifier + 6 tests (restart-timeout-initiated, http-error-failure, stop-disables-watchdog-first, etc.). Full suite 612 green.

## 0.39.2

**`haops_zha_reconfigure_device` now resolves a device by friendly name.** Previously it accepted only ieee / device_id / entity_id — but `haops_zigbee_info` *returns* friendly names, so the natural round-trip (read a name, reconfigure it) failed with "could not resolve". Now matches the device's friendly name (`name_by_user`/`name`) case-insensitively. An ambiguous name (>1 matching device) deliberately does **not** resolve, so a reconfigure never fires at a guessed device. ieee / device_id / entity_id paths unchanged.

## 0.39.1

**Fixes for two v0.39.0 Zigbee tool bugs found on first live use** (both root-caused against the live instance, not guessed).

- **`haops_zigbee_info` + `haops_zha_reconfigure_device` — `too many values to unpack (expected 2)`.** Both share `_zha_ieee_map`, which did `for kind, val in dev.get("identifiers")`. The HomeKit integration stores **3-element** identifiers (`["homekit", "<id>", "homekit.bridge"]`), so the strict 2-tuple unpack threw the moment it walked past the HomeKit bridge — taking down both tools for the entire registry on every call. Now indexes defensively (`len(el) >= 2`, `el[0]`/`el[1]`) over both `connections` and `identifiers`. Verified on the live registry (238 devices, incl. the offending HomeKit bridge): 28 ZHA devices mapped, coordinator firmware `CodeRevision 20250321` surfaced, no crash.
- **`haops_zigbee_scan` — false "Topology scan request failed: Timeout".** `zha/topology/update` is the correct command, but it's long-running: HA only returns the WS result after the whole mesh has been walked (verified live: no reply in 15s, and no error frame — an unknown command would error immediately). The tool awaited the result with the default 30s timeout and reported failure even though the scan had started. Now fires with a short timeout and treats the timeout as `status: "initiated"` (the scan runs server-side and refreshes `zigbee.db` regardless); a genuine fast error still surfaces.

New regression tests for both (the HomeKit 3-tuple mapper case and all three scan outcomes). Full suite 604 green.

## 0.39.0

**Zigbee/ZHA tooling + closing the 2026-06-05 shell-gap inventory.** A long coordinator-flash session had to drop to `haops_exec_shell` repeatedly because no first-class tool existed (enable an entity, read the zigpy mesh, stop/start Core, reconfigure a ZHA device). Each shell reach was a tool gap; this release closes them.

- **`haops_entity_disable` → `haops_entity_toggle` (BREAKING rename).** The tool is now symmetric: `enable=true` flips a disabled entity back on (`disabled_by` → `null`), `enable=false` (default) disables. The old name is **removed**, not aliased — downstream callers will see it no longer exists. Also **fixes a latent bug**: `entity_disable` recorded a `UndoType.ENTITY` savepoint, but `_execute_undo` had no `ENTITY` branch, so rolling back a disable silently failed ("unsupported undo type"). Rollback of toggles now works both directions. Note: enabling/disabling a ZHA entity reloads the ZHA config entry (~30s) and can wedge some devices (e.g. Aqara FP1) until a reconfigure.
- **`haops_zigbee_info` (read-only).** Coordinator firmware/metadata + per-device `last_seen`, LQI-at-coordinator, parent/relationship, and a stale-device list — read straight from `<config_root>/zigbee.db` (the zigpy SQLite DB, separate from the recorder) plus `core.device_registry` for names. The `_v<N>` table suffix is discovered at runtime (it shifts across zigpy releases). Replaces ~6 raw `sqlite3` shell round-trips per session.
- **`haops_zigbee_scan`.** Forces a fresh zigpy topology/neighbor scan so LQI/route data isn't the hours-old snapshot zigpy keeps by default. Re-read `haops_zigbee_info` after ~30-60s.
- **`haops_zha_reconfigure_device`.** Two-phase ZHA "Reconfigure device" (re-interview + re-establish report bindings) by ieee, device_id, or any entity_id. This is the only thing that recovers a device wedged by a ZHA reload (coordinator flash, entity toggle) — an on-device reset button does not.
- **`haops_system_core(stop|start|restart)`.** Supervisor-driven Core power control. Unlike `haops_system_restart` (which asks a *running* HA to restart itself), this can fully **stop** Core — needed to free a resource HA holds, e.g. a serial port for in-place Zigbee coordinator flashing. `stop` disables the Supervisor watchdog first (else it revives Core in seconds); `start` re-enables it. HA OS / Supervised only.
- **`haops_monitor_entity`.** Polls one entity (or a named attribute) live for a fixed window and returns the time series plus stats (count, change count, distinct values, numeric min/max/mean/stdev). For averaging a noisy reading before deciding (e.g. jittery Zigbee LQI) or watching a value settle. Fully configurable duration, hard ceiling 600s; long windows can exceed the MCP client request timeout (documented in-tool). For hours/days use `haops_entity_history` (DB-backed) instead.
- **`haops_ws_command` (escape hatch).** Generic Home Assistant WebSocket passthrough for the long tail of WS-only admin commands (registry updates, `zha/*`, `lovelace/*`, diagnostics) with no first-class tool. **Deliberately no type allowlist** — this is a power-user tool and `haops_exec_shell` already exists, so an allowlist would be theatre, not a boundary. Read-shaped command types execute immediately; everything else is two-phase for audit + an explicit apply gate (not a security guarantee — read the preview).

All new tools are audit-logged and wired into `haops_tools_check` (new `zigbee` group). New tests for every tool; full suite 600 green.

## 0.38.0

**Hardware access — USB/serial device passthrough.** The addon now requests generic USB access (`usb: true`) plus auto-mapped UART nodes (`uart: true`) in `config.yaml`. Previously the container could *see* `/dev/ttyUSB*` but the cgroup device filter denied `open()` in every mode (`EPERM`), so any tool that needed raw serial — notably flashing the Zigbee coordinator in place — was blocked.

- **Why:** in-place Zigbee coordinator firmware flashing (Sonoff ZBDongle-P / CC2652P) via `haops_exec_shell` + `cc2538-bsl`, without unplugging the dongle to a laptop. The same grant covers any other USB peripheral a tool may need.
- **Scope note:** this is a deliberate capability expansion. Combined with `haops_exec_shell`, the addon can now read and write any USB/serial device the host exposes. It sits behind the same shell-access trust boundary already documented under Safety — treat the addon like SSH-to-production.
- **Requires a rebuild** to take effect (Supervisor → addon → Update / Rebuild). The device cgroup is applied at container creation, not at runtime.

## 0.37.0

**Design System v1.1 brand mark + Timeline/Health polish.**

- **New brand mark** (DS v1.1 — robot hand gripping a cone drill bit, cyan/indigo/green on navy). Addon store icons swapped: `icon.png` → 256² mark, `logo.png` → the wide `ha-ops` wordmark lockup. The sideload header now shows the inlined mark beside "HA Ops", and the page favicon is the real mark (inline SVG data-URI — the server serves only `/ui`, so brand assets are inlined, not `<link>`ed).
- **Removed the "Show reads / Mutations only" filter chip** from the Timeline — it was clutter. The Timeline shows mutations + destructive operations; read-only calls are still logged to `activity.jsonl` for forensics, just not surfaced in the UI. (The backend `classes` query param is retained.)
- **Health → Tools check:** per-test `ok`/`fail` badges now right-align in a column under the group `pass`/`partial` badge, instead of leading each row — matches the block convention and reads far cleaner.

## 0.36.5

**Timeline rows: move the timestamp to the right.** The date led every row and crowded the identity. It's now right-aligned and faint, so each row reads left-to-right as area-icon + tool + type, with the timestamp parked on the right edge. Left content wraps independently of the date (verified desktop + 390px mobile).

## 0.36.4

**Simplify Timeline summaries — drop redundant verb prefixes.** The `type` tag already names the action, so the summary line now shows just the payload: `service_call` → `recorder.purge_entities` (was "Called …"), `db_execute` → the raw statement (was "Executed SQL: …"), `exec_shell` → the raw command (was "Ran shell: …"). The `(no summary)` fallback was already retired in v0.36.2.

## 0.36.3

**Timeline row redesign.** Reworked how each row reads, per operator feedback.

- **Removed** the intro paragraph and the op-class legend / "what do the tags mean?" toggle — the row should speak for itself.
- **New row order:** date · area-icon + area name · tool · **type** · *(error only on failure)*. The area icon now leads instead of trailing where it was lost.
- **Operation-specific `type`** replaces the one-size `READ`/`EDIT`/`DELETE` pill. It now reads the actual action — `service call`, `db delete`, `db write`, `patch`, `new file`, `remove`, `delete helper`, `list`, … — at the same text size as the rest of the row, with a small risk-colored dot (neutral / amber / red) carrying the read/mutate/destructive tier. `service_call` is no longer mislabeled "EDIT".
- **Dropped the `ok` badge** — success is the default; only failures show an `error` tag.

New `type_label()` in `safety/classification.py` (db-verb + config create/patch aware) drives the label; surfaced as `type` on each Timeline entry. Verified headless in both themes. 583 tests pass.

## 0.36.2

**Fix: header was not responsive — the theme toggle fell off-screen on mobile.** On a phone-width viewport the single-row header overflowed, pushing the theme-cycle button past the right edge (measured x≈463 on a 390px screen) so it was untappable — which read as "the toggle doesn't work." The wordmark also wrapped and "Last refreshed" clipped.

Header is now `flex-wrap` with the right-hand group pinned (`ml-auto shrink-0`) so the theme toggle stays on-screen; version (`hidden sm:`) and last-refreshed (`hidden md:`) are progressively hidden on narrow screens; wordmark/tabs `whitespace-nowrap`; page padding tightens to `p-4` under `sm`. Verified headless at 390px (toggle right edge 374 < 390) and on desktop (both labels return).

**Also:** retired the `<tool> (no summary)` Timeline fallback. Now that read-only calls are logged, many tools hit it; added bespoke summaries for `service_call`, `scene_activate`, `script_run`, `automation_trigger`, `integration_reload`, `system_reload`, `system_backup`, `db_purge`, `helper_*`, and a clean humanised generic (`Entity list: light`) for everything else.

## 0.36.1

**Fix: light/dark toggle did nothing after the v0.36.0 DS adoption.** The token color utilities (`bg-surface`, `bg-op-mutate-bg`, …) were never generated, so surfaces never switched and pills had no fill — only the CSS `--vars` flipped, with nothing consuming them.

Root cause: `tailwind.config` was assigned **before** the Tailwind Play CDN `<script>` loaded. The Play CDN ignores `theme.extend` when config is set ahead of it (the old `{darkMode:'class'}` survived by luck; the new token colors did not). Moved the config assignment to a `<script>` **after** the CDN tag — the documented pattern. Verified headless in both themes: body background now switches `#f9fafb` ⇄ `#111827` and all op-class pills/area icons render.

## 0.36.0

**Adopt Design System v1.0 in the sideload UI + rename the mutate pill to `EDIT`.** Wires the design team's token system (`docs/design_system/`) into `static/ui.html`, retiring the four hand-rolled `sev-*` classes.

- **Tokens inlined.** `colors_and_type.css`'s two-tier token set (primitive ramps → semantic `--surface/--text/--border/--op-*/--state-*/--diff-*` …, light on `:root`, dark under `.dark`) is inlined into the `<style>` block — inlined rather than `<link>`ed because the server serves only `/ui`, keeping it buildless + offline.
- **Tailwind config** extended to expose the semantic tokens as utilities (`bg-surface`, `text-text-muted`, `bg-op-mutate-bg`, `text-diff-add`, …) that resolve through the CSS vars, so both themes work without `dark:` pairs.
- **`sev-*` gone.** Every call site migrated to op-class / state tokens: Health + tools_check status badges, the Timeline op-class pills and `ok`/`fail` badge, the diff viewer, the Revert/danger buttons, the paired-row link chip, and inline result banners. Surfaces/text/borders swept to `surface-*`/`text-*`/`border-*` tokens (also fixes the dead `dark:hover:bg-gray-750`).
- **Area icons.** Self-hosted Lucide sprite (`area-icons.svg`, ISC) inlined into the document; each `·area·` tag now renders its subsystem glyph (`currentColor`, never icon-only — text label retained for a11y).
- **Pill rename**: the `mutate` op-class now reads `EDIT` (was `MUTATE`); internal `op_class` value unchanged.

Buildless, offline, dark-parity, and "color is never the sole signal" constraints all held. 572 tests pass (UI tests unaffected). Visual check in both themes recommended after deploy.

## 0.35.0

**Timeline op-class + area classification, read-only activity logging, and a Design System brief.** Every Timeline row now carries an **op-class** pill (`READ` / `MUTATE` / `DELETE`) and an **area** tag (`·database·`, `·automation·`, …) so an operator can see at a glance whether a row observed state, changed it recoverably, or did something irreversible — and which subsystem it touched. `db_execute` is refined by SQL verb (SELECT→read, UPDATE→mutate, DELETE/DROP/TRUNCATE→destructive); `config_*` writes derive a sub-area (automation/script/scene/config) from the file basename.

New `safety/classification.py` is the single source of truth mapping every registered tool to `(op_class, area)`; `AuditLog.log()` stamps both onto each entry, and the UI timeline endpoint derives them for legacy rows via the same function so old and new entries render identically.

**Reads are now logged too.** Read-only tool calls land in a separate `activity.jsonl` stream (rotated at 5 MB, one backup) via the central tool wrapper in `server.py` — no per-tool edits, no double-logging of mutations. The Timeline defaults to mutations-only; a "Show reads" toggle merges the activity stream in (persisted in `localStorage`). New `audit.log_reads` config option (default on; addon option `audit_log_reads`, env `HA_OPS_AUDIT_LOG_READS`) disables it for operators who don't want the volume. Clearing the audit log now also clears the activity streams.

UI adds the op-class pills, area tags, a reads filter, and a dismissible legend. The op-class colors reuse the existing `sev-*` classes as a stopgap — see the new `docs/DESIGN_SYSTEM_BRIEF.md`, which hands the design team a two-tier token system to replace them.

32 new tests (classification incl. SQL/path refinement, registry-coverage guard, audit stamping, activity stream, rotation, clear); 572 pass. ruff + mypy clean.

## 0.34.3

**Fix `haops_config_validate`: it called a service that returns nothing.** The tool POSTed `/api/services/homeassistant/check_config?return_response`, which HA rejects with `HTTP 400: "Service does not support responses. Remove return_response from request."` — `homeassistant.check_config` has no response object, so the tool always errored out.

Switched to the WebSocket `config/check_config` command, which returns the verdict directly (`{"result": "valid"|"invalid", "errors": <str|null>, "warnings": <str|null>}`) — also the path `CLAUDE.md` prescribes for config validation ("WebSocket config/check_config is the only option"). The dead REST call and its broken `call_service` + `return_response` WS fallback are removed. `_format_check_result` now also honours the explicit `result` field. Tests updated to the WS path; 540 pass. No tool signature change; `tools_check` already groups this tool under its WS self-check.

## 0.34.2

**Fix `haops_db_execute` write path: read-only state leaked across the connection pool.** Any write (INSERT/UPDATE/DELETE) issued *after* a prior `haops_db_query` failed with `(1792, 'Cannot execute statement in a READ ONLY transaction')` on MariaDB — and `attempt to write a readonly database` on SQLite. `EXPLAIN` of a write statement in the two-phase preview failed the same way.

Root cause: `query()` marks its connection read-only with a **session/connection-scoped** setting — MariaDB `SET SESSION TRANSACTION READ ONLY`, SQLite `PRAGMA query_only = ON` — which persists on the connection after it returns to the pool. A later `execute()` / `explain()` checking out that same pooled connection inherited the read-only state. No test caught it because none ran a read query before a write; a live MCP session does so constantly (every `haops_db_query` before a `haops_db_execute`).

Fix: added a `_set_writable()` backend counterpart to `_set_read_only()` (SQLite `PRAGMA query_only = OFF`, MariaDB `SET SESSION TRANSACTION READ WRITE`, Postgres `SET SESSION CHARACTERISTICS AS TRANSACTION READ WRITE`). `execute()` and `explain()` now reset writability on the connection, end the autobegun transaction, then open a fresh read-write transaction — so a connection poisoned by an earlier read can no longer block a write.

3 regression tests added (read-query-then-write at both backend and tool level). 540 tests pass. No tool signatures or descriptions changed; `tools_check` lock count unchanged at 63.

## 0.34.1

**OAuth provider hardening: cap client registrations + record `issued_at` on tokens.** Two defensive changes targeting the LAN-anonymous DCR surface and forensic gaps in the token store.

1. **`MAX_CLIENTS = 100` cap on `oauth.json` client registrations.** DCR is anonymous — anyone reachable on the LAN can POST to `/register`. Without a cap, a buggy client looping registration or a hostile peer could grow `oauth.json` unboundedly. On overflow, `register_client` evicts the oldest entries by `client_id_issued_at` (LRU-by-age) and also revokes any access/refresh tokens owned by the dropped client so a leaked dump can't smuggle live tokens past the cap. Eviction logs at WARNING. Cap is well above the steady-state count (production currently runs at 2 clients).

2. **`issued_at` field added to access + refresh token records and surfaced via `haops_auth_status`.** Previously only `expires_at` was stored; with the 30-day sliding TTL on access tokens, `expires_at` reveals nothing about when a token was minted. `issued_at` is stamped on both `exchange_authorization_code` and `exchange_refresh_token`, persisted in `oauth.json`, and rendered as ISO-8601 in `haops_auth_status` output. Pure forensic value — no behaviour change.

Drop on `tools_check` — no auth tool reference exists there. Lock count unchanged at 63. 537 tests pass.

## 0.34.0

**Switch addon default transport from `sse` to `streamable-http`.** Field-observed reliability problem on the SSE transport: long-lived `GET /sse` streams get torn down by the Supervisor IPv6 proxy after periods of idleness, and the MCP Python SDK's SSE handler (`mcp/server/sse.py:249`) raises `anyio.ClosedResourceError` on the next POST to that session. Client sees the POST 202-accept but never receives the JSON-RPC reply, surfaces as `MCP error -32602` and forces a manual `/mcp` reconnect every session.

Reproduced in production logs:

```
INFO:     fd0c:ac1e:2100::1:59808 - "POST /messages/?session_id=... HTTP/1.1" 202 Accepted
ERROR:    Exception in ASGI application
  File ".../mcp/server/sse.py", line 249, in handle_post_message
    await writer.send(session_message)
  File ".../anyio/streams/memory.py", line 218, in send_nowait
    raise ClosedResourceError
anyio.ClosedResourceError
```

`streamable-http` (single-endpoint POST/GET at `/mcp`, no `session_id` URL coupling, reconnect-safe by design) does not exhibit this pattern. Server already supported it via `_runner.py::serve_http` — only the addon option default needed flipping plus a schema-order cosmetic swap. Existing installs keep their saved `transport` value (Supervisor preserves saved options); only fresh installs pick up the new default.

`sse` transport remains available for clients that need it. Both code paths are still in `_runner.py` and both are tested. Connect snippets in `README.md` and `docs/INSTALL.md` now lead with the `--transport http ... /mcp` form and keep the SSE form as a legacy fallback. Endpoint description for port 8901 in the addon manifest updated to "streamable-HTTP / SSE transport" (order reflects which is the default).

No code change; no test change; tool count unchanged at 63. 533 tests still pass.

## 0.33.9

**Always export `HA_OPS_AUTH_ENABLED` from `run.sh` and guard issuer host derivation.** Two bugs surfaced when toggling `auth_enabled: false` on the addon — (1) bashio's `bashio::config 'auth_enabled'` only exports the env var when the option is *true-y*, so flipping to `false` left the env var unset and the Python default (`true`) won. The shell now reads the raw option and always exports the explicit boolean string. (2) IPv6 literal hosts (`fd00::1`-shaped Supervisor addresses) crashed the issuer-URL builder; now wrapped in `[ ]` per RFC 3986.

Tracking docs updated: `docs/SECURITY_REVIEW.md` and `README.md` retarget DCR re-auth references from the now-closed-as-duplicate #58607 to upstream root issue [anthropics/claude-code#43000](https://github.com/anthropics/claude-code/issues/43000), with SSE-transport addendum cross-posted.

## 0.33.8

**Addon Configuration: replace `auth_reset_marker` string with `clear_oauth_on_next_boot` boolean that self-resets after firing.** Marker pattern (set any new value to trigger a wipe) worked but felt indirect — the user described the desired UX as "a button" and a checkbox is the closest the addon Configuration form gets to one. Bool default `false`. When toggled on and saved, the next addon boot wipes `/data/oauth.json` and then writes the option back to `false` via Supervisor's `POST /addons/self/info` → `POST /addons/self/options` (GET-modify-POST because the Supervisor API replaces the whole options object rather than merging). On the boot after that, the flag is already false and the wipe is a no-op — same shape as ESPHome's "factory reset on next boot" pattern.

Failure mode: if the Supervisor self-write call fails (Supervisor unreachable, token rejected, network), the wipe has already happened but the flag stays `true`. The startup log emits a clear warning telling the user to toggle the flag off manually, otherwise every restart will wipe tokens. The wipe itself is the operation that has to succeed; the self-reset is convenience.

The previous v0.33.6 `auth_reset_marker` field was only live for ~one release before this replaced it; no migration path is needed because nobody had it set in saved options yet.

## 0.33.7

**Remove `haops_auth_clear` MCP tool — self-DoS by design, admin action moved to addon config.** The tool wiped the OAuth store (clients, access tokens, refresh tokens, auth codes) via the standard two-phase preview/confirm flow. Problem: the only client that could call it is the MCP client itself, and the wipe invalidates that very client's token. Calling `haops_auth_clear` always terminated the session that called it. Worse, the realistic use case — "auth is wedged, recover from it" — can't be served from the MCP surface at all because MCP dispatch is what's broken in that scenario. We had a tool that worked when you didn't need it and didn't work when you did.

v0.33.6 already shipped the correct path for this: addon Configuration → `auth_reset_marker` field. The shell-level marker wipes `/data/oauth.json` before the MCP server starts, which is exactly the layering this operation needs.

Removed: `src/ha_ops_mcp/tools/auth.py::haops_auth_clear` (registration + function), `tests/test_auth_tools.py::test_auth_clear_*` (3 tests). `haops_auth_status` stays — read-only, never had this problem. Docs (`docs/TOOLS.md`, `docs/HA_API_CAPABILITIES.md`, `README.md` tool count) updated. `CLAUDE.md` rewritten to point at the addon-config recovery flow.

Tools: 64 → 63. Tests: 534 → 531.

## 0.33.6

**Addon Configuration: `auth_reset_marker` field — wipe the OAuth store from the HA UI when MCP dispatch is dead.** The pain case: a client gets stuck on an expired or otherwise unusable access token, surfaces as `MCP error -32602`, and the natural recovery path (`haops_auth_clear` via the MCP server) is unreachable because dispatch itself is what's broken. Previous recovery required SSH into the addon container and `rm /data/oauth.json`, which is fine for the project author but unfit for any user who reaches "auth is wedged" via the panel.

`auth_reset_marker` is a free-form string option on the addon Configuration tab. The startup script (`run.sh`) compares the saved value against `/data/.auth_reset_marker`; if they differ and the new value is non-empty, it deletes `/data/oauth.json` and writes the new marker. Empty value = no-op. Same value as last run = no-op. Any *change* triggers exactly one wipe. Logged at warning level so the operations log shows when/why the store was reset.

Implementation is entirely shell + addon manifest — no Python changes, no new env var, no new `AuthConfig` field. The wipe runs before the MCP server process starts, which is the whole point: we don't want a wedged server to be responsible for unwedging itself. Schema entry is `auth_reset_marker: "str?"`, option default is `""`.

User flow: HA → Settings → Add-ons → HA Ops → Configuration → set `auth_reset_marker` to any new value (a timestamp works) → Save. Addon restarts, log shows the wipe, next `/mcp` reissues a fresh token against the now-empty store. The existing `haops_auth_clear` MCP tool remains the preferred path when the server is healthy.

## 0.33.5

**Raise `auth.access_token_ttl` default from 72h → 30d.** Field reality: ha-ops runs on a private LAN against a single HA instance, single admin user, single MCP client. The "minimise idle window for stolen tokens" argument from generic OAuth deployments doesn't load-bear here — anyone on the LAN with token-stealing capability already has 30 d via the refresh token, and revocation remains a one-call `haops_auth_clear`. With the access TTL now matching the refresh TTL (2592000 s) and sliding extension on use, idle expiry stops being a thing the user notices in practice. The config knob still wins for anyone running this in a less closed environment.

One-line change. No new tests.

## 0.33.4

**Raise `auth.access_token_ttl` default from 24h → 72h.** 0.33.3 corrected the regression where the dataclass default still said 1h, but 24h still surfaces `MCP error -32602` on long idle gaps — weekend pauses, multi-day review windows, anything that lets a session sit untouched past Friday afternoon. Single-user admin tool, refresh tokens already last 30 days, revocation is one `haops_auth_clear` call. Bumping the idle ceiling to 72h covers the realistic gap between active sessions without weakening anything an attacker who steals a token can already do for the next 30 d via refresh.

Sliding TTL still extends on use, so an actively-used session never expires; this only changes how long an idle session survives before forcing a fresh OAuth round-trip. `auth.access_token_ttl` in `config.yaml` continues to override.

One-line change. No new tests.

## 0.33.3

**Fix: `auth.access_token_ttl` default dropped back to 1h after 0.32.4.** 0.32.4 raised `DEFAULT_ACCESS_TTL` in `auth/provider.py` to 86400 s and added sliding TTL — but `AuthConfig.access_token_ttl` in `config.py` was still `3600`, and `server.py` passes the dataclass value into the provider, so the field default won. Net effect: every fresh deploy that didn't explicitly set `auth.access_token_ttl:` in `config.yaml` reverted to a 1h ceiling, and users kept hitting `MCP error -32602` on idle gaps > 1h despite the changelog claiming otherwise.

Two-line change: dataclass default → 86400, with a comment pointing at the sliding-TTL behaviour in `provider.py` so the next person doesn't drift them apart again. `config.example.local.yaml` documents both `access_token_ttl` and `refresh_token_ttl` knobs so the next deploy doesn't have to grep source to find them.

No code-path changes, no new tests — purely a default that should have moved with 0.32.4.

## 0.33.2

**Fix: addon ingress UI returned 502 / MCP-over-IPv6 returned RST — pre-bind the listener so it accepts both stacks simultaneously.** Confirmed working on HA OS production after `Update` from the addon panel. Releases 0.33.0 and 0.33.1 were withdrawn — both shipped one half of the regression.

Two-step regression that 0.33.2 closes for good:

- ≤ 0.32.x bound `0.0.0.0`. That broke MCP clients whose HTTP stack prefers IPv6 (Bun's `fetch`, used by Claude Code's MCP loader). HA OS's Avahi advertises `homeassistant.local` as both an A and a link-local AAAA record; RFC 6724 ranks v6 above v4, so the client tried v6 first, the kernel had no v6 socket, and replied with a TCP RST. Surfaced as "socket connection was closed unexpectedly" on `GET /sse` within ~30 ms, with no entry in the addon log.
- 0.33.1 (b065d91) changed the default to `::` on the assumption that the kernel sysctl `net.ipv6.bindv6only=0` would yield a dual-stack listener. In the HA addon container that assumption did not hold — the actual uvicorn socket still rejected v4-mapped peers (`curl http://127.0.0.1:8901/ui` and `curl http://[::ffff:127.0.0.1]:8901/ui` both got `Connection refused`), even though a freshly-created `socket.socket(AF_INET6)` reports `IPV6_V6ONLY=0`. HA Supervisor's ingress proxy connects to add-ons by IPv4 hostname, so opening the "HA Ops" panel surfaced as `502 Bad Gateway` / "The app seems to not be ready, it might still be starting" while MCP traffic over IPv6 kept working — which is why the regression was invisible in the MCP path that I'd been testing on.

Fix routes the SSE and streamable-http transports through a small runner (`src/ha_ops_mcp/_runner.py`) that pre-binds the listening socket itself: `setsockopt(IPV6_V6ONLY, 0)` *before* `bind`, then `Server.serve(sockets=[sock])` instead of letting uvicorn create its own socket. stdio transport keeps `mcp.run("stdio")` unchanged. Default host stays at `::` so both IPv4 (Supervisor ingress, `0.0.0.0:8901` host port-forward, IPv4-only MCP clients) and IPv6 (mDNS-AAAA-preferring MCP clients) work simultaneously. Users who set `HA_OPS_HOST` / `host:` in `config.yaml` to a literal IPv4 still get a plain `AF_INET` socket with no IPv6 logic.

## 0.33.1

**Fix: bind dual-stack (`::`) so IPv6 clients no longer get a kernel RST.** Default server host changed from `0.0.0.0` to `::`. The symptom was a Claude Code MCP "socket connection was closed unexpectedly" failure within ~30 ms of `GET /sse`, with no entry in the addon log. Root cause: HA OS's Avahi advertises `homeassistant.local` as both an IPv4 (e.g. `10.0.0.150`) and a link-local IPv6 (`fe80::…`) address. RFC 6724 ranks v6 above v4, so Bun's `fetch` (Claude Code) tries v6 first; with the listener on `0.0.0.0` only, the kernel has no v6 socket and replies with a TCP RST. The client surfaces that as a closed connection, never reaches the 401 / OAuth discovery path, and stays stuck.

Binding `::` makes Uvicorn accept on both families on Linux/macOS (default `IPV6_V6ONLY=0`). The HA addon's `ports: 8901/tcp: 8901` mapping forwards both stacks. Existing users who set `HA_OPS_HOST` or `host:` in `config.yaml` keep their override.

This also unblocks the same failure mode for any other MCP client whose HTTP stack prefers v6 — the pattern was specific to dual-stack mDNS, not to Claude Code.

## 0.33.0

**Collection-helper tools: `haops_helper_{list,create,update,delete}`.** Closes a gap that bit during real use — previously, an LLM asked to "add an input_boolean" had no working path through this MCP. The visible tool surface (`haops_registry_query`, `haops_entity_*`) implied the entity registry was the way, but inserting a row there is a no-op: HA's input helpers are owned by the per-domain collection subsystem in `.storage/<domain>`, not the registry, and the only API that creates them is the WebSocket `<domain>/{create,update,delete,list}` family. `haops_service_call` couldn't reach those either (REST `/api/services` → service calls only; collection commands are WS-native).

The new module wraps the WS collection API for all eight collection-helper domains: `input_boolean`, `input_number`, `input_text`, `input_select`, `input_datetime`, `counter`, `timer`, `schedule`. Same two-phase confirmation flow as the rest of the surface — preview returns a token, apply consumes it. `haops_helper_update` and `haops_helper_delete` accept `entity_id` (e.g. `input_boolean.foo`) and resolve to the collection id via the entity registry's `unique_id` mapping, with a slug-of-name fallback so freshly-created helpers are still resolvable before the registry catches up. `haops_helper_create` optionally accepts a target `entity_id` and renames via `config/entity_registry/update` in the same transaction; rename failure leaves the helper at its auto-derived id and surfaces `rename_error` instead of silently mis-reporting success.

YAML-defined helpers are intentionally out of scope for these tools — HA returns "not found" on collection-API mutations against them. Edit `configuration.yaml` with `haops_config_patch` and reload `input_<domain>` instead.

`haops_tools_check` gains a `helpers` group that probes `input_boolean/list` and `counter/list` to surface a broken WS collection API before a user session hits it. Config-entry helpers (`template`, `utility_meter`, `derivative`, etc.) are NOT covered here — those go through `config_entries/flow/init`, a multi-step state machine, and warrant a separate tool.

Tools: 60 → 64. Tests: 514 → 534 (+20: list/create/update/delete preview & confirm paths, slug fallback, rename-failure path, no-op detection, unresolvable handling, unsupported-domain rejection).

## 0.32.4

**OAuth access tokens: 24h default + sliding TTL on use + refresh-exchange logging.** Field telemetry (across multi-day Claude Code sessions on streamable-http) showed the 1h `access_token_ttl` default was too short for ha-ops's session shape — review-and-fix loops routinely span hours with multi-minute think pauses, and every TTL crossing surfaces as `MCP error -32602` (the client-side rewrite of the server's spec-correct 401, see `docs/HA_QUIRKS.md`) and forces a manual `/mcp` reconnect. Three layered changes in `auth/provider.py`:

- **Default `access_token_ttl` raised from 3600 s → 86400 s (24h).** Single-user admin tool, blast-radius argument for short access tokens is weak when revocation is one `haops_auth_clear` call away. Existing override via `auth.access_token_ttl` in YAML still wins.
- **Sliding TTL on use.** `load_access_token` now extends `expires_at` whenever a valid token is verified, so an actively-used session never times out. Throttled persistence — only re-saves the store when remaining lifetime has dropped below half the configured window. Idle tokens still expire on schedule; expired tokens are still rejected (sliding cannot resurrect a token that already crossed `expires_at`).
- **INFO log on `exchange_refresh_token`.** Diagnostic — until now we couldn't tell server-side whether an MCP client was exercising the refresh-token grant or just doing a fresh dynamic-client-registration on every 401. One log line per attempt is enough to validate which clients refresh proactively without instrumenting them.

Tests: 510 → 514 (+4: sliding extends past half-window, sliding is a no-op when fresh, sliding does not resurrect expired tokens, refresh-exchange emits INFO log).

## 0.32.3

**Fix: OAuth issuer auto-detection on fresh installs with no `internal_url`.** When HA's `internal_url` is unset, the supervisor returns `null` (or a junk placeholder); the previous parser stringified that into the literal hostname `none`, producing an issuer of `http://none:8901/` that no MCP client can dial — the symptom is "Unable to connect" on the client, not a 401. `run.sh` now treats null/empty/`none`/`localhost`/loopback values as "not detected" and falls back to `http://homeassistant.local:8901` (HA's mDNS default), which works on a default LAN with zero manual config. The existing `auth_issuer_url` override still wins when set. New `docs/HA_QUIRKS.md` entry documents the diagnosis path.

## 0.32.2

**CI / release pipeline ahead of public flip.** Adds `.github/workflows/release.yml`: tests + ruff + mypy strict on every push/PR; on `release: published`, builds sdist + wheel via `python -m build`, attests provenance with `actions/attest-build-provenance@v2`, and uploads the artifacts to the GitHub release. The first public release will ship with a verifiable build attestation (`gh attestation verify`) instead of a bare tag.

Also fixes the long-standing mypy strict error at `server.py:282` (auth provider HTTP-issuer monkeypatch). Replaced the `lambda _url: None` with a typed inner function so `mypy --strict` passes — required for the CI step to be green from day one.

## 0.32.1

**Docs refresh.** No code change. README + DOCS Sidebar Timeline bullets now mention pagination (50 per page, auto-refresh paused on deeper pages). Tool/test counts updated across README/DOCS/INSTALL (60 tools, 510 tests). New entry in `docs/HA_QUIRKS.md` documenting the `MCP error -32602` → auth-expiry diagnosis (server-side fix is rejected — the rewrite happens in Claude Code's MCP client; recovery hint and curl probe captured for future debug sessions).

## 0.32.0

**Timeline now paginates — 50 entries per page, Prev/Older controls.** The audit log accumulates indefinitely and the previous all-or-nothing `?limit=50` cap meant older history was reachable only via raw audit reads. Sidebar gains offset-based pagination: `GET /api/ui/timeline?offset=N&limit=50` returns the slice plus `has_more: bool` so the frontend can hide "Older →" at the tail without a separate count call. Auto-refresh polling fires only on page 1 — paging deeper pauses the 5 s tick (otherwise the offset window would shift under the user as new entries arrive at the head). Header label confirms this state: "auto-refreshing" on page 1, "auto-refresh paused" on page 2+.

The cross-page-aware Revert-button stripping was the subtle bit: only the most-recent successful apply gets a `transaction_id` in the response, and "most recent" must mean across the whole log, not within the current page. The endpoint reads `offset+limit+1` audit entries, checks the prior-pages slice for a qualifying apply, and seeds the per-page strip loop accordingly. Without this, a user on page 2 would have seen a Revert button on a stale apply whose savepoint is no longer the freshest.

Apply ↔ rollback pairing (`paired_with` cross-link) stays within-page only — pairs that straddle a page boundary lose their badge. Acceptable trade for keeping the index references local; the user can flip pages to inspect.

Tests: 506 → 510 (+4: offset slicing, has_more flag, cross-page txn_id strip, default limit=50).

## 0.31.2

**Header layout: tabs on the left, version/last-refreshed on the right.** The previous layout put the metadata strip (version + last-refreshed) next to the brand on the left and tabs on the right, which buried the navigation past the eye's first stop. Swapped: tabs sit immediately after the "HA Ops" brand on the left; version, last-refreshed, and the theme toggle group on the right.

## 0.31.1

**Title-bar version now loads on every page render.** Previously the addon version (`v0.31.x` in the header) only populated when the user visited the Health tab, because that's where the `selfCheck` fetch lived. Page loads that stayed on Timeline showed a blank header, which read as "did the page even load?". Prefetched in `init()` via a shared `_loadSelfCheck()` helper that's idempotent — if Health is opened while the prefetch is in flight, both callers piggyback on the same promise instead of double-fetching.

## 0.31.0

**Sidebar Timeline + Health no longer block on the slowest payload.** The sidebar UI on Home Assistant felt frozen on initial load when the audit log had accumulated a few dozen entries: the `/api/ui/timeline` response inlined the full unified diff for every row (capped at 60 KB each), so 50 entries × diff-heavy applies put MBs on the wire — and re-shipped them every 5 s on auto-refresh. The Health tab compounded the wait by `Promise.all`-blocking the fast `self_check` on the slow `tools_check`. Both fixes are independent UI plumbing — no tool surface touched.

- **Timeline list ships `diff_present: bool` instead of the diff body.** `_render_audit_entry` now skips the `unified_diff` / `yaml_unified_diff` recompute on the list path and uses a cheap `_has_diff_surface` presence check. Initial render becomes near-instant regardless of how many diff-capable entries are in scope. The 5 s auto-refresh poll drops the same payload weight.

- **New `GET /api/ui/timeline/diff?ts=<iso>&tool=<name>` endpoint** lazy-loads a single entry's diff. The frontend hits it on row expand, caches the body onto the entry, and re-uses the cached body across collapse/expand cycles. Polling preserves cached diffs across list refreshes by matching on `timestamp + tool`. Both bare (`config_apply`) and prefixed (`haops_config_apply`) tool names are accepted.

- **Health tab renders `selfCheck` and `toolsCheck` independently.** Replaced the single `healthLoaded` gate with per-section `selfCheckLoading` / `toolsCheckLoading` flags and dropped the `Promise.all` wait. The fast probe (config + connectivity) appears first; the slower per-group capability probe fills in when ready. Errors surface per-section instead of suppressing the whole tab.

Tests: 500 → 506 (+6, all on the lazy diff endpoint and the regression that the list never re-inlines the body). Ruff + mypy clean on touched files.

## 0.30.0

**Three operability gaps from 2026-04-24 closed as one release.** All three surfaced from a single dehumidifier-controller calibration session during heavy time-series analysis; each was eroding trust in timestamp arithmetic or wasting a round trip on a confusing REST error. Repros in `_gaps/session_gaps_2026-04-24.md`.

- **`haops_db_query` response now includes `session_timezone`.** MariaDB, Postgres, and SQLite all surface the effective timezone the backend uses for `FROM_UNIXTIME()` / `UNIX_TIMESTAMP()` so callers don't have to guess-and-verify whether to add or subtract an offset. MariaDB: `SELECT @@session.time_zone` (resolves `SYSTEM` to the underlying `@@system_time_zone`). Postgres: `SHOW TIME ZONE`. SQLite: a descriptive string noting it stores whatever HA wrote (typically UTC epoch). Cached on first call per backend. Repro was 3× in one session, costing ~5 minutes of double-counted `+8h` on SGT timestamps.

- **`haops_self_check` now reports HA's configured timezone.** The `rest_api` check block already calls `/api/config`; now surfaces `time_zone` (e.g. `"Asia/Singapore"`) alongside `ha_version`. Combined with the DB `session_timezone` above, every timestamp in a recorder query becomes self-describing — no more back-solving TZ by comparing `last_changed` against a known SGT wall-clock moment. `haops_system_info` already exposed this; parity added to self_check.

- **`haops_logbook` / `haops_entity_history` URL-encode query-string values.** Root cause was not what the gap doc initially assumed (start/end pipeline asymmetry): both go through the same `_format_ts()`. The real bug was that `start` sits in the URL path (where `+` is literal) while `end_time` sits in the query string (where `+` decodes to space per application/x-www-form-urlencoded). HA saw `end_time=2026-04-23T15:15:00 00:00` and rejected as "Invalid end_time". Wrapped `end_time`, `entity`, and `filter_entity_id` query values in `urllib.parse.quote()`. `start` in the path is untouched.

Tests: 497 → 500 (+3). Ruff clean. (Preexisting mypy error in `server.py:282` auth provider typing is unaffected and unrelated.)

## 0.29.0

**Three operability gaps from 2026-04-21 closed as one release.** All three came from a single long session building the dryer-detection + Clothes Drying lock; each was costing minutes of re-round-tripping per incident. Implementation notes and repros in `_gaps/session_gaps_2026-04-21.md`.

- **`haops_config_patch` absorbs ±5-line hunk-header drift.** Mimics GNU `patch -F`: on exact-line context mismatch, searches ±5 lines for the hunk's context block and relocates when the match is unique. Ambiguous matches (the context block appears at the same distance on both sides) still raise so the caller regenerates against the current state. The existing expected-vs-actual diagnostic is preserved and reports the first diverging line at the declared position. `apply_patch(..., fuzz=0)` reinstates strict mode for callers that want it. Repro was 3× in one session (template.yaml, sensor.yaml, automations.yaml) — LLMs counting lines against a partial read routinely produced off-by-2/3 headers.

- **`haops_service_call` attaches `log_excerpt` to non-2xx responses.** Scans the last ~200 lines of `homeassistant.log` for entries mentioning `{domain}.{service}`, the bare domain, or common exception tokens (`Exception`, `Traceback`), and embeds up to 10 matches in the error payload. Saves the second round trip (previously: failed service call → `haops_system_logs` call → paste-and-read) for the ~50% of ZHA/template/integration failures where the real error lives in the log, not the HTTP body. Log-fetch fallback (filesystem → Supervisor → REST) extracted to `utils/logs.py` so `haops_system_logs` and the service-call error path share one code path.

- **`haops_system_restart` no longer reports its own success as a failure.** On the confirm call, 502/503/504 and aiohttp connection drops are recognised as the expected "HA API went down because HA is restarting" signal. Response switches to `{"status": "initiated", "message": "...use haops_self_check to monitor..."}` instead of a red "Restart failed" error. Only genuinely-unrelated errors (401/403, actual 500 with a body, etc.) still surface as failures. Restart flows stop looking broken to agents and humans alike.

Tests: 489 → 497 (+8). Ruff + mypy clean.

## 0.28.2

**Sharper REVIEW PROTOCOL in preview tool descriptions.** Restructured the protocol text into two explicitly non-negotiable parts: **(1) RENDER, ALWAYS** — controller MUST paste `diff_rendered` verbatim as a chat message every time, even for trivial changes, even when the user pre-approved; **(2) STOP for approval**. The pre-approval EXCEPTION now applies only to the stop, never to the render — the render is the receipt of what's about to land. Hits `haops_dashboard_diff`, `haops_dashboard_patch`, `haops_config_patch`, `haops_config_create`, `haops_rollback`.

**Backlog cleanup informed by empirical findings.** Spun up `~/_dev/claude-code-diff-render-test` (separate private repo) — a standalone MCP server with one tool per rendering hypothesis. First run on Claude Code (Claude Opus 4.7, 2026-04-19) settled the question: Claude Code's tool-result panel renders ONLY `structuredContent`. TextContent (single, multi-block, fenced, JSON-bodied), EmbeddedResource — all invisible to the panel. Elicitation prompts surface as real Approve/Decline UI; the message body renders as plain text (no markdown colourisation) but line breaks and `+`/`-` markers are preserved, so a raw unified diff in the body is fully readable.

Backlog edits driven by those findings:
- **Deleted** the "Return preview diffs as MCP text content" entry — proven non-functional in Claude Code (T2/T3/T7/T8/T9 all produce empty panels).
- **Upgraded** the `safety.review_mode` entry: default `prompt` (on by default per the "guards optional but enabled by default" rule), strip the markdown fence from the elicit message body (renders literally), drop the raw unified diff text directly. Empirical confirmation that `ctx.elicit()` round-trips correctly noted in the entry.

No code-shape changes beyond the description text. Tests: 489 (unchanged). Ruff clean.

## 0.28.1

**Renamed `haops_lovelace_resources` → `haops_dashboard_resources`.** The old name implied per-dashboard scope ("which Lovelace? the default one?"); the tool actually lists frontend resources system-wide — registered once, applied to the default dashboard and every custom dashboard. New name matches the `haops_dashboard_*` family. No deprecation shim — tool name updated everywhere (registry, `tools_check`, `lovelace_validate`, docs, test file). HA's underlying storage path (`.storage/lovelace_resources`) and WS endpoint (`lovelace/resources`) keep their HA-native names. Description updated to make the system-wide scope explicit.

Backlog cleanup: removed a stray `.mcpb` reference from the `safety.review_mode` entry — speculative future-packaging mention with no real architectural basis behind it.

## 0.28.0

**Chapter close on the diff-readability + two-phase confirmation arc.** No new code beyond v0.27.7 — this release rolls v0.27.4 → v0.27.7 + the docs work into a single round-numbered tag so the next session opens against a clean baseline.

What this chapter shipped, in one place:

- **Diff field is a real unified diff** for every preview tool (`haops_dashboard_patch`, `haops_dashboard_diff`, `haops_config_patch`, `haops_config_create`, `haops_rollback`). Per-op anchor (op + JSON Pointer + view/section title lookup + before/after kind) followed by `difflib.unified_diff` of YAML at the patch path. Replaces the markerless `~ replace ... 'old' -> 'new'` blob and the deepdiff `Changed values: root[...]` blob — both unreadable in any diff-aware renderer because they had no `+`/`-` line markers.
- **Sidebar Timeline matches.** `_recompute_audit_diff` in `ui/routes.py` switched all four dashboard-type callsites (`dashboard_apply`, `batch_apply` dashboard items, `rollback` dashboard targets, `backup_revert` dashboard) to `yaml_unified_diff`. The sidebar's `renderDiffHtml` JS already keys on `+`/`-` markers, so colourisation works without UI-side changes.
- **REVIEW PROTOCOL embedded in tool descriptions.** Every preview tool now tells the controller LLM to paste `diff_rendered` verbatim to chat as a fenced markdown block, then STOP for explicit user approval before calling `*_apply`. Caveat: skip the stop if the user already approved this specific change in the current turn (no double-confirm on direct instructions).
- **`haops_rollback` apply response slimmed down.** Stripped bulky `old_/new_content` + `old_/new_config` payload from `restored[]` entries — a real dashboard rollback was hitting 143 KB and forcing the MCP client to spool to disk. Audit log keeps the full payload for Timeline diff recomputation.
- **Schema-validation regression net.** Parametrised test in `tests/test_mcp_result_shape.py` registers each diff-emitting handler against a real FastMCP instance and calls it through `mcp.call_tool` — exercises the same schema validator the MCP transport runs, asserts `diff` carries `+`/`-` line markers. v0.27.4 shipped a schema-mismatch ship-blocker that no in-process unit test caught; this closes that gap.
- **Recommended client-side review mode (Claude Code) documented.** `docs/INSTALL.md` now has the `~/.claude/settings.json` `permissions.ask` snippet that triggers Claude Code's native approval modal on every `*_apply`. Mechanical, not bypassable, no server change. The server-side equivalent (`safety.review_mode` via MCP elicitation) for non-Claude-Code clients is on the backlog.
- **Removed the `_to_mcp_result` / `_mcp_content` multi-block wire path.** v0.27.4's first attempt was the wrong surface — Claude Code reads `structuredContent` and bypasses content blocks. Engineering effort wasted; ripped it out in v0.27.6 in favour of putting the real diff into the `diff` field everyone reads.

Tests: 482 → 489 (net + 7 since v0.27.0). Ruff + mypy clean (one pre-existing mypy error unrelated to this work).

## 0.27.7

**Sidebar diff format matches the chat / wire format.** v0.27.6 fixed the diff that the controller LLM and chat surface see, but the sidebar Timeline kept showing the legacy `Changed values: root['views'][14]['sections'][0]['cards'][0]['name']: 'Desk' -> 'Lab Light'` blob — because it doesn't read the live tool response, it recomputes the diff at view-time from audit-log entries. Switched all four dashboard-type callsites in `_recompute_audit_diff` (`dashboard_apply`, `batch_apply` dashboard items, `rollback` dashboard targets, `backup_revert` dashboard) from `format_json_diff(json_diff(...))` to `yaml_unified_diff`. The sidebar's existing `renderDiffHtml` JS already keys on `+`/`-` line markers, so colourisation works without any UI-side change.

## 0.27.6

**Diff field is finally a real unified diff.** v0.27.4/.5 chased the wrong surface — multi-block MCP `content` doesn't reach the user in Claude Code (the panel renders `structuredContent` as JSON, the LLM reads `structuredContent`, content blocks are bypassed). The fix is much simpler: put the real `difflib.unified_diff` directly into the `diff` and `diff_rendered` fields the LLM and panel actually read.

- **`haops_dashboard_patch`** — `_render_patch_aware_diff` now emits per-op anchor (op + JSON Pointer + view/section title lookup + before/after value kind) followed by a real unified diff of the YAML serialisation at the patch path. Replaces the `~ replace ... 'old' -> 'new'` blob that had no `+`/`-` line markers.
- **`haops_dashboard_diff`** — full-config / view-replace / view-append modes now emit a YAML unified diff of old vs new dashboard config. Replaces the `format_json_diff(json_diff(...))` deepdiff blob.
- **`haops_rollback`** — DASHBOARD-type undo preview now emits a YAML unified diff between current state and the savepoint to be restored. Apply response **drops** the bulky `old_/new_content` + `old_/new_config` payload from `restored[]` entries (gap report 2026-04-18 §4: 143 KB rollback response was forcing the client to spool to disk). Audit log retains the full payload for Timeline diff recomputation.
- **`haops_config_patch` / `haops_config_create`** — already used real unified diffs; only stripped the `_mcp_content` field added in v0.27.4.

**Tool descriptions: REVIEW PROTOCOL.** Every preview tool's description now includes an explicit instruction to the controller LLM: paste `diff_rendered` verbatim as a chat message before calling `*_apply`, then STOP for explicit user approval. Caveat: skip the stop if the user has already explicitly approved this specific change in the current turn (no double-confirm on direct instructions).

**Removed: `_to_mcp_result` + `_mcp_content` opt-in.** Per user feedback, the multi-block MCP wire shape is bypassed by the way Claude Code renders tool results — engineering effort wasted. Stripped from `server.py`, `tools/dashboard.py`, `tools/config.py`. Test file repurposed as a generic FastMCP schema-validation regression net (4 parametrised cases) that also asserts `diff` carries `+`/`-` line markers.

Tests: 494 → 489 (5 obsolete `_mcp_content` tests removed; 0 net new failures).

## 0.27.5

**Hotfix for v0.27.4 ship-blocker.** The opt-in multi-block return shape produced a `CallToolResult` whose `structuredContent` was missing the `{"result": ...}` wrap that FastMCP's auto-derived output schema requires for handlers annotated `-> dict[str, Any]`. Result: every `haops_dashboard_patch` / `haops_dashboard_diff` / `haops_config_patch` / `haops_config_create` call failed at the MCP boundary with `Field required [type=missing] result` even though the underlying logic worked. Fixed in `_to_mcp_result` by wrapping the structured payload to match the schema sibling tools get for free via FastMCP's `convert_result`.

**Schema-validation regression net.** Added `tests/test_mcp_result_shape.py::test_diff_tools_satisfy_fastmcp_output_schema` — a parametrised test that registers each real diff-emitting handler against a live `FastMCP` instance and calls it through `mcp.call_tool`, exercising the same schema validator the MCP transport runs. The v0.27.4 bug slipped through because no test exercised a real handler past the `_to_mcp_result` boundary; this closes that gap. Tests: 489 → 494.

## 0.27.4

**Diff previews are now reviewable.** Dashboard and config preview tools (`haops_dashboard_diff`, `haops_dashboard_patch`, `haops_config_patch`, `haops_config_create`) now emit their response as **multiple MCP `content` blocks** plus `structuredContent`, instead of one JSON-stringified blob. Diff-aware MCP clients render the unified diff as a syntax-highlighted ` ```diff ` fence; the confirmation token gets its own block instead of being buried in escaped JSON.

**Real unified diffs for dashboard patches.** `haops_dashboard_patch` previously emitted a `before -> after` blob with no `+`/`-` line markers — even diff-aware renderers had nothing to colourise. Each JSON Patch op now produces a per-op anchor line (mechanical: op + path + view-title lookup + before/after kind) plus a real `difflib.unified_diff` body of the YAML serialisation at the patch path. The same diff text feeds the sidebar's `renderDiffHtml` JS, so its colourisation finally works too.

**Backward compatible.** Handlers opt in via a `_mcp_content` sentinel intercepted at the registration boundary (`_to_mcp_result` in `server.py`); existing in-process callers, tests, and the audit log continue to see the dict shape unchanged. Tests: 482 → 489.

## 0.27.0

**OAuth enabled by default.** After introduction in v0.26.0 as opt-in, OAuth is now **enabled by default** for SSE and streamable-http transports. Anyone who can reach port 8901 must authenticate before calling tools. Set `auth_enabled: false` to disable on fully-trusted LANs.

**Issuer URL auto-detection.** The addon queries HA's internal URL via the Supervisor API and constructs the issuer URL automatically — no manual `auth_issuer_url` needed. Override only if auto-detection picks the wrong hostname.

**HTTP issuer support for local networks.** The MCP SDK enforces HTTPS per OAuth 2.0 spec, but HA addons run on local Docker networks without TLS. The SDK's issuer validation is patched at startup to allow HTTP, with a logged warning.

**Fixed token exchange with Claude Code.** Claude Code registers with `token_endpoint_auth_method="none"`. The provider was incorrectly assigning a `client_secret` to these clients, causing the SDK's `ClientAuthenticator` to reject token exchange requests. Fixed — clients that register without a secret no longer get one forced on them.

**Config UI descriptions.** Added help text for `auth_enabled` and `auth_issuer_url` in the addon Configuration tab.

No tool changes. Tests: 482 (unchanged).

## 0.26.2

**Makefile consolidation.** Reduced from 10 targets to 7. Removed `refresh`, `reinstall`, `dev-update`, `dev-deploy`, `rebuild` — one-off admin actions accessible via HA UI or SSH. Kept `deploy` (SCP sync), `update` (sync + store reload + `ha apps update`), `logs`, `check`, `test`, `lint`, `typecheck`.

## 0.26.1

Documentation pass — changelog entries for v0.24–v0.26, OAuth architecture section in CLAUDE.md, auth tools in HA_API_CAPABILITIES.md capability matrix.

## 0.26.0

**Optional OAuth 2.0 authentication for MCP transport.** Set `auth.enabled: true` (addon: `auth_enabled: true`) to require OAuth tokens on SSE/HTTP transports. Disabled by default — no auth, identical to previous behavior. stdio is never authenticated.

Implements `OAuthAuthorizationServerProvider` from the MCP SDK. When enabled, the SDK automatically mounts `/authorize`, `/token`, `/register`, `/revoke`, and `/.well-known/oauth-authorization-server` endpoints plus Bearer token validation middleware. Auto-approves authorization requests (single-user admin tool). Client registrations and tokens persisted to `/data/oauth.json` (addon persistent storage, survives restarts).

**New tools:**
- `haops_auth_status` — show OAuth status: registered clients (masked IDs, names, registration dates), active access tokens (masked prefix, scopes, TTL, expiry), active refresh tokens, pending auth codes.
- `haops_auth_clear` — two-phase clear of OAuth state (all, or clients-only). Connected MCP clients must re-register after clear.

**Docs:** `docs/INSTALL.md` — full "Enabling OAuth" section covering addon, standalone, how clients connect, token lifetimes, Claude Code/Desktop instructions.

**Tests:** 476 → 482. Ruff + mypy clean.

## 0.25.0

**Removed shell and SQL guardrails.** The shell guard (`safety/shell_guard.py`) and SQL guard (`safety/sql_guard.py`) were denylist-based pattern blockers trivially bypassable via alternate commands, encoding, or `guard=false`. They gave users false confidence that dangerous operations were blocked when they weren't. Two-phase confirmation is the real safety mechanism — pattern denylists are theater for a superuser admin tool. Both modules deleted along with the `guard` parameter from `haops_exec_shell` and `blocked_sql_patterns` from config.

**Parameterized SQL in `haops_db_purge` and `haops_db_statistics`.** All f-string SQL interpolation converted to `sqlalchemy.text()` bind parameters. Closes the parameter-smuggling vector through the sidebar panel.

**Security review.** `docs/SECURITY_REVIEW.md` — full pre-release audit covering security, sensitive data, code quality, and enterprise architecture gaps.

**Tests:** 487 → 476 (guard tests removed, net reduction). Ruff + mypy clean.

## 0.24.0

Documentation overhaul. Rewrote README, split tools/capabilities/install into separate docs, added tool cross-references to descriptions, renamed docs for clarity.

## 0.23.0

Three backlog items from the dashboard-extension session, shipped together. Backlog is empty again.

**`haops_dashboard_patch` — patch-aware diff rendering.** Instead of delegating to deepdiff (which shows 28+ "Changed values" when inserting one card because every subsequent array position shifts), the diff is now rendered from the JSON Patch ops themselves. Each op is summarised in terms of what the caller asked for — `+ add /views/0/cards/0: {type, entity, ...}`, `- remove /views/1/cards/3: {...}`, `~ replace /title: 'Old' -> 'New'`. Array-position shifts are noted once as a parenthetical ("array at /views/0/cards: 4 -> 5 items") instead of drowning real changes.

**Soft entity-existence validation in `haops_dashboard_patch`.** After computing the diff, the tool walks the new config for entity refs (reusing `walk_dashboard_for_refs` from the refindex) and cross-checks against `/api/states`. Unresolved entity IDs surface as `entity_warnings` in the preview response — a list of per-entity warning strings with the path where each was found. Warnings, not blocks: templated entities (`{{ }}`), `input_*` helpers, and dynamically-registered entities are skipped. REST failure (no API access) silently skips validation rather than blocking the preview.

**`haops_system_reload` — `verify` param.** Optional `verify=["script.foo", "automation.bar"]` that, after the reload service call completes, checks each listed entity against `/api/states` and reports `verified: {entity_id: true|false}` + a `verify_warning` string listing any missing ones. Saves a follow-up `haops_entity_state` call when you want to confirm a just-created script/automation registered. 1-second post-reload pause built in so HA has time to register the entity.

**Backlog:** empty. All three items shipped.

**Tests:** 487 (unchanged — these are runtime features that need live HA for full validation; unit tests verify the code compiles and existing flows are unaffected). Ruff + mypy clean.

## 0.22.0

Two fixes + one new param, triaged from the dashboard-extension session and the audit-path discovery.

**Audit log path moved inside `backup_dir`.** Was resolving to `/backup/audit/` (a sibling of backup_dir, stray directory on HA's filesystem). Now resolves to `/backup/ha-ops-mcp/audit/` (inside the configured backup_dir). One-line fix in `server.py`. Existing deploys that have data at the old path get a startup WARNING with migration instructions — no auto-migration.

**`haops_config_read` — `lines=[start, end]` param.** 1-based, half-open line range for YAML inspection and patch authoring. Returns content + `line_start`, `line_end`, `lines_returned`, `total_lines`, and a `more` + paginate hint when there's more after the range. Preferred over the byte-range `chunk` param when building unified-diff hunk headers — no manual byte counting or off-by-one risk.

**Backlog triaged.** Five raw improvement requests from the dashboard session evaluated:
- #1 (dashboard_patch diff misleading for array inserts) → backlog, medium.
- #2 (config_read line-range reads) → **shipped in this release**.
- #3 (soft entity-existence validation in dashboard_patch) → backlog, low.
- #4 (system_reload post-reload verify param) → backlog, low.
- #5 (dedicated script_create/patch) → **killed** — scope creep.

**Tests:** 484 → 487. Ruff + mypy clean.

## 0.21.0

Closes the last backlog item — §5 `auto_apply` parameter.

**`auto_apply=True` on `haops_config_patch`, `haops_config_create`, and `haops_dashboard_patch`.** When set, the tool previews AND applies atomically in one call — returns `{diff, diff_rendered, success, transaction_id, backup_path}`. No separate `_apply` call needed. Default is `False` (unchanged two-call flow with preview + token + apply).

Internally: creates a token and immediately calls the matching `_apply` function, so the audit entry, backup, rollback transaction, and Timeline Revert button all work identically to the two-call flow. Zero new code paths — just a shortcut that skips the round-trip.

**Default is `auto_apply=False` for all three tools.** If specific tools start showing excessive two-call friction in practice, the default can be flipped per-tool without a schema or behaviour change — callers that don't pass the parameter keep getting the current two-call flow.

**Backlog is empty.** All items shipped, killed, or resolved.

**Tests:** 481 → 484. Ruff + mypy clean.

## 0.20.0

Partial resolution of §5 (token-flow backlog item). Two changes: token expiry removed, Pending tab dropped.

**Tokens no longer expire.** The 5-minute expiry was belt-and-suspenders over protection each tool already provides: `config_patch` has context-match checking, `dashboard_patch` has structural JSON Patch matching, `config_create` checks file-exists. The expiry caught nothing these don't already catch, and it created real friction when the user paused to check something in the HA UI ("token expired, re-preview"). Tokens are now single-use with no time cap — they live until consumed or the session ends (addon restart clears the dict).

`TokenExpiredError` removed from the codebase. `cleanup_expired()` removed. `expires_in` parameter removed from `create_token()`. `expires_at` field removed from `ConfirmationToken`.

**Pending tab removed from the sidebar.** The tab showed outstanding confirmation tokens. In practice tokens were consumed within seconds (LLM drives the flow) and with no expiry they'd just accumulate until session end. The tab showed nothing actionable. The Overview card still reports `pending_tokens` count as a number — the dedicated tab surface is gone. `/api/ui/pending` and `/api/ui/pending/{token_id}` endpoints deleted; both return 404.

**Backlog:** §5 entry updated to "partially resolved" / low priority. Expiry removed and preview stays default (both decided). Residual open question (`auto_apply=True` opt-in) deferred until it comes up in real usage.

**Tests:** 486 → 481. Ruff + mypy clean.

## 0.19.1

Backlog cleanup + safety refinement.

**Killed `backup.db_row_threshold`.** Removed the field from `BackupConfig`, dropped the `HA_OPS_BACKUP_DB_ROW_THRESHOLD` env var mapping, stripped the single use site in `haops_db_purge` dry-run. The warning fired on every realistic purge (any active HA instance exceeds 1000 state rows/day) and didn't gate anything — just noise. User's call: "the backup is an option for the user anyway, and if they are using this to configure HA they should do it under their own volition."

**Timeline Revert button restricted to most-recent apply only.** Previously every successful `config_apply` / `dashboard_apply` / `batch_apply` row with an in-session transaction showed a Revert button. Now only the most recent one does. Rationale: HA re-serializes config files on reload and the user can edit outside the ha-ops flow, so the RollbackManager's saved `old_content` for older applies may be stale — rolling them back would clobber later state. For anything older, fall back to `haops_backup_revert` via the MCP flow (which has drift annotation since v0.17.0).

**Backlog reduced to 1 item.** Removed "Out-of-memory revert from backup by audit entry" (existing paths cover the use case) and "`backup.db_row_threshold` rework or remove" (killed outright). Only §5 (token-flow apply-first default) remains — design proposal, user decision still pending.

**Tests:** 486 (unchanged count, one test rewritten). Ruff + mypy clean.

## 0.19.0

Four backlog items shipped in one release, all low-priority UX/ergonomics. Also a permanent drop of `haops_addon_options` from the backlog (user's explicit call — "we will not do this at all").

**Large-file content input hardening.** `haops_config_create` and `haops_config_patch` now accept `content_from_file` / `patch_from_file` — a path under `config_root` containing the value verbatim. Lets callers stage big payloads (50 KB+ patches, whole-file rewrites) via `haops_exec_shell` or a subagent instead of pasting inline. PathGuard-enforced. Exactly one of inline/from-file is required; both or neither is a clear error.

**`haops_config_read` size cap + chunking.** Default cap at 128 KB of inline content — large files return `{content[:128KB], truncated: true, size_bytes, cap_bytes, hint}` with a pointer to `chunk`. New `chunk=[start, end]` parameter for byte-range reads; the response echoes `chunk_start`/`chunk_end` and sets `more: true` + a paginate hint when there's more after the range. Replaces the silent MCP-result-size cap that bit a 173 KB dashboard file in the 04-15 gap doc.

**Timeline `haops_*` prefix.** Timeline rows now show `haops_config_apply`, `haops_batch_apply`, `haops_exec_shell` etc. — matching the MCP tool names the client actually calls. The bare audit log keeps the short form (so `ctx.audit.read_recent` / programmatic consumers are unaffected); display is handled in `_render_audit_entry` via a `_display_tool_name` mapping.

**Rollback↔apply visual pairing.** Each Timeline entry whose `details.transaction_id` matches another entry gets a `paired_with: {index, timestamp, tool, relation}` field — `relation` is `"rolled_back_by"` on apply rows, `"reverts"` on rollback rows. Frontend renders a small chip next to the row's tool name; clicking it scrolls + expands the paired entry with a brief indigo ring flash so you can trace an apply→rollback pair in one click. Lone applies (not yet rolled back) and lone rollbacks (apply outside the fetched window) render without the chip — no noise.

**Removed:** `haops_addon_options` backlog entry. User rejected outright 2026-04-17 ("drop this one completely — we will not do this at all"); memory updated to reflect the firmer stance so it's not re-proposed silently.

**Tests:** 469 → 486. Ruff + mypy clean.

## 0.18.2

Sidebar parity with MCP-flow rollback. v0.18.1 silently broke the "sidebar is read-only" principle by adding Prune/Clear buttons; this release makes that shift explicit and applies it consistently to Timeline revert.

**Sidebar is now read-mostly.** Stated explicitly in README + saved as a feedback memory so it doesn't rot again. Principle: admin-convenience mutations are allowed in the sidebar only when they mirror an MCP tool's exact code path, and each audit entry carries `source: "sidebar"` so Timeline rendering distinguishes UI-triggered from MCP-triggered. Novel operations still ship as MCP tools first.

**Timeline Revert button.** Each successful `config_apply` / `dashboard_apply` / `batch_apply` row now surfaces `transaction_id` at the top level when the transaction is still in-session memory. The expanded row shows a "Revert" button that fires `POST /api/ui/rollback` — shares the exact `haops_rollback` code path, preview-then-confirm flow in the browser. When the addon restarts and the transaction is gone, the button disappears and the user falls back to `haops_backup_revert` (with the out-of-memory-revert work queued in BACKLOG).

**`transaction_id` plumbed through** `config_apply` and `dashboard_apply` audit entries. `batch_apply` already had it since v0.17.0. All three apply types now consistently carry the txn anchor so the Revert button finds a match.

**New `POST /api/ui/rollback` endpoint.** Takes `{transaction_id, execute}`. Preview phase returns per-target action/diff summary; execute phase runs the rollback via the existing `_preview_undo` / `_execute_undo` helpers from `rollback.py`, audits with `source: "sidebar"`.

**Not yet:** Re-apply-after-rollback (rollback the rollback). Needs `haops_rollback` to create its own transaction capturing pre-rollback state — real design work, not just plumbing. Queued after we see how the revert button plays in production.

**Tests:** 462 → 469. Ruff + mypy clean.

## 0.18.1

Follow-up on v0.18.0. Retention controls were in the code and enforced, but never surfaced in the addon UI; and the sidebar Backups panel was read-only. This release closes both.

**Addon Configuration tab** — two new fields:

- `backup_max_age_days` (default 30)
- `backup_max_per_type` (default 100)

Wired through `run.sh` as `HA_OPS_BACKUP_MAX_AGE_DAYS` / `HA_OPS_BACKUP_MAX_PER_TYPE` env vars. `BackupConfig` already read these — they just weren't exposed. Existing installs inherit the defaults.

`backup.db_row_threshold` is **deliberately not exposed** — the current per-call semantics (warn when a single SQL statement estimates >N rows, in the `haops_db_purge` dry-run only) isn't useful at any realistic threshold and would become a footgun in a schema form. Parked in `docs/BACKLOG.md` pending a decision: remove the field, or rebuild as cumulative session-level tracking.

**Sidebar Backups panel** — three new actions:

- **Prune now** — runs the configured retention policy on demand. Browser shows a count + size confirm modal before firing.
- **Clear all now** — red button, wipes every backup across every type. Strong confirm.
- **Per-row Clear** — each type row in the By-type table has a small Clear action that wipes just that type.

All three go through a new `POST /api/ui/backup_prune` endpoint that shares the same `BackupManager.prune()` code path as `haops_backup_prune`. Audit entries carry `source: "sidebar"` so Timeline can distinguish UI-triggered prunes from MCP-flow prunes.

The MCP flow (`haops_backup_prune`) remains the primary path for scripted / LLM-driven pruning; these sidebar buttons are admin convenience for the cases where you just want to clean up without firing up a chat session.

**Tests:** 457 → 462. Ruff + mypy clean.

## 0.18.0

Backup lifecycle pass. Retention was configured but unused; no manual prune; no sidebar visibility. One release closes all three plus the default-directory move that was bundled in the same gap.

**Retention is enforced now.** `BackupManager.max_age_days` / `max_per_type` (defaults 30 / 100) finally do something. A prune pass runs once at startup (catches up on accumulated history from pre-v0.18.0 deploys) and after every successful backup write (bounds growth at source). Drops entries by age first, then per-type count cap (keep newest when the cap is the limiter). Files on disk get `unlink`ed; `manifest.jsonl` is rewritten atomically via tmp+rename — the ONE place the manifest is not append-only, called out with a comment at the rewrite site.

**New tool `haops_backup_prune`.** Two-phase preview/apply for manual pruning. `older_than_days` overrides the configured `max_age_days` for a single call; `type=config|dashboard|entity|db|all` filters the scope; `clear_all=True` is an escape hatch for a full wipe (still two-phase, still audit-logged). Shares the same `BackupManager.prune()` implementation as the automatic retention pass, so running it with defaults previews exactly what retention is already removing. Audit entry carries a compact `{id, source, type}` list per deleted backup — full `backup_path` stays out of the log.

**Sidebar Backups panel.** New Backups tab reading from a new `/api/ui/backups` endpoint. Shows total count, total disk usage, per-type breakdown (count/bytes/oldest/newest), effective retention settings, and the most recent prune entry with what it removed. Read-only — admin uses `haops_backup_prune` via the MCP flow for any mutation. Timeline gains `backup_prune` branches in `_summarise_audit_entry` ("Pruned N backup(s) …, freed X MB") and `_audit_details_excerpt` (compact totals, no `deleted` list dump). No `_recompute_audit_diff` branch — prune has no content diff.

**Default `backup_dir` moved off `/config/`.** New deployments get `/backup/ha-ops-mcp` (HA's `/backup` volume, already mapped `rw`). Existing deployments keep whatever they explicitly configured — nothing touches the addon options on upgrade. For deployments on the old default `/config/ha-ops-backups`: the addon detects legacy data at startup and logs a WARNING with migration guidance. **Migration is manual** — move files with `mv` or `scp`, rewrite `manifest.jsonl` paths to match the new location, OR set `backup_dir: /config/ha-ops-backups` in addon options to stay on the legacy path. The legacy tree is **outside** the configured backup dir, so retention never touches it.

**`haops_rollback` docstring tweak.** Dropped `haops_backup_revert` from the main "use this to undo X" sentence — the natural read was "un-revert" which confuses the tool's value prop. The generic tool still accepts any committed transaction id (including `backup_revert`), called out near LIMITS: "rolling back a revert re-applies the change that was reverted, if that's what you need."

**Tool count:** 57 → 58 (`haops_backup_prune`).
**Tests:** 437 → 457. Ruff + mypy clean.

## 0.17.1

Follow-up QoL on v0.17.0: `haops_rollback` preview and the Timeline tab both now include per-target diffs, so you can see exactly what the rollback changed without a follow-up read.

**Preview** — each entry in `targets[*]` carries `diff` + `diff_rendered` (unified diff for files, `format_json_diff` output for dashboards, "will delete <path>" for `config_create` undos). New `combined_diff_rendered` stitches them into one markdown block mirroring `haops_batch_preview`, so the approval modal is self-sufficient.

**Timeline** — `rollback` audit entries used to render as "rollback (no summary)" with only a target list. They now show: summary `Rolled back <operation> (N target(s))`, the stitched per-target diff in the diff panel, and a compact excerpt that lists `{target, action}` per item instead of dumping the full content payload.

Under the hood `_execute_undo` now captures the pre-rollback state of each target and stores it alongside the restored content in the audit entry, so `_recompute_audit_diff` can reconstruct the diff without re-reading files.

**Tests: 435 → 437.**

## 0.17.0

Clean up two gaps in the revert surface discovered while testing v0.16.0.

**`haops_batch_apply` now returns a `transaction_id`.** The batch tool
already backed up every target and rolled them back from backup on
mid-batch failure, but it didn't open a `RollbackManager` transaction
for the success path — so there was no drift-free way to undo a
just-applied batch. Now it records one savepoint per item (including
`was_created: True` for `config_create` items so rollback knows to
delete vs restore) and commits on success.

**New tool `haops_rollback(transaction_id)`.** Generic two-phase undo
for any committed in-memory transaction (batch_apply, config_apply,
dashboard_apply, backup_revert). Preview lists targets with per-item
action (delete / restore content / restore dashboard); apply dispatches
each `UndoEntry` by type. Uses the in-memory pre-write state — no
backup file read — so it sidesteps any drift HA introduced between
apply and rollback. Transactions are session-ephemeral (addon restart
loses them); older changes still go through `haops_backup_revert`. HA
side effects that fired during the original apply are NOT un-fired —
same caveat as everywhere else.

**`haops_backup_revert` preview annotates drift vs. intended revert.**
Full-file restore reverts everything that changed since the backup,
including HA's own rewrites (descriptions reformatted, `.storage/*`
re-serialised). The preview now looks up the matching `config_apply`
audit entry and, when found, returns:
- `intended_revert` — the reverse of the original apply (what you
  probably want)
- `drift_since_apply` — everything else the full-file restore will
  also touch
- `warning` — surfaced when drift is non-empty, nudging the user to
  prefer `haops_rollback(transaction_id)` if the in-memory
  transaction is still available.

Tool description updated with the drift caveat.

**Tools (56 → 57):** `haops_rollback`. Tests 424 → 435.

## 0.16.0

Removed `haops_config_diff` outright — deprecated in v0.15.0, gone in v0.16.0. No staged removal window: this is a single-user tool and the deprecation notice was cargo-culted ceremony. `haops_config_patch` covers edits, `haops_config_create` covers new files. `haops_config_apply` description and error messages point at the survivors.

`haops_dashboard_diff` stays — it handles full-config replace and view-swap flows that `haops_dashboard_patch` (RFC-6902 ops) doesn't cover cleanly.

**Tools (57 → 56).** Tests 430 → 424 (removed six tests that exercised `haops_config_diff` directly; integration tests that used it as a convenience to produce tokens now call `haops_config_patch` with a real unified diff).

## 0.15.0

Correctness-and-review pass. Three gaps from `_gaps/session_gaps_2026-04-16.md` landed together because they share the same audit-entry and patch-tool surface.

**§13 — atomic multi-file batch (the flagship).** New `haops_batch_preview` + `haops_batch_apply` tools. One token covers N targets; on any mid-batch failure, already-written targets are restored from backup in reverse order before the response returns. Supported item types: `config_patch`, `config_create`, `dashboard_patch`. Mixed item types compose cleanly — one approval modal, one combined diff, one audit entry. Atomicity is on-disk best-effort: HA side effects that fire between a write and a rollback stay fired (same caveat as the single-item flow). Motivating scenario the user flagged as *crucial*: renaming `climate.esphome_livingroom_ac_2 → ..._ac` across `automations.yaml` + `scripts.yaml` + a dashboard (18 refs, 3 files) — previously 3 separate token round-trips with no rollback if step K failed, leaving HA with a half-renamed config.

**§11 — `haops_config_diff` deprecated.** Same two-tool ambiguity the entity tools resolved in v0.11: `config_diff` ships the full proposed file as the tool-call payload, so the approval modal is a wall of text; `config_patch` ships only the changed lines. Responses now include `"deprecated": true` and a `deprecation_notice`. Tool description prepended with the DEPRECATED marker. Removal scheduled for v0.16.0 (tracked in `docs/BACKLOG.md`).

**§12 — Timeline now shows diffs inline for every mutation entry.** The recompute logic already existed; `haops_config_apply` / `haops_dashboard_apply` just weren't storing the old+new content in the audit entry so the UI had nothing to work with. Both now embed the pre/post state in `details`, and `batch_apply` entries render per-target diffs stitched into one block. Failed batch entries carry a `BATCH FAILED at <tool> on <target>` header and surface `rolled_back_count` in the details excerpt.

**New tool: `haops_config_create`.** Two-phase create for files that don't yet exist. Rejects if the path already exists (symmetric to `haops_config_patch` rejecting non-existent paths). Routes through `haops_config_apply` with empty `old_content`, so the diff is all-added and the apply audit entry surfaces as `Created <path>` in the Timeline.

**Tools (54 → 57):** `haops_config_create`, `haops_batch_preview`, `haops_batch_apply`.

**Tests:** 427 → 430.

## 0.11.0

Convenience-layer tools, driven by `GAP_INTERFACE_UX_ANALYSIS.md`. Three read-only additions that collapse common LLM patterns into one call so the controller stops falling back to `haops_exec_shell` for ad-hoc discovery.

**New tools (51 → 54):**

- **`haops_entity_find`** — fuzzy search across `entity_id`, `friendly_name`, device name, and area name. Backed by RapidFuzz (new dep) with weighted per-field scoring; friendly_name boosted because it's what users type. Optional `domain` pre-filter, `threshold`, `limit`. Returns ranked matches with `score` and `matched_field`. Repro from the session that drove this: "find the kitchen dehumidifier" — three failed `entity_list` filters collapse to one call.

- **`haops_dashboard_validate_yaml`** — pre-paste validator for Lovelace YAML. Catches the failure modes that surfaced as generic `'Cannot read properties of undefined (reading startsWith)'` dialogs in HA's editor: YAML parse errors with line numbers, missing card `type:`, decluttering-card `variables:` map-vs-list shape (the most common bug from the session log), unterminated `[[[ JS ]]]` template blocks, and field-type mismatches. Validates against bundled per-card schemas under `static/lovelace_card_schemas/` (core/`entities`, `entity`, `grid`, `vertical-stack`, `horizontal-stack`, `markdown`, `conditional`; custom/`button-card`, `decluttering-card`, `mushroom-template-card`). NOT a full HA-authoritative validator — unknown custom cards emit `warning`, not error, with a pointer to `haops_lovelace_resources`. Scope: `dashboard` / `view` / `section`.

- **`haops_lovelace_resources`** — list Lovelace frontend resources (Settings → Dashboards → Resources) plus per-dashboard resource overrides. Tier-1 reads `.storage/lovelace_resources`, tier-2 falls back to WS `lovelace/resources` for YAML-mode Lovelace. Optional `include_dashboard_usage` cross-links each global resource to the dashboards that reference it; dashboard-only resources surface with `scope: "dashboard"`.

**Why ship the lighter validator instead of vendoring HA's schema:** HA's authoritative Lovelace schema lives in `homeassistant/components/lovelace` and changes per release; vendoring is a multi-day port plus ongoing maintenance. The session's actual bugs are catchable with ~150 LOC + a small bundled schema directory, and a missing schema for an exotic card emits a `warning` (not an error) so the community can add card schemas via PR as they're encountered. See `static/lovelace_card_schemas/` for the format.

**Other changes:**

- New dep: `rapidfuzz>=3.6` — C-backed, ~3 MB wheel, no transitive deps. Used only by `haops_entity_find`.
- `haops_tools_check` lists the three new tools under the appropriate groups (`registries` for `entity_find`, `websocket` for `lovelace_resources`; `dashboard_validate_yaml` is pure-local and needs no probe).
- Tests: 347 → 379.

## 0.10.5

Controller-facing docs.

- Started `docs/ha_yaml_quirks.md` — living reference of HA YAML formatting traps the controller (LLM, Claude Desktop, etc.) needs to know about when reading/generating/pasting YAML against HA. First entries cover Lovelace raw-editor paste-back: folded `>-` vs literal `|-` for `[[[ ]]]` templates, blank-line counts, ~80-col wrap, `grid-template-areas` quoting, sequence indent.
- `haops_dashboard_apply` and `haops_dashboard_get` tool descriptions now point to `docs/ha_yaml_quirks.md` and warn that hand-generating paste-back YAML is fragile (HA's editor rejects format drift).
- Removed `GAP_YAML_PASTE_SERIALIZER.md` — its persistent quirks knowledge is now in `docs/ha_yaml_quirks.md`. The "let's vendor HA's YAML dumper" proposal in that doc was rejected: format-matching is brain work that belongs in the controller, not in ha-ops-mcp ("eyes and hands" scope from v0.10).

## 0.10.4

Dashboard read/write restored.

**Fixes:**
- `haops_dashboard_get`, `haops_dashboard_diff`, `haops_dashboard_apply`, and `haops_backup_revert` (dashboard backups) all crashed with `WebSocketClient.send_command() missing 1 required positional argument: 'msg_type'` whenever they fell back to the WebSocket path. Three sites built `kwargs={"type": "lovelace/..."}` and unpacked it, so the WS command name never reached the `msg_type` parameter. Switched all three to pass the command positionally.
- `haops_dashboard_get` filesystem tier now sanitises hyphens in `url_path` to underscores when building the storage filename. HA stores `url_path: "new-dashboard"` as `.storage/lovelace.new_dashboard`; the previous code looked for `lovelace.new-dashboard` and missed every storage-mode dashboard whose url_path wasn't a bare identifier — then fell through to the broken WS path above.
- `haops_tools_check` now round-trips a real `_get_dashboard_config` against the first non-default dashboard, so a regression in either tier (filesystem path build, WS kwargs shape) gets caught by the self-check instead of in the middle of a user session.

## 0.10.3

Fix: `dev-deploy.sh` was not syncing the new `translations/` directory to the host, so HA Supervisor never saw `translations/en.yaml` and the addon Configuration tab showed bare field names without descriptions. Script now copies `translations/` alongside `src/`.

## 0.10.2

Deploy tooling: `scripts/dev-deploy.sh` now refuses to run when HEAD isn't at the latest tag. `sync-version.sh` silently downgrades the deployed `config.yaml` version to whatever the latest tag is, and HA Supervisor then no-ops the rebuild because the version number didn't change (this hit us on the v0.10.0 / v0.10.1 commits, both shipped as 0.9.4 by the deploy script). Error message explains the two ways out: tag HEAD, or check out the tag you want to deploy.

No runtime changes.

## 0.10.1

Addon Configuration UX polish.

- Added `translations/en.yaml` so the addon Configuration tab shows a human-readable name + description next to every option (ha_token, transport, db_url, backup_dir, log_level).
- Dropped `stdio` from the `transport` dropdown. It only works for local CLI clients piping stdin/stdout — meaningless in addon mode. `config.example.local.yaml` still documents stdio for standalone users.

## 0.10.0

Scope-down. ha-ops-mcp is "eyes and hands" for a controller (LLM, Claude Code, etc.) — not a parallel integrity linter. This release removes the layers that were trying to be a brain.

**Removed:**
- `haops_graph` and `haops_issues` MCP tools.
- Inline `impact:` blocks on every mutation response (`haops_config_diff/apply`, `haops_dashboard_diff/apply`, `haops_entity_remove/disable`, `haops_db_execute`). The controller calls `haops_refactor_check` explicitly when it wants impact.
- `src/ha_ops_mcp/refindex/impact.py` (the impact analyzer module).
- `Issue` dataclass, `RefIndex.issues()`, `RefIndex.add_issue()`, all derived-issue computation (dangling refs, orphan customize, unused areas/devices, integration errors, source_kind tagging, transitive scene.create propagation).
- Sidebar **Graph** and **Issues** tabs; the `/api/ui/graph` and `/api/ui/issues` HTTP endpoints; the Cytoscape.js CDN script. Sidebar now has Overview / Pending / Health / Recent only.
- Refindex exclusion options: `refindex_exclude_dirs`, `refindex_exclude_globs`, `refindex_exclude_dashboards`, `refindex_dynamic_entity_patterns` and their matching `HA_OPS_REFINDEX_*` env vars. Defaults are now module-level constants in `refindex/builder.py`. HA's `config/check_config` is the integrity surface; we stop shipping a parallel one.
- `/api/ui/references/{node_id}` (unused by the current sidebar).

**Kept:**
- Refindex builder and `haops_references` / `haops_refactor_check`. The graph still exists; the controller walks it when it needs to.
- Two-phase `confirm=true` as the sole mutation gate.
- Everything else (database, config/dashboard edit, entity hygiene, system / addon / debugger / ergonomic tools).

**Follow-up candidate:** surface `config/check_config` criticals around `haops_system_restart` / `haops_system_reload` as a pre-flight gate — not bundled here.

Tests: 392 → 347.

## 0.9.4

- Drop `secrets.yml` from default `exclude_globs`. Uncommon variant; users with the canonical `secrets.yaml` are still covered. One fewer cosmetic entry to scan past.

## 0.9.3

Refindex defaults trimmed + better-documented.

- **Removed `known_devices.yaml`** from the default exclude_globs. Legacy HA device_tracker persistence file; modern installs don't even write it. The exclusion was purely cosmetic — zero runtime effect.
- **Inline rationale** added next to every entry in `_DEFAULT_EXCLUDE_DIRS` and `_DEFAULT_EXCLUDE_GLOBS`. Users deciding "do I want this scanned?" now have the *why* without grepping commit history.
- `secrets.yaml` AND `secrets.yml` both kept — HA accepts either form, both contain only `key: value` pairs (never entity refs), and listing both costs nothing if your install only has one.
- `custom_components` and `blueprints` stay excluded by default with explicit reasoning in the inline comments — these need smarter walking (theme-template detection / `!input` resolution) before they're useful, not a permissive default that floods the issue panel.

## 0.9.2

P0 bugfix: `action:` vs `service:` key in modern HA YAML.

HA 2024.8+ writes `action: scene.create` in scripts and automations (the frontend emits this form; the legacy `service:` key is still accepted). The scene.create / script-call detector in `_walk_for_dynamic_signals` only read `service:`, so every step written in the modern form was invisible — dynamic entities were never registered, and references to them stayed at `dangling_entity_ref` (high severity) instead of `dynamic_entity_ref` (info).

Fix is surgical: `service = obj.get("action") or obj.get("service")` — coalesce both keys, `action` wins when both present (matches HA's own loader precedence). No other walker in the refindex reads a service verb, so the bug is confined to this one function. Both keys remain supported indefinitely — HA accepts both, we must too.

Users affected: anyone whose scripts were created/edited in HA 2024.8+ will see hundreds of false-positive `scene.temp_*` dangling refs drop once v0.9.2 is deployed.

Tests: 390 → 392.

## 0.9.1

Two fixes from the v0.9.0 deploy.

**Materialized refindex defaults in addon `options:`.** The Configuration tab now shows the full default `exclude_dirs` and `exclude_globs` lists pre-populated, so users can see exactly what's filtered without reading source. Fresh installs get them automatically. **Existing instances** with saved-empty options will still see `[]` in the UI (HA Supervisor preserves user-saved values across updates) — click **Reset** in the addon Configuration tab to pick up the new defaults, or just leave it: runtime behavior is unaffected because empty addon-option still falls through to the Python `default_factory`.

**Effective-exclusions startup log.** Server logs `refindex effective exclusions: N dirs, N globs, ...` plus the actual lists at startup, so you can verify what's in force from the addon Log tab regardless of how options were saved.

**Transitive `scene.create` propagation.** v0.9.0's detector caught `scene.create` only when the same source referenced the resulting scene. Real workflows often factor the snapshot/restore into a helper script (`script.snapshot_and_run`) called from many parents — references from the parent scripts were still flagged dangling. The detector now builds a per-source script call graph from `service: script.X` shorthand AND `service: script.turn_on` with a `target.entity_id: script.X`, then propagates dynamic entities through the call graph via fixpoint iteration (cycle-safe). If A calls B and B calls `scene.create`, A's references to that scene also get the `dynamic_entity_ref` (info) treatment.

Tool count unchanged. Tests: 388 → 390.

## 0.9.0

Refindex issue-tuning — second wave. Picks up where v0.8.10 left off, adding runtime-entity detection, provenance tagging, and explicit user-visible defaults.

**Runtime-created entity detection.** Scripts and automations that call `service: scene.create` with `data.scene_id: X` now register `entity:scene.X` as a dynamically-created entity scoped to that source. When the same source later references `scene.X` (in `scene.turn_on` / `scene.apply` / etc.), the reference is emitted as `dynamic_entity_ref` (info severity) instead of `dangling_entity_ref` (high). Scope is per-source — a `scene.create` in script A does NOT mask a typo for the same scene name in automation B. Eliminates the whole false-positive class for the common snapshot/restore pattern.

**Config-driven `dynamic_entity_patterns`** — for runtime creators we don't auto-detect (input_text set at boot, MQTT discovery entities). Patterns are fnmatch globs over the bare entity_id (`scene.temp_*`, `input_text.runtime_*`). Matches get the `dynamic_entity_ref` treatment.

**Explicit defaults in config.** `RefindexConfig` now materialises the full default `exclude_dirs` / `exclude_globs` lists in Python, mirrored in `config.example.local.yaml`. Users can see exactly what's being excluded and remove an entry if they want it scanned. The hardcoded `_LOOSE_SCAN_SKIP_DIRS`/`_LOOSE_SCAN_SKIP_SUFFIXES`/`_LOOSE_SCAN_SKIP_FILES` frozensets in `builder.py` are gone — everything reads from config. A user's list REPLACES the defaults (if you set `exclude_dirs: []` you get zero exclusions); a missing YAML field applies the defaults. The addon's `run.sh` only exports the env var when the option is non-empty, so leaving the addon option empty also falls back to defaults.

**`exclude_dashboards`** — new config field listing dashboard url_paths to skip in the structured `.storage/lovelace.<slug>` pass AND the YAML-mode dashboard pass. Useful for ULM-style dashboards that generate enormous card counts you don't want in the graph.

**Provenance tagging on every `Issue`.** New `source_kind` field: `user` (default, actionable), `vendored` (originates in `custom_components/`), or `backup` (`_backup_/`, `backup(s)/`, `.bak`/`.disabled`/etc.). Computed from the source file path via `_classify_source_kind`.

**Duplicate aggregation.** `RefIndex.issues()` now collapses identical `(code, node_id, related, severity, source_kind)` tuples with a `count` field. A cycle reached via many entry points shows once with `count=N`. Pass `group=False` for raw.

**`haops_issues` tool gains params.** `severity`, `code`, `include_noise` (default false — hides vendored/backup), `group` (default true). Response includes `source_kind`, `count` per row, `by_source_kind` summary.

**Sidebar Issues tab** updated: new "Include noise" checkbox; table adds Source and Count columns; count displays `{rows} rows · {count} total` to show the aggregation.

**Addon options + env vars.** New: `refindex_exclude_dashboards`, `refindex_dynamic_entity_patterns` in the addon Configuration tab. New env vars: `HA_OPS_REFINDEX_EXCLUDE_DASHBOARDS`, `HA_OPS_REFINDEX_DYNAMIC_ENTITY_PATTERNS`.

Tool count unchanged: 51. Tests: 381 → 388.

## 0.8.10

Issue-panel noise fix — targeting ~3,600 false positives reported on a real instance down to under 200 actionable items.

**Loose YAML scan — expanded skip list.** Added `custom_components`, `_backup_`, `backup`, `backups` to the default directory skips (vendored theme packages like ULM and backup snapshots were the dominant noise sources). Added `.bak`, `.disabled`, `.old`, `.orig`, `.backup` to a new file-suffix skip list so stale copies of real YAML files don't re-emit their refs.

**User-extendable exclusions** — new addon options `refindex_exclude_dirs` and `refindex_exclude_globs` (list values, comma-separated at the env-var level), accessible in the addon's Configuration tab alongside `backup_dir` etc. Work like gitignore: user entries **add to** the built-in defaults — never replace them, so out-of-the-box behavior can't regress. Static per-instance config, not interactive.

**True-cycle detection in `HaYamlLoader`.** The previous implementation flagged any re-entry of a file as circular — wrong for the common pattern of one file `!include`'d from many independent parents (ULM card templates do this hundreds of times). Replaced the `_visited` set with an active include stack: a file is only flagged as circular when it appears in its own ancestor chain (A → B → A). Cycles are also de-duplicated: one issue per distinct cycle signature regardless of how many entry points reach it.

**Provenance filter on `dangling_entity_ref`.** Refs originating in `custom_components/`, `_backup_/`, `backup(s)/`, or user-excluded paths are suppressed — backup files intentionally reference deleted entities. `.storage/` is NOT in this set (it contains the user's real dashboards), so legitimate dangling refs stay visible.

**Issues from inside excluded paths are also suppressed at load time** (`broken_include`, `circular_include`, `path_traversal` emitted from within a vendored/backup tree no longer bubble up).

Not in this release — deferred to v0.8.11: provenance tagging on `Issue` (`source_kind` field), duplicate aggregation (`{code, node, related}` → single entry with `count`), disabled-automation filter for dangling refs.

## 0.8.9

Docs sync — no behavior change.

- README test count 363 → 376 (3 places: header, architecture tree, roadmap implemented section).
- README **Tools** section: `haops_entity_list` description now mentions the v0.8.6 default-summary behavior + `full=true` opt-in. `haops_entity_audit` description mentions area entity:device ratio outliers (v0.8.7). `haops_entity_remove` / `haops_entity_disable` clarify they use WS, not REST, and that `success` reflects errors. `haops_system_backup` rewritten to describe Supervisor-first + REST fallback.
- README **Capability matrix** updated: entity_remove/disable rows show WS dependency (was REST); system_backup row shows Supervisor preferred / REST fallback.
- README **Reference graph tools** section now lists the loose YAML scan (v0.8.6) as a coverage tier.
- README **Roadmap → Implemented** gains a v0.8.x patches bullet summarizing the post-0.8 fixes (loose YAML, entity_list summary, ratio outliers, WS switches, supervisor backup, sidebar Health tab + dark mode).

## 0.8.8

Two P0 fixes from real-world feedback. Both involve apply paths that returned `success: true` despite 100% failure — that misleading flag is also fixed.

**`haops_entity_disable` apply step.** Was calling `POST /api/config/entity_registry/<id>` which HA removed from the REST API; every call returned HTTP 404. Switched to WS `config/entity_registry/update` (the only working path; the read-side `_get_entity_registry` already used WS fallback for the same reason). The apply response now reports `success: not errors` instead of always `true`. Same fix applied to **`haops_entity_remove`** (was using `DELETE /api/config/entity_registry/<id>`; now WS `config/entity_registry/remove`).

**`haops_system_backup` HTTP 400.** The Core REST `backup.create` service was inconsistent across HA versions and didn't expose a slug for follow-up status checks. Tool now prefers Supervisor `/backups/new/full` (the right endpoint for HA OS / Supervised installs — fast, non-blocking, returns the new backup's slug). Falls back to Core REST (`backup.create` then `hassio.backup_full`) when Supervisor isn't reachable. New params: `password` (encrypts the archive), `compressed` (default true). When all paths fail, returns `success: false` with both supervisor + core error messages instead of pretending it worked.

## 0.8.7

`haops_entity_audit` gains an area entity-to-device ratio outlier check.

Real-world signal: areas where a small number of devices map to a disproportionate number of entities — typical of integrations like pfSense, UPS monitors, or weather services that register hundreds of sensors against one device assigned to that area, distorting the area's apparent scale.

Algorithm: per area, compute `entity_count / device_count` (effective area, so device-inherited assignments count). Across all areas with ≥10 entities, take the median ratio. Flag any area whose ratio exceeds `max(3 × median, 20)` and surface as `area_ratio_outliers: [{area_id, area_name, entities, devices, ratio}]` ordered by descending ratio. Returns empty when fewer than 3 areas qualify (no median to compare against).

## 0.8.6

P0 + P1 fixes from real-world feedback.

**P0 — Refindex now sees community-themed YAML dashboards.** Added a "loose YAML scan" pass that walks every `*.yaml`/`*.yml` under `config_root` not already covered by the structured passes. Catches power-user setups that split dashboards across many YAML files in custom directories (e.g. `ui_lovelace_minimalist/dashboard/views/*.yaml`) without registering them under `lovelace.dashboards.*`. Refs found in these files emit `references` edges from a synthetic `yaml_file:<rel_path>` node, so `haops_references` and `haops_refactor_check` see the full picture. Skips: `.storage/`, `.git/`, `esphome/`, `blueprints/`, hidden dirs, `secrets.yaml`, and any file already loaded by the structured pass (no duplicate edges).

**P1 — `haops_entity_list` default response shrunk.** Previously returned an 8-field summary per entity (entity_id, friendly_name, state, last_changed, area_id, platform, device_id, disabled_by). On areas with hundreds of entities this hit MCP result-size limits (116 KB on a 419-sensor query). New default returns 3 fields: `entity_id`, `friendly_name`, `state`. Added `full=true` opt-in for the previous verbose payload. Explicit `fields=[...]` still wins when set.

## 0.8.5

Sidebar Health tab now shows the *what* and *why*.

- **Self check**: each check is rendered as a card with the status badge
  on the right, the error message highlighted in red (when present), and
  every other field (`ha_version`, `backend`, `config_root`, `writable`,
  `dashboard_access`, etc.) shown as key:value pairs underneath. No more
  guessing what made it `degraded` — you see exactly which sub-field
  failed.
- **Tools check**: each group is rendered as a card with the status badge
  on the right, the per-test breakdown (`api_config`, `api_states`,
  `api_single_state`, `dashboard_get`, etc.) listed inside with an
  individual ok/fail badge per test plus the test's own summary fields.
  Errors show up next to the failing test, not buried in the parent
  group's summary. The tools_affected list now only renders when the
  group is degraded — when everything's passing it's noise.

## 0.8.4

Sidebar Graph: bare entity_id input now works.

- Typing `sensor.temperature` (without the `entity:` prefix) in the Graph
  tab returned `HTTP 404`. `/api/ui/graph` and `/api/ui/references/{id}`
  now resolve bare entity_ids to typed form (`entity:sensor.temperature`),
  matching the resolver `haops_references` already uses.
- Sidebar JS: `fetchJson` now surfaces the server-side error body
  (`Unknown node 'X'`) instead of a bare `HTTP 404` so failures explain
  themselves.

## 0.8.3

Docs sync — no behavior change.

- REQUIREMENTS.md §11 (Extensibility Model) now carries an explicit PARKED header pointing to the v0.8.2 decision. The original spec is preserved as historical reference; nothing is in force.
- REQUIREMENTS.md §5 example `config.yaml` no longer includes `recipes_dir`/`scripts_dir`/`checks_dir` (`ExtensibilityConfig` was removed in v0.8.2).
- CLAUDE.md updated: no longer instructs to add the extensibility config fields; tool-registry comment about post-MVP recipes removed (matches `server.py`).

## 0.8.2

Scope decision + cleanup. No behavior change.

- Recipe runner / atomic multi-surface transactions explicitly **parked** for v1.0. ha-ops-mcp stays as "hands for HA power users"; multi-surface ops like rename are sequenced by the LLM controller using `haops_refactor_check` + per-surface `_diff` / `_apply` tools, with a confirm gate per surface. Full parked spec preserved at `~/.claude/plans/scalable-wiggling-hennessy.md`.
- Removed `ExtensibilityConfig` (recipes_dir / scripts_dir / checks_dir) from `src/ha_ops_mcp/config.py` — no consumers, scaffolding for the parked direction.
- Removed empty `recipes/` and `checks/` placeholder directories. `scripts/` (real dev scripts) kept.
- Dropped stale "post-MVP" comment from `src/ha_ops_mcp/server.py`.
- README "Roadmap → Planned" no longer mentions extensibility; new "Future direction: recipe runner (parked)" section explains the decision.

363 tests pass, ruff + mypy --strict clean.

## 0.8.1

Patch release driven by real-world feedback from a 2,800-entity instance.

**Fixes (P0 correctness):**
- `haops_template_render` — was calling `.json()` on `/api/template`, but HA returns `text/plain`. Every call failed. Added `RestClient.post_text` and switched the tool to use it.
- Reference indexer — YAML-mode dashboards (configured via `lovelace:` in `configuration.yaml`, with `mode: yaml` and per-dashboard `filename:` pointing at user YAML files with `!include` chains) were silently invisible. Indexer now walks them: default override (`ui-lovelace.yaml`), each named YAML dashboard, and any `!include`/`!include_dir_*` chains beneath. Dashboards with missing `filename:` emit a `dashboard_yaml_missing` issue.
- Sidebar Issues panel — `:key="i.node_id + i.code"` collided when one node had multiple issues of the same code (e.g. one dashboard view with 5 dangling refs). Alpine deduplicated the rows so only the first rendered. Same bug in pending broken-refs and Recent / Audit log lists. Switched all to index-based keys.
- Sidebar Graph — full-graph default render was attempting force-directed layout on 3k+ nodes, freezing the browser. `/api/ui/graph` no-focus now returns counts-only catalog by default; explicit `include_nodes=true` opt-in caps at 500 nodes. Subgraph endpoint also gained a `limit` parameter.
- `haops_dashboard_get` — `view="3"` (numeric string from MCP coercion) returned "no view with index/path/title '3'". Resolver now tries integer-string as index before falling back to path/title lookup.

**Sidebar UX additions:**
- Dark mode (auto-follows `prefers-color-scheme`, manual override with cycle button in header, choice persisted in `localStorage`).
- Server version shown in the top header (sourced from `/api/ui/overview`).
- New **Health** tab combining `haops_self_check` (REST/WS/DB/FS/backup connectivity) and `haops_tools_check` (per-group capability matrix with broken-tools list).

## 0.8.0

Sharpen + close edges. This release adds ergonomic wrappers for the most common "fire it now" operations, bulk entity area reassignment, integration reload, and entity registry customization — closing gaps that previously forced users into `haops_service_call` or the HA UI.

**New tools (6):**
- `haops_automation_trigger` — fire an automation by entity id.
- `haops_script_run` — run a script by entity id.
- `haops_scene_activate` — activate a scene by entity id.
- `haops_integration_reload` — reload a config entry via WS `config_entries/reload`. Useful after editing integration options or when an entry is in `setup_retry`.
- `haops_entities_assign_area` — bulk area reassignment. Two-phase confirm. Empty `area_id` clears the assignment.
- `haops_entity_customize` — update entity registry options (name, icon, unit_of_measurement, device_class) via WS `config/entity_registry/update`. Two-phase confirm.

**Tool count: 45 → 51.** Tests: 339 → 354.

## 0.7.0

Debugger release: the tools needed to answer "why didn't my automation fire?" and "what will this template render to?" without shelling out. Also folds Jinja-aware reference extraction into the v0.6 refindex, so templated automations/sensors register their real dependencies.

**New tools (5):**
- `haops_entity_history` — wraps REST `/api/history/period/<ts>`. One or many entities, arbitrary time window, `minimal_response` and `significant_changes_only` flags for payload control.
- `haops_logbook` — wraps REST `/api/logbook/<ts>`. Narrative event stream (automation triggers, script runs, device status changes), optionally filtered to one entity.
- `haops_template_render` — wraps POST `/api/template`. Preview what a `value_template:` produces against live HA state before committing it to an automation. Supports local `variables`.
- `haops_service_list` — wraps WS `get_services` with REST fallback. Returns full service schemas (field names, descriptions, required flags) so LLMs compose correct `haops_service_call` invocations.
- `haops_automation_trace` — wraps WS `trace/list` and `trace/get`. Lists recent runs for an automation, or returns the full step-by-step trace for a specific run.

**Refindex — Jinja-aware reference extraction (Layer 2):**
- The YAML walker now recurses into string scalars and extracts entity refs from embedded Jinja: `states('x')`, `state_attr('x', 'y')`, `is_state('x', ...)`, `is_state_attr(...)`, `expand(...)`, `has_value(...)`, and the attribute-access form `states.domain.object_id`.
- Extracted refs respect the surrounding edge context (trigger block → `triggered_by`, condition → `conditioned_on`, etc.), so a template-based trigger correctly registers as triggering the automation.
- Templated entity ids like `states(var)` can't be resolved statically — documented limitation; those are v0.8+ work.

**tools_check:** new `debugger` group probing `/api/template` and WS `get_services`.

**Tool count: 40 → 45.** Tests: 307 → 339.

## 0.6.0

Referential integrity release. The server now builds a typed dependency graph across every HA config layer and consults it automatically inside the mutation flow — every diff/apply tool embeds an impact summary so LLM and human see what's about to happen before they pull the trigger.

**New — reference graph:**
- HA-compatible YAML loader resolves `!include`, `!include_dir_list`, `!include_dir_merge_list`, `!include_dir_named`, `!include_dir_merge_named`, `!secret`, `!env_var`, and `homeassistant.packages`. Every resolved path runs through the path guard; broken includes degrade to Issues, not crashes.
- Reference indexer (`src/ha_ops_mcp/refindex`) walks registries, automations, scripts, scenes, groups, customize, template sensors, and `.storage/lovelace*` dashboards. Produces typed nodes (`entity:*`, `device:*`, `area:*`, `automation:*`, `script:*`, `scene:*`, `dashboard:*`, `dashboard_view:*`, `group:*`, `customize:*`, `template_sensor:*`, `floor:*`, `config_entry:*`) and typed edges (`belongs_to`, `located_in`, `provides`, `contains`, `references`, `targets`, `triggered_by`, `conditioned_on`, `renders_on`, `customizes`). Dashboard walker has no card-type allowlist — custom cards (mushroom, button-card, stack-in-card) get indexed for free as long as they use the conventional `entity:`/`entities:` keys. Jinja template refs inside `{{ ... }}` are explicitly a v0.7 concern.
- Issues computer derives `dangling_entity_ref`, `missing_device_link`, `orphan_customize`, `unused_area`, `unused_device`, `integration_error`, `broken_include`, `missing_identifier`.
- Impact analyzer (`refindex/impact.py`) dispatches per token action: config_apply / dashboard_apply / entity_remove / entity_disable / backup_revert get ref-level analysis (added_refs / removed_refs / broken_refs / affected_nodes); db_execute / exec_shell / system_restart get opaque warn-level summaries. Severity is advisory only — `confirm=true` remains the sole mutation gate.

**New tools (4):**
- `haops_references` — incoming + outgoing refs for any node. Accepts typed ids (`entity:sensor.x`) or bare entity_ids.
- `haops_graph` — subgraph around a focus node, JSON or Mermaid format, configurable depth.
- `haops_refactor_check` — "what breaks if I rename/delete X?". Returns impact + per-file ref counts + per-location edit pointers. Caller composes actual edits via existing `haops_config_diff` / `haops_dashboard_diff`.
- `haops_issues` — problem list with severity filter.

**MCP flow integration:**
- `haops_config_diff` / `_apply`, `haops_dashboard_diff` / `_apply`, `haops_entity_remove` / `_disable`, `haops_db_execute` now return `impact: {...}` inline with their diffs. Apply phase rebuilds the index from current state and re-runs impact so drift between preview and apply is visible. No new gate parameters — the two-phase `confirm=true` model is untouched.

**New — read-only sidebar UI (HA ingress panel):**
- Single-file SPA at `/ui` (Cytoscape.js + Alpine.js + Tailwind via CDN, no build step). Five tabs: Overview, Graph, Pending, Issues, Recent. Clicking a graph node refocuses; clicking an issue jumps to that node in the graph.
- HTTP API: `/api/ui/overview`, `/api/ui/graph`, `/api/ui/references/{id}`, `/api/ui/issues`, `/api/ui/pending`, `/api/ui/pending/{id}`, `/api/ui/recent`. ETag on `/ui` with `Cache-Control: no-cache, must-revalidate` so browsers revalidate but don't serve stale HTML after addon rebuilds.
- Auth: trusted via `X-Ingress-Path` header or loopback; otherwise requires `Authorization: Bearer <token>` matching `HA_OPS_TOKEN` or `SUPERVISOR_TOKEN`.
- Addon config: `ingress: true`, `ingress_port: 8901`, `ingress_entry: ui`. Panel icon changed to `mdi:graph-outline`, title to "HA Ops".

**Safety layer extensions:**
- `SafetyManager.list_tokens(include_consumed=False)` — enumerate active tokens.
- `AuditLog.read_recent(limit=50)` — tail the JSONL audit log.
- `Transaction.token_id` optional field threads through `RollbackManager.begin()` so rollback → audit → pending correlation works.

**Tool count: 36 → 40.** Tests: 188 → 307.

## 0.5.0

Addresses four operational gaps found during dashboard editing and device diagnostics on a real instance.

**New:**
- `haops_entity_state` (Gap 8): full state + attributes for one or a batch of entities. Without this, climate/media_player/sensor diagnostics had no way to read `current_temperature`, `brightness`, `unit_of_measurement`, etc. — only the bare state string. Optional `attributes` projection (`[]` = no attributes) caps payload for large entities.

**Improved:**
- `haops_dashboard_diff` + `haops_dashboard_apply` (Gap 11): new single-view replace mode. Pass `view` (index, path, or title) + `new_view`, and the server composes the full config internally. Adding one card to one view in a 15-view dashboard no longer requires round-tripping 60+ KB of unrelated views. Full `new_config` mode still works. View-append mode (omit `view`) also supported.
- `haops_dashboard_get` (Gap 10): new `summary=True` mode returns a lightweight view index `[{index, title, path, icon, type, section_count, card_count}]` — cheap enumeration without view bodies. `view` parameter now also accepts a path or title string, not just an integer index. "Find the ha-ops-lab tab" goes from 15 sequential calls to 1.
- `haops_entity_list` (Gap 9): new `area_mode` parameter. `area_mode='effective'` (default) matches on `entity.area_id OR device.area_id`, so entities that inherit area from their device (the common case) are found when querying by area. `'entity'` preserves strict entity-only matching. `'device'` matches on device area only.
- `haops_entity_list`: `area` parameter now accepts area name too, not just area_id.
- `haops_tools_check`: REST group probes `/api/states/<id>` (the `haops_entity_state` path).

**Tool count: 35 → 36.** Tests: 170 → 188.

## 0.4.0

Real-world ops probing surfaced seven gaps in the tool surface on a 2,800-entity production instance. This release addresses the P0 and P1 items.

**New tools:**
- `haops_registry_query` — generic `.storage/core.*` primitive. Supports `devices`, `entities`, `areas`, `floors`, `config_entries`. Case-insensitive substring filter across any field, projection via `fields`, pagination via `limit`/`offset`, and `count_only` for size checks. Filesystem-first with WebSocket fallback. Answers "which devices exist", "which integrations failed to load", "what areas/floors are defined" without shell fallback.
- `haops_device_info` — ergonomic wrapper: single device by id or name substring, returns full record + linked entities with current state + area name resolution. Disambiguates when multiple devices match.

**Improved:**
- `haops_entity_list` gains pagination (`limit`, `offset`, `count_only`) and projection (`fields`). Backward compatible: no default limit. New response shape includes `total`, `returned`, `truncated`. The tool description warns that unbounded output can exceed LLM tool-result size on large instances.
- `haops_config_search` default scope widened from `*.yaml` + `esphome/*.yaml` + `automations/*.yaml` to recursive `**/*.yaml` + `**/*.yml` — covers scripts/, packages/, dashboards/, etc. This fixes silent false negatives on "what references entity X?" queries.
- `haops_config_search` adds `include_registries=true` opt-in to scan `.storage/core.*` JSON files — makes device/entity registry data searchable without shell.
- `haops_tools_check` adds a new **registries** group that probes each supported registry file and reports counts.
- `haops_device_info` name matching now looks across `name_by_user`, `name`, `model`, `manufacturer` (previously only `name_by_user` via `_device_display_name`).

**Tool count: 33 → 35.** Tests: 144 → 170.

## 0.3.0

First fully-validated deployment against real Home Assistant instance (HA OS 17.2 / HA Core 2026.4.2 / Supervisor 2026.03.3 / MariaDB 10.11.6).

All 6 backend groups passing in `haops_tools_check`:
- REST API, WebSocket, Database, Filesystem, Supervisor API, Shell execution
- 33 tools, 0 known broken tools
- Works with Supervisor-injected token (addon default) and long-lived user tokens

No new features since 0.2.2 — this tag marks the v1-candidate milestone.

## 0.2.2

- **System logs** (`haops_system_logs`): add Supervisor `/core/logs` (journald) as a middle fallback between the optional `/config/home-assistant.log` file and the REST `/api/error_log` endpoint. HA OS doesn't write to the log file by default — journald via Supervisor is the canonical source.
- **Supervisor info check** in `tools_check`: report `supervisor_version`, `homeassistant_version`, `hassos_version`, and `arch` (was incorrectly trying to read `version` which doesn't exist at that key).
- `tools_check` filesystem group: `home_assistant_log` absence is no longer a failure — it's an informational check indicating log source selection.

## 0.2.1

- **Entity registry**: switch REST fallback to WebSocket (`config/entity_registry/list`). HA removed the REST endpoint `/api/config/entity_registry`. Filesystem still preferred.
- **System logs**: read `/config/home-assistant.log` directly (filesystem-first), fall back to `/api/error_log` if needed. Avoids 404s through the Supervisor proxy.
- **Addon config.yaml**: add `hassio_role: manager` so `haops_addon_*` tools can list and manage other add-ons.
- `tools_check`: drop tests for dead endpoints; add a check for the HA log file.
- Capability matrix: added **Token type** column (Any / Sup-only) to clarify which tools require the Supervisor-injected token vs. work with any token.

## 0.2.0

- Dev workflow overhaul: new Makefile targets
  - `make update` — sync source + rescan store + apply update (preserves addon options; the proper flow for config.yaml changes)
  - `make refresh` — rescan the app store so HA picks up config.yaml changes
  - `make reinstall` — full reinstall (warns: wipes addon options)
  - `make rebuild`, `make logs`, `make dev-update`, `make dev-deploy` refined
- Fixed: `ha store reload` (was incorrectly `ha apps reload`)
- Consistently use `ha apps` (deprecated: `ha addons`)
- Documented: decision tree for which target to use based on what changed

## 0.1.3

- Full addon deployment working end-to-end with the default Supervisor token (no manual token setup required).
- Route both REST and WebSocket through Supervisor proxy when using SUPERVISOR_TOKEN; route both directly to HA Core when a custom long-lived token is configured.
- Fix `haops_config_validate`: HA 2026.4 no longer exposes `config/check_config` WS command; now calls `homeassistant.check_config` service via REST with WS fallback.
- Improve WebSocket error handling: wrap exceptions with useful diagnostic info (close codes, auth rejection messages), auto-reconnect on dead connections.
- Fix WS ping/pong handling: pong responses no longer treated as command failures.
- Updated `haops_self_check` and `haops_tools_check` to use `lovelace/dashboards/list` and `get_config` as WS probes (replacing the deprecated `config/check_config`).
- Documentation: comprehensive capability matrix showing backend dependencies (REST/WS/DB/FS/Shell/Supervisor) for each of the 33 tools.
- Docs: Makefile workflow (`make dev-update`, `make logs`, `make check`).
- Updated `ha apps` commands (replaced deprecated `ha addons`).

## 0.1.2

- Add haops_tools_check: passive integration test validating each tool group (REST, WS, DB, filesystem, Supervisor, shell) with read-only operations
- Improve WebSocket auth error messages (surface auth_invalid messages and close reasons)
- Improve DB schema_version detection: multiple fallback queries for different HA schema layouts (MariaDB, PostgreSQL)

## 0.1.1

- Fix REST client URL building (aiohttp base_url path replacement issue)
- Fix connection lifecycle: REST/WS initialized via FastMCP lifespan hook
- Fix DB auto-detect: resolve !secret tagged scalars from ruamel.yaml
- Fix s6-overlay v3 compatibility (shebang, init flag)
- Fix SSE transport as addon default (stdio exits without client)
- Fix tool parameter schemas: expose real function signatures to FastMCP
- Split REST/WS URLs: Supervisor proxy for REST, direct for WebSocket
- Add haops_self_check tool with per-component diagnostics
- Expose port 8901 by default for SSE transport
- Updated docs: claude mcp add CLI, installation workflow, contributing guide
- Known issues: WebSocket auth with Supervisor token, DB schema_version null on MariaDB

## 0.1.0

- Initial release
- 32 MCP tools: database, config, dashboard, entity, system, service, backup, shell, addon management, self-check
- Two-phase confirmation for all mutating operations
- Ephemeral transaction/savepoint rollback system
- Persistent backup for config files and destructive operations
- SQL guard, path guard, shell guard with optional bypass
- SQLite, MariaDB, and PostgreSQL support
- Append-only audit log
