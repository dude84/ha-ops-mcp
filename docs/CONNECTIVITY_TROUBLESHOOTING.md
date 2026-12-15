# Connectivity Troubleshooting (Client ↔ ha-ops-mcp)

This is **not** an HA quirk — it's about the client environment (Mac + Claude Code + terminal)
reaching the MCP server. For HA-side behavior see `HA_QUIRKS.md`. For the version baseline to
diff against, see `KNOWN_GOOD_ENV.md`.

---

## #1 — "Failed to connect" but `curl` works → macOS Local Network Privacy

**Symptom:** Claude Code shows ha-ops `✗ Failed to connect`. From the same machine,
`curl http://homeassistant.local:8901/mcp` returns `401` (i.e. server is alive and reachable).

**Cause:** macOS **Local Network Privacy**. macOS attributes a CLI tool's LAN-access permission
to its responsible parent **app bundle** (iTerm2 / Terminal / Ghostty / VS Code), *not* to the
`claude`/bun binary. When the terminal app updates, its code signature changes, macOS treats it
as a new app, and the **Local Network grant is reset**. Every process the terminal spawns
(zsh → claude → bun) then loses LAN socket access.

**Why curl still works:** `/usr/bin/curl` is an Apple-signed system binary, exempt from Local
Network Privacy. So the smoking gun is **curl works, `claude` doesn't**.

**Signature in logs** (`~/Library/Caches/claude-cli-nodejs/<project>/mcp-logs-ha-ops/*.jsonl`):
```
Testing basic HTTP connectivity to http://homeassistant.local:8901/mcp
HTTP Connection failed after 4ms: ... (code: FailedToOpenSocket, errno: none)
```
Failure is **instant** (~4 ms, no network timeout) with `errno: none` — the OS denied it, no
syscall happened. `EHOSTUNREACH` / `ConnectionRefused` with `errno: none` are the same thing.

**3-line confirm** (public ok, LAN blocked, loopback ok = LNP):
```bash
node -e "fetch('https://api.github.com/zen').then(r=>r.text()).then(t=>console.log('public OK',t.slice(0,20)))"
node -e "fetch('http://10.0.0.150:8901/mcp',{method:'POST'}).then(r=>console.log('LAN OK',r.status)).catch(e=>console.log('LAN',e.cause?.code||e.message))"
node -e "fetch('http://127.0.0.1:1/').catch(e=>console.log('loopback',e.cause?.code||e.message))"
```

**Fix:**
1. System Settings → Privacy & Security → **Local Network**.
2. Toggle the terminal app (**iTerm**) OFF→ON. If not listed, trigger a LAN request once so macOS
   registers it, then re-check.
3. **Cmd-Q the terminal and relaunch** — Local Network changes only apply on app restart.
4. `claude mcp list` should flip to `! Needs authentication`. Then `/mcp` → ha-ops → Authenticate.

**It also happens without a terminal update** (2026-12-14, iTerm2 3.7.9 unchanged): `/mcp`
reconnect fails repeatedly, and quitting and relaunching iTerm2 alone fixes it. Only same-subnet
hosts are blocked: a routed, off-subnet instance (Poland at `10.1.0.150`) keeps working in the same
session, so "one instance up, the other down" does not rule out LNP.

---

## #2 — `Protected resource ... does not match expected` → don't use an IP in the URL

If you "fix" #1 by swapping the MCP URL to a raw IP (`http://10.0.0.150:8901/mcp`), OAuth then
fails with:
```
SDK auth failed: Protected resource http://homeassistant.local:8901/ does not match expected http://10.0.0.150:8901/mcp (or origin)
```
HA's OAuth protected-resource metadata pins `resource: http://homeassistant.local:8901/`. RFC 8707
requires the client URL to match the advertised resource/origin. **Keep the mDNS hostname** in the
MCP config:
```
claude mcp add --transport http ha-ops http://homeassistant.local:8901/mcp
```

---

## #3 — `Refusing to send credentials to non-https token endpoint` → Claude Code TLS guard (2026-08)

Fresh OAuth flows (new project, new server entry, cleared token store) fail with:
```
Refusing to send credentials to non-https token endpoint 'http://homeassistant.local:8901/token'.
OAuth token requests MUST use TLS (localhost / 127.0.0.1 / ::1 are exempt).
```
Introduced in Claude Code ~v2.1.234–2.1.237 (Aug 17–20, 2026; not mentioned in its release
notes — likely a bundled MCP SDK update). The client now enforces OAuth 2.0's TLS requirement
for token endpoints (RFC 6749 §3.2); upstream treats this as intended behavior (claude-code
issue #3320 "OAuth2 requirement for http servers, even in local environments" — closed, not
planned). It is the client-side twin of the SDK HTTPS requirement this addon already patches
server-side at startup.

Consequences:
- **Already-authorized entries keep working** on cached tokens (Claude Code MCP OAuth creds are
  scoped per project for local-scope servers) — but any *fresh* OAuth dance to a non-localhost
  plain-http endpoint is dead. Expect existing entries to break whenever a full re-auth is forced.
- There is **no client-side override** (no env var / settings key / flag).
- **Resolution (v0.62.0):** static Bearer token is now the DEFAULT auth mode (`auth_mode: token`,
  `auth_token` in the addon Configuration or auto-generated + printed once in the addon log).
  Clients connect with `claude mcp add --transport http ... --header "Authorization: Bearer ..."`
  — the header suppresses OAuth discovery entirely, which also lifts the #2 hostname restriction
  (raw-IP URLs become usable, e.g. over VPN). OAuth is retained as an EXPERIMENTAL mode
  (`auth_mode: oauth`) for deployments with a TLS reverse proxy in front of port 8901
  (+ `auth_issuer_url` set to the https URL) or localhost access.

---

## #4 — every call returns `-32602 Invalid request parameters` → stale session after an addon restart

**Symptom:** every tool call fails identically, including no-parameter ones like `haops_self_check`.
The error names *parameters*, so it reads like a malformed call or a broken tool.

**Cause:** the client holds an MCP session bound to the addon process that existed before the
restart. The addon came back as a new process; the old session id means nothing to it. This fires
after any addon restart or update — including one you triggered yourself via
`haops_addon_restart` / `haops_addon_update`, whose previews warn about it when the target is this
addon.

**Fix:** reconnect the server (Claude Code: `/mcp`). Tools work again immediately, no restart of
anything else needed.

**Not this** if `curl` also fails — that's #1 or a genuinely stopped addon. A stale session still
answers `curl` with a `401`/`400`, because the HTTP server is healthy.

---

## Don't chase these (red herrings)

- **HA core update** — verify with `curl` first; if curl reaches the endpoint, HA is not the cause.
  (During the 2026-06-04 incident HA was on 2026.5.4 and hadn't even taken 2026.6.)
- **Claude Code update** — coincidental; LNP attribution is to the *terminal*, not `claude`.
- **MCP config / OAuth store** — an empty token (`has_access:false`) just means re-auth, not breakage.
- **Bun `.local` mDNS** — once LNP is restored, `homeassistant.local` resolves and connects fine.

---

## Triage order (fastest first)

1. `curl -i -X POST http://homeassistant.local:8901/mcp` — reachable? If `401`, server is fine → it's the client.
2. Read the latest `mcp-logs-ha-ops/*.jsonl` — look for the fast `FailedToOpenSocket`/`errno: none` line.
3. All calls failing with `-32602` while `curl` answers? → **#4**, reconnect with `/mcp`.
4. Apply **#1** (Local Network grant + terminal restart).
5. Diff live versions against `KNOWN_GOOD_ENV.md` to spot which component moved.
