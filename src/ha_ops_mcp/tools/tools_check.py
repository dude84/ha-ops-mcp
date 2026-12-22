"""Passive integration test — validate each tool group works against real HA.

Unlike haops_self_check (which validates configuration/connectivity),
haops_tools_check exercises each tool group with real operations to
confirm that the haops_* tools can actually do their job.

All operations are READ-ONLY. Nothing is mutated.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING, Any

from ha_ops_mcp.compat import compat_info
from ha_ops_mcp.server import registry

if TYPE_CHECKING:
    from ha_ops_mcp.server import HaOpsContext


async def _check_rest_api(ctx: HaOpsContext) -> dict[str, Any]:
    """Exercise REST endpoints used by entity/system/service tools."""
    from ha_ops_mcp.connections.rest import RestClientError

    checks: dict[str, Any] = {}

    try:
        config = await ctx.rest.get("/api/config")
        checks["api_config"] = {
            "ok": True,
            "ha_version": config.get("version"),
        }
    except Exception as e:
        checks["api_config"] = {"ok": False, "error": str(e)[:200]}

    try:
        states = await ctx.rest.get("/api/states")
        checks["api_states"] = {
            "ok": True,
            "entity_count": len(states) if isinstance(states, list) else 0,
        }
    except Exception as e:
        checks["api_states"] = {"ok": False, "error": str(e)[:200]}

    # Single-entity state lookup — powers haops_entity_state
    if checks["api_states"].get("ok") and isinstance(states, list) and states:
        try:
            probe_id = states[0].get("entity_id")
            if probe_id:
                raw = await ctx.rest.get(f"/api/states/{probe_id}")
                checks["api_single_state"] = {
                    "ok": isinstance(raw, dict) and "state" in raw,
                    "entity_id": probe_id,
                }
        except Exception as e:
            checks["api_single_state"] = {"ok": False, "error": str(e)[:200]}

    # Config check route — powers haops_config_validate. A GET is a cheap
    # existence probe: the view only accepts POST, so 405 means the route is
    # registered and 404 means HA removed it. Running the check itself would
    # load the whole config, which is too heavy for a passive probe.
    try:
        await ctx.rest.get("/api/config/core/check_config")
        checks["check_config_route"] = {"ok": True, "probe": "GET answered"}
    except RestClientError as e:
        checks["check_config_route"] = {
            "ok": e.status == 405,
            "endpoint": "POST /api/config/core/check_config",
            **(
                {"probe": "route present (405 on GET)"}
                if e.status == 405
                else {"error": str(e)[:200]}
            ),
        }
    except Exception as e:
        checks["check_config_route"] = {"ok": False, "error": str(e)[:200]}

    # Reload service — powers haops_integration_reload. Read-only: look it
    # up in the service catalogue rather than reloading anything.
    try:
        services = await ctx.rest.get("/api/services")
        ha_core: dict[str, Any] = next(
            (d for d in services or [] if d.get("domain") == "homeassistant"),
            {},
        )
        present = "reload_config_entry" in (ha_core.get("services") or {})
        checks["reload_config_entry_service"] = {
            "ok": present,
            "service": "homeassistant.reload_config_entry",
            **({} if present else {"error": "service not registered"}),
        }
    except Exception as e:
        checks["reload_config_entry_service"] = {
            "ok": False, "error": str(e)[:200],
        }

    # Note: /api/config/entity_registry was removed from REST (WS-only now).
    # Entity registry is read from filesystem with WS fallback — tested in
    # the filesystem/websocket groups. Not tested here.

    # Note: /api/error_log may 404 via Supervisor proxy (permission-scoped).
    # haops_system_logs reads /config/home-assistant.log first, REST as fallback.
    # That fallback is tested by the filesystem group.

    all_ok = all(c.get("ok") for c in checks.values())
    return {
        "status": "pass" if all_ok else "fail",
        "tools_affected": [
            "haops_entity_list", "haops_entity_audit", "haops_entity_state",
            "haops_system_info", "haops_system_logs", "haops_service_call",
            "haops_monitor_entity", "haops_config_validate",
            "haops_integration_reload",
        ],
        "tests": checks,
    }


async def _check_websocket(ctx: HaOpsContext) -> dict[str, Any]:
    """Exercise WS commands used by dashboard/config tools."""
    checks: dict[str, Any] = {}

    try:
        await ctx.ws.send_command("ping")
        checks["ping"] = {"ok": True}
    except Exception as e:
        checks["ping"] = {"ok": False, "error": str(e)[:200]}

    # If ping didn't work, don't bother with further commands
    if checks["ping"]["ok"]:
        try:
            result = await ctx.ws.send_command("get_config")
            checks["get_config"] = {
                "ok": True,
                "ha_version": (
                    result.get("version") if isinstance(result, dict) else None
                ),
            }
        except Exception as e:
            checks["get_config"] = {"ok": False, "error": str(e)[:200]}

        dashboards: list[Any] | None = None
        try:
            result = await ctx.ws.send_command("lovelace/dashboards/list")
            dashboards = result if isinstance(result, list) else None
            checks["dashboards_list"] = {
                "ok": True,
                "count": len(dashboards) if dashboards is not None else 0,
            }
        except Exception as e:
            checks["dashboards_list"] = {"ok": False, "error": str(e)[:200]}

        # Round-trip a real dashboard read through _get_dashboard_config so a
        # regression in either tier (filesystem path build, WS kwargs) is
        # caught here instead of in the middle of a user session.
        try:
            from ha_ops_mcp.tools.dashboard import _get_dashboard_config

            target_id = "lovelace"
            if dashboards:
                first = next(
                    (d for d in dashboards if isinstance(d, dict) and d.get("url_path")),
                    None,
                )
                if first is not None:
                    target_id = first["url_path"]
            cfg = await _get_dashboard_config(ctx, target_id)
            checks["dashboard_get"] = {
                "ok": cfg is not None,
                "url_path": target_id,
                **({"error": "no config returned"} if cfg is None else {}),
            }
        except Exception as e:
            checks["dashboard_get"] = {"ok": False, "error": str(e)[:200]}

    all_ok = all(c.get("ok") for c in checks.values())
    return {
        "status": "pass" if all_ok else ("partial" if checks["ping"].get("ok") else "fail"),
        "tools_affected": [
            "haops_dashboard_list", "haops_dashboard_get",
            "haops_dashboard_diff", "haops_dashboard_patch",
            "haops_dashboard_apply",
            "haops_batch_preview", "haops_batch_apply",
            "haops_dashboard_resources",
            "haops_entity_toggle", "haops_entity_remove",
            "haops_entity_rename",
            "haops_ws_command", "haops_zha_reconfigure_device",
            "haops_zigbee_scan",
        ],
        "tests": checks,
    }


async def _check_database(ctx: HaOpsContext) -> dict[str, Any]:
    """Exercise DB queries used by db tools."""
    if ctx.db is None:
        return {
            "status": "skip",
            "reason": "Database not configured",
            "tools_affected": [
                "haops_db_query", "haops_db_health", "haops_db_execute",
                "haops_db_purge", "haops_db_statistics",
            ],
        }

    checks: dict[str, Any] = {}

    # Basic query
    try:
        result = await ctx.db.query("SELECT 1 AS one", limit=1)
        checks["basic_query"] = {
            "ok": len(result.rows) == 1,
            "backend": ctx.db.backend_type,
        }
    except Exception as e:
        checks["basic_query"] = {"ok": False, "error": str(e)[:200]}

    # HA schema tables — required for db_health, db_statistics
    try:
        result = await ctx.db.query("SELECT COUNT(*) AS c FROM states", limit=1)
        checks["states_table"] = {
            "ok": True,
            "row_count": result.rows[0].get("c") if result.rows else 0,
        }
    except Exception as e:
        checks["states_table"] = {"ok": False, "error": str(e)[:200]}

    try:
        result = await ctx.db.query(
            "SELECT COUNT(*) AS c FROM statistics_meta", limit=1
        )
        checks["statistics_meta"] = {
            "ok": True,
            "row_count": result.rows[0].get("c") if result.rows else 0,
        }
    except Exception as e:
        checks["statistics_meta"] = {"ok": False, "error": str(e)[:200]}

    # Health metrics
    try:
        health = await ctx.db.health()
        checks["health"] = {
            "ok": True,
            "schema_version": health.schema_version,
            "tables_found": len(health.table_sizes),
        }
    except Exception as e:
        checks["health"] = {"ok": False, "error": str(e)[:200]}

    all_ok = all(c.get("ok") for c in checks.values())
    return {
        "status": "pass" if all_ok else "fail",
        "tools_affected": [
            "haops_db_query", "haops_db_health", "haops_db_execute",
            "haops_db_purge", "haops_db_statistics",
        ],
        "tests": checks,
    }


async def _check_filesystem(ctx: HaOpsContext) -> dict[str, Any]:
    """Exercise filesystem reads used by config/entity tools."""
    checks: dict[str, Any] = {}
    config_root = Path(ctx.config.filesystem.config_root)

    checks["config_root"] = {
        "ok": config_root.is_dir(),
        "path": str(config_root),
    }

    ha_version_file = config_root / ".HA_VERSION"
    if ha_version_file.exists():
        try:
            checks["ha_version_file"] = {
                "ok": True,
                "version": ha_version_file.read_text().strip(),
            }
        except Exception as e:
            checks["ha_version_file"] = {"ok": False, "error": str(e)[:200]}
    else:
        checks["ha_version_file"] = {
            "ok": False,
            "note": ".HA_VERSION not found (non-critical)",
        }

    configuration_yaml = config_root / "configuration.yaml"
    checks["configuration_yaml"] = {
        "ok": configuration_yaml.exists(),
        "readable": configuration_yaml.is_file() if configuration_yaml.exists() else False,
    }

    # home-assistant.log — optional source for haops_system_logs
    # HA OS uses journald instead (Supervisor /core/logs endpoint),
    # so absence of this file is NOT a failure.
    ha_log = config_root / "home-assistant.log"
    checks["home_assistant_log"] = {
        "ok": True,
        "exists": ha_log.is_file(),
        "note": (
            "Primary log source for haops_system_logs" if ha_log.is_file()
            else "Not present (HA uses journald — logs read via Supervisor)"
        ),
    }

    # Critical checks: config_root must work; other file reads are best-effort
    critical_ok = checks["config_root"]["ok"]
    return {
        "status": "pass" if critical_ok else "fail",
        "tools_affected": [
            "haops_config_read", "haops_config_patch",
            "haops_config_create", "haops_config_apply", "haops_config_search",
            "haops_batch_preview", "haops_batch_apply",
            "haops_system_logs",
        ],
        "tests": checks,
    }


async def _check_registries(ctx: HaOpsContext) -> dict[str, Any]:
    """Exercise each .storage/core.* registry used by haops_registry_query.

    Probes filesystem access first, then reports count. Failure on a given
    registry means haops_registry_query for that registry won't work
    (though WS fallback may still succeed at runtime for some types).
    """
    from ha_ops_mcp.storage_registry import REGISTRY_SPECS

    checks: dict[str, Any] = {}
    for name, spec in REGISTRY_SPECS.items():
        path = Path(ctx.config.filesystem.config_root) / spec.file
        if not path.is_file():
            checks[name] = {
                "ok": bool(spec.ws_command),
                "file": str(path),
                "exists": False,
                "note": (
                    f"File missing — will try WS fallback ({spec.ws_command})"
                    if spec.ws_command
                    else "File missing and no WS fallback — registry unavailable"
                ),
            }
            continue
        try:
            data = json.loads(path.read_text())
            body = data.get("data", {})
            records = body.get(spec.data_key, [])
            for key in spec.extra_keys:
                records = records + body.get(key, [])
            checks[name] = {
                "ok": isinstance(records, list),
                "file": str(path),
                "count": len(records) if isinstance(records, list) else 0,
            }
        except Exception as e:
            checks[name] = {
                "ok": False,
                "file": str(path),
                "error": str(e)[:200],
            }

    # haops_device_remove needs the LIVE entry list: supports_remove_device is
    # a runtime capability of the loaded integration and is absent from
    # .storage/core.config_entries, so the file cannot answer it.
    try:
        from ha_ops_mcp.tools.device import _config_entries_by_id
        entries = await _config_entries_by_id(ctx)
        checks["config_entries_live"] = {
            # The command answering at all is the signal; an instance can
            # legitimately report zero entries (and the test fixtures do).
            "ok": True,
            "command": "config_entries/get",
            "count": len(entries),
            "removable_device_entries": sum(
                1 for e in entries.values() if e.get("supports_remove_device")
            ),
        }
    except Exception as e:
        checks["config_entries_live"] = {
            "ok": False,
            "command": "config_entries/get",
            "error": str(e)[:200],
            "note": (
                "haops_device_remove cannot check per-entry removability "
                "without this."
            ),
        }

    all_ok = all(c.get("ok") for c in checks.values())
    return {
        "status": "pass" if all_ok else "partial",
        "tools_affected": [
            "haops_registry_query",
            "haops_device_info",
            "haops_device_remove",
            "haops_entity_list",
            "haops_entity_audit",
            "haops_entity_find",
        ],
        "tests": checks,
    }


async def _check_supervisor(ctx: HaOpsContext) -> dict[str, Any]:
    """Exercise Supervisor API for addon tools."""
    import aiohttp

    checks: dict[str, Any] = {}

    try:
        from ha_ops_mcp.tools.addon import _supervisor_token

        headers = {"Authorization": f"Bearer {_supervisor_token(ctx)}"}
        timeout = aiohttp.ClientTimeout(total=5)
        async with aiohttp.ClientSession() as session, session.get(
            "http://supervisor/info", headers=headers, timeout=timeout
        ) as resp:
            if resp.status == 200:
                data = await resp.json()
                result = data.get("data", {})
                checks["supervisor_info"] = {
                    "ok": True,
                    "supervisor_version": result.get("supervisor"),
                    "homeassistant_version": result.get("homeassistant"),
                    "hassos_version": result.get("hassos"),
                    "arch": result.get("arch"),
                }
            else:
                checks["supervisor_info"] = {
                    "ok": False,
                    "error": f"HTTP {resp.status}",
                }
    except Exception as e:
        checks["supervisor_info"] = {
            "ok": False,
            "error": str(e)[:200],
            "note": "Not running in addon context (expected for standalone)",
        }

    if checks["supervisor_info"].get("ok"):
        try:
            async with aiohttp.ClientSession() as session, session.get(
                "http://supervisor/addons",
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=5),
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    addons = data.get("data", {}).get("addons", [])
                    checks["addons_list"] = {"ok": True, "count": len(addons)}
                else:
                    checks["addons_list"] = {
                        "ok": False,
                        "error": f"HTTP {resp.status}",
                    }
        except Exception as e:
            checks["addons_list"] = {"ok": False, "error": str(e)[:200]}

    status = "skip" if not checks["supervisor_info"].get("ok") else (
        "pass" if all(c.get("ok") for c in checks.values()) else "fail"
    )
    return {
        "status": status,
        "tools_affected": [
            "haops_addon_list", "haops_addon_info",
            "haops_addon_logs", "haops_addon_restart",
            "haops_addon_update", "haops_system_core",
        ],
        "tests": checks,
    }


#: IEEE that cannot belong to a real device. Sent to `zha/devices/reconfigure`
#: purely to make ZHA answer — a live command rejects it with "Device not
#: found" *before* touching any hardware, while a command that HA has dropped
#: answers "Unknown command". Nothing is reconfigured either way.
_NULL_IEEE = "00:00:00:00:00:00:00:00"


async def _probe_zha_ws(ctx: HaOpsContext) -> dict[str, Any]:
    """Probe that the `zha/*` WebSocket commands our tools call still exist.

    The zigpy DB read below proves ZHA is installed; it says nothing about the
    WS surface. HA has quietly deleted `zha/*` commands before — `zha/devices/
    remove` and `zha/device/remove` both answer "Unknown command" as of 2026.7
    — and `haops_zha_reconfigure_device` / `haops_zigbee_scan` would have gone
    silently broken. This probe makes that visible.

    Only `zha/devices/reconfigure` is probed. It is the cheapest live signal:
    a bogus IEEE fails fast and harmlessly. `zha/topology/update` is
    deliberately NOT probed — it kicks off a full mesh walk that takes 30-60s
    and floods the network, which is not something a health check should do.
    """
    from ha_ops_mcp.connections.websocket import WebSocketError

    try:
        await ctx.ws.send_command("zha/devices/reconfigure", ieee=_NULL_IEEE)
    except WebSocketError as e:
        msg = str(e)
        if "unknown command" in msg.lower():
            return {
                "ok": False,
                "command": "zha/devices/reconfigure",
                "error": "Command no longer exists on this HA/ZHA version.",
                "impact": "haops_zha_reconfigure_device is broken. "
                "haops_zigbee_scan (zha/topology/update) is likely broken too.",
            }
        # Any other error means ZHA parsed the command and rejected the
        # payload — which is exactly what we wanted to prove.
        return {"ok": True, "command": "zha/devices/reconfigure", "probe": "rejected_bogus_ieee"}
    except Exception as e:
        return {"ok": False, "command": "zha/devices/reconfigure", "error": str(e)[:200]}

    # A bogus IEEE should never succeed. If it does, ZHA changed semantics.
    return {
        "ok": True,
        "command": "zha/devices/reconfigure",
        "probe": "accepted_bogus_ieee",
        "note": "Command exists but did not reject an all-zero IEEE — "
        "ZHA validation may have changed.",
    }


async def _check_zigbee(ctx: HaOpsContext) -> dict[str, Any]:
    """Check the zigpy DB is present + readable (powers haops_zigbee_info)."""
    from ha_ops_mcp.tools.zigbee import _read_zigbee_db, _zigbee_db_path

    checks: dict[str, Any] = {}
    db_path = _zigbee_db_path(ctx)
    if not db_path.exists():
        return {
            "status": "skip",
            "reason": f"No zigbee.db at {db_path} (not a ZHA install).",
            "tools_affected": [
                "haops_zigbee_info", "haops_zigbee_scan",
                "haops_zha_reconfigure_device",
            ],
            "tests": {"zigbee_db_present": {"ok": False}},
        }
    try:
        import asyncio
        data = await asyncio.to_thread(_read_zigbee_db, str(db_path))
        checks["zigbee_db_read"] = {
            "ok": True,
            "device_count": len(data.get("devices", [])),
            "table_versions": data.get("tables"),
        }
    except Exception as e:
        checks["zigbee_db_read"] = {"ok": False, "error": str(e)[:200]}

    checks["zha_ws_commands"] = await _probe_zha_ws(ctx)

    all_ok = all(c.get("ok") for c in checks.values())
    return {
        "status": "pass" if all_ok else "fail",
        "tools_affected": [
            "haops_zigbee_info", "haops_zigbee_scan",
            "haops_zha_reconfigure_device",
        ],
        "tests": checks,
    }


async def _check_ui(ctx: HaOpsContext) -> dict[str, Any]:
    """Check the headless-browser capture stack (powers haops_ui_* tools).

    Read-only and cheap: reports whether Playwright/Chromium is present (Debian
    build) and whether a frontend token is configured. Does NOT launch a browser
    — a real capture needs a reachable HA frontend + valid LLAT, exercised by the
    UI tools themselves.
    """
    from ha_ops_mcp.ui.capture import browser_available

    tools = [
        "haops_ui_screenshot", "haops_ui_perf", "haops_ui_interact",
        "haops_ui_trace", "haops_capture_show",
    ]
    if not browser_available():
        return {
            "status": "skipped",
            "reason": "Playwright/Chromium not in this image (Alpine build or "
            "browser stack absent). The UI tools need the Debian addon build.",
            "tools_affected": tools,
            "tests": {"browser_available": {"ok": False}},
        }
    has_token = bool(ctx.config.ha.resolve_token())
    try:
        import PIL  # noqa: F401

        pillow_ok = True
    except ImportError:
        pillow_ok = False
    checks = {
        "browser_available": {"ok": True},
        "access_token_present": {"ok": has_token},
        "pillow_available": {"ok": pillow_ok},  # haops_capture_show downscaler
    }
    if not has_token:
        return {
            "status": "skipped",
            "reason": "Browser present but no HA access token — UI tools need a "
            "long-lived access token (set ha.token).",
            "tools_affected": tools,
            "tests": checks,
        }
    return {"status": "pass", "tools_affected": tools, "tests": checks}


async def _check_user(ctx: HaOpsContext) -> dict[str, Any]:
    """Check the user-management tools (haops_user_*) are reachable.

    Read-only: lists users via the WS admin API (`config/auth/list`). Mutating
    user ops (create/update/delete) are two-phase + exercised on real use, not
    here. Skips gracefully if the WS call isn't available (non-admin token / not
    reachable) rather than failing the whole check.
    """
    tools = [
        "haops_user_list", "haops_user_create",
        "haops_user_update", "haops_user_delete",
    ]
    try:
        res = await ctx.ws.send_command("config/auth/list")
        users = res if isinstance(res, list) else res.get("result", res)
        n = len(users) if isinstance(users, list) else None
        return {
            "status": "pass",
            "tools_affected": tools,
            "tests": {"auth_list": {"ok": True, "user_count": n}},
        }
    except Exception as e:
        return {
            "status": "skipped",
            "reason": "config/auth/list unavailable (needs an admin token / "
            f"live HA): {str(e)[:140]}",
            "tools_affected": tools,
            "tests": {"auth_list": {"ok": False}},
        }


async def _check_shell(ctx: HaOpsContext) -> dict[str, Any]:
    """Exercise shell subprocess execution."""
    import asyncio

    checks: dict[str, Any] = {}

    try:
        proc = await asyncio.create_subprocess_shell(
            "echo ha-ops-tools-check",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=5)
        output = stdout.decode().strip()
        checks["echo"] = {
            "ok": proc.returncode == 0 and output == "ha-ops-tools-check",
            "output": output,
            "exit_code": proc.returncode,
        }
    except Exception as e:
        checks["echo"] = {"ok": False, "error": str(e)[:200]}

    try:
        config_root = ctx.config.filesystem.config_root
        proc = await asyncio.create_subprocess_shell(
            f"ls -la {config_root} | head -3",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=5)
        checks["config_access"] = {
            "ok": proc.returncode == 0,
            "exit_code": proc.returncode,
        }
    except Exception as e:
        checks["config_access"] = {"ok": False, "error": str(e)[:200]}

    all_ok = all(c.get("ok") for c in checks.values())
    return {
        "status": "pass" if all_ok else "fail",
        "tools_affected": ["haops_exec_shell"],
        "tests": checks,
    }


async def _check_docker(ctx: HaOpsContext) -> dict[str, Any]:
    """Probe the Docker socket behind the container tools.

    Reports ``skip`` — not ``fail`` — when the socket is absent. That is the
    default, correct state for any install running with Protection mode ON, and
    turning it into a failure would make ``all_pass`` unreachable for everyone
    who hasn't opted in.
    """
    checks: dict[str, Any] = {}

    if ctx.docker is None or not ctx.docker.available():
        return {
            "status": "skip",
            "tools_affected": [
                "haops_container_list",
                "haops_container_logs",
                "haops_container_exec",
            ],
            "reason": (
                ctx.docker.unavailable_reason
                if ctx.docker is not None
                else "Docker client not initialised."
            ),
            "tests": {},
        }

    checks["socket"] = {"ok": True, "path": ctx.docker.socket_path()}

    try:
        containers = await ctx.docker.containers(all_containers=True)
        running = [c for c in containers if c.get("state") == "running"]
        checks["list"] = {
            "ok": len(containers) > 0,
            "total": len(containers),
            "running": len(running),
        }
    except Exception as e:
        checks["list"] = {"ok": False, "error": str(e)[:200]}
        containers = []

    # Exec against our OWN container: proves the exec path end-to-end (create,
    # start, demux, exit code) without touching anything else on the host.
    self_name = None
    for c in containers:
        if "ha_ops_mcp" in (c.get("name") or "") or "ha-ops-mcp" in (
            c.get("name") or ""
        ):
            self_name = c.get("name")
            break

    if self_name:
        try:
            result = await ctx.docker.exec_run(
                self_name, ["echo", "ha-ops-tools-check"], timeout=15.0
            )
            checks["exec"] = {
                "ok": result.get("exit_code") == 0
                and "ha-ops-tools-check" in result.get("stdout", ""),
                "exit_code": result.get("exit_code"),
                "container": self_name,
            }
        except Exception as e:
            checks["exec"] = {"ok": False, "error": str(e)[:200]}
    else:
        # Socket works but we couldn't find ourselves — exec is unproven, so
        # say so rather than quietly passing on the list check alone.
        checks["exec"] = {
            "ok": False,
            "error": "Could not identify own container to probe exec",
        }

    # disk_usage — read-only probe of the endpoint behind haops_docker_prune.
    # Reports reclaimable bytes so an oversized host is visible in a health run.
    try:
        usage = await ctx.docker.disk_usage()
        checks["disk_usage"] = {
            "ok": True,
            "images_size": usage.get("images_size"),
            "reclaimable": usage.get("reclaimable"),
            "dangling_count": usage.get("dangling_count"),
        }
    except Exception as e:
        checks["disk_usage"] = {"ok": False, "error": str(e)[:200]}

    all_ok = all(c.get("ok") for c in checks.values())
    return {
        "status": "pass" if all_ok else "partial",
        "tools_affected": [
            "haops_container_list",
            "haops_container_logs",
            "haops_container_exec",
            "haops_docker_prune",
        ],
        "tests": checks,
    }


async def _check_debugger(ctx: HaOpsContext) -> dict[str, Any]:
    """Probe the endpoints behind the v0.7 debugger tools."""
    checks: dict[str, Any] = {}
    ha_url = ctx.config.ha.url

    # /api/template — used by haops_template_render. The endpoint returns
    # text/plain (not JSON), so use post_text() instead of post().
    try:
        rendered = await ctx.rest.post_text(
            "/api/template", {"template": "{{ 1 + 1 }}"}
        )
        checks["template_render"] = {
            "ok": rendered.strip() == "2",
            "sample": rendered[:40],
        }
    except Exception as e:
        checks["template_render"] = {
            "ok": False,
            "error": str(e)[:200],
            "url_tried": f"{ha_url}/api/template",
            "hint": (
                "POST /api/template failed. Check: "
                "(1) Is the REST API reachable at the URL above? "
                "(2) Does the token have access to the template "
                "service? (3) HA Core logs for REST API errors."
            ),
        }

    # WS get_services — used by haops_service_list
    try:
        data = await ctx.ws.send_command("get_services")
        ok = isinstance(data, dict) and len(data) > 0
        checks["services_schema"] = {
            "ok": ok,
            "domain_count": len(data) if isinstance(data, dict) else 0,
        }
    except Exception as e:
        checks["services_schema"] = {
            "ok": False,
            "error": str(e)[:200],
            "hint": (
                "WS get_services failed. If the WebSocket self-check "
                "also shows degraded/fail, fix the WS connection "
                "first — this probe depends on it."
            ),
        }

    all_ok = all(c.get("ok") for c in checks.values())
    return {
        "status": "pass" if all_ok else "partial",
        "tools_affected": [
            "haops_entity_history", "haops_logbook", "haops_template_render",
            "haops_service_list", "haops_automation_trace",
        ],
        "tests": checks,
    }


async def _check_helpers(ctx: HaOpsContext) -> dict[str, Any]:
    """Probe the WS collection-helper API used by haops_helper_*.

    Lists `input_boolean` and `counter` — one input-style domain and one
    non-input domain — to confirm the <domain>/list shape works on this
    HA. Read-only; no helpers are created or modified.
    """
    tools_affected = [
        "haops_helper_list", "haops_helper_create",
        "haops_helper_update", "haops_helper_delete",
    ]
    checks: dict[str, Any] = {}
    for domain in ("input_boolean", "counter"):
        try:
            result = await ctx.ws.send_command(f"{domain}/list")
            checks[f"{domain}_list"] = {
                "ok": isinstance(result, list),
                "count": len(result) if isinstance(result, list) else 0,
            }
        except Exception as e:
            checks[f"{domain}_list"] = {"ok": False, "error": str(e)[:200]}

    all_ok = all(c.get("ok") for c in checks.values())
    return {
        "status": "pass" if all_ok else "fail",
        "tools_affected": tools_affected,
        "tests": checks,
    }


async def _check_marketplace(ctx: HaOpsContext) -> dict[str, Any]:
    """Probe the Marketplace store read by haops_marketplace_*.

    ``skip`` when .storage/marketplace.repositories is absent (HA before
    2026.12, or Marketplace never loaded). Read-only; uninstall is not probed.
    """
    from ha_ops_mcp.tools.marketplace import _load

    tools_affected = ["haops_marketplace_list", "haops_marketplace_uninstall"]
    repos = _load(ctx)
    if repos is None:
        return {
            "status": "skip",
            "tools_affected": tools_affected,
            "tests": {"store": {"ok": False, "note": "no marketplace store"}},
        }
    installed = sum(1 for r in repos.values() if isinstance(r, dict) and r.get("installed"))
    ok = bool(repos)
    return {
        "status": "pass" if ok else "fail",
        "tools_affected": tools_affected,
        "tests": {"store": {"ok": ok, "repositories": len(repos), "installed": installed}},
    }


async def _check_esphome(ctx: HaOpsContext) -> dict[str, Any]:
    """Probe the ESPHome node inventory and the builder container.

    Reports ``skip`` when there is no `esphome/` directory — plenty of
    installs have no ESPHome nodes, and that must not block ``all_pass``.
    Node parsing is filesystem-only, so it is checked even when the Docker
    socket (needed for build artifacts) is unavailable; a missing socket is
    reported as a partial, since half the tool still works.
    """
    from pathlib import Path as _Path

    from ha_ops_mcp.tools.esphome import _find_builder, _node_configs

    tools_affected = ["haops_esphome_status", "haops_esphome_build"]
    node_dir = _Path(ctx.config.filesystem.config_root) / "esphome"

    if not node_dir.is_dir():
        return {
            "status": "skip",
            "tools_affected": tools_affected,
            "reason": f"No {node_dir} directory — no ESPHome nodes on this instance.",
            "tests": {},
        }

    checks: dict[str, Any] = {}
    try:
        nodes = _node_configs(ctx)
        checks["node_configs"] = {
            "ok": True,
            "count": len(nodes),
            "unparseable": [n["file"] for n in nodes if n.get("error")],
        }
    except Exception as e:
        checks["node_configs"] = {"ok": False, "error": str(e)[:200]}

    container, err = await _find_builder(ctx)
    checks["builder"] = (
        {"ok": True, "container": container}
        if container
        else {
            "ok": False,
            "error": (err or "")[:300],
            "note": (
                "Node inventory and HA mapping still work; build artifacts and "
                "haops_esphome_build do not."
            ),
        }
    )

    all_ok = all(c.get("ok") for c in checks.values())
    return {
        "status": "pass" if all_ok else "partial",
        "tools_affected": tools_affected,
        "tests": checks,
    }


async def _check_refs(ctx: HaOpsContext) -> dict[str, Any]:
    """Build the reference index and confirm the ref tools work.

    The index draws from registries + YAML + dashboards that earlier groups
    already cover; this check just confirms the graph assembles without
    crashing and the ref-tool surface is alive.
    """
    from ha_ops_mcp.refindex import RefIndex

    tools_affected = ["haops_references", "haops_refactor_check"]

    checks: dict[str, Any] = {}
    try:
        ctx.request_index = None  # force fresh build
        index = RefIndex()
        await index.build(ctx)
        stats = index.stats()
        checks["index_build"] = {
            "ok": True,
            "total_nodes": stats.get("_total_nodes", 0),
            "total_edges": stats.get("_total_edges", 0),
        }
    except Exception as e:
        return {
            "status": "fail",
            "tools_affected": tools_affected,
            "tests": {"index_build": {"ok": False, "error": str(e)[:200]}},
        }

    all_ok = all(c.get("ok") for c in checks.values())
    return {
        "status": "pass" if all_ok else "fail",
        "tools_affected": tools_affected,
        "tests": checks,
    }


async def _check_config_flow(ctx: HaOpsContext) -> dict[str, Any]:
    """Check both halves of the flow API the haops_integration_flow_* tools use.

    The creation route is probed with a handler that cannot exist. HA answers
    ``404 Invalid handler specified`` before touching any integration, so the
    POST route is proven alive without a flow ever being created — the same
    trick ``_probe_zha_ws`` plays with an all-zero IEEE. Actually starting a
    real flow would park pending state in the user's HA, which a read-only
    health check must never do.

    The pending-flow listing is probed separately because it lives on the
    WebSocket API, not REST. (v0.64.0 probed ``GET`` on the REST index and
    reported a false failure: that endpoint is POST-only and answers 405.)

    Both failing means config-entry creation is broken — exactly the silent
    breakage this group exists to surface after an HA upgrade.
    """
    from ha_ops_mcp.connections.rest import RestClientError
    from ha_ops_mcp.tools.config_entry import (
        _FLOW_BASE,
        _FLOW_PROGRESS_WS,
        _PROBE_HANDLER,
    )

    tools_affected = [
        "haops_integration_flow_start",
        "haops_integration_flow_step",
        "haops_integration_flow_abort",
    ]
    checks: dict[str, Any] = {}

    # ── creation route (REST POST) ──
    try:
        await ctx.rest.post(_FLOW_BASE, {"handler": _PROBE_HANDLER})
    except RestClientError as e:
        # 404 = route alive, handler rejected. That is the pass condition.
        if e.status == 404:
            checks["flow_create_route"] = {
                "ok": True,
                "endpoint": f"POST {_FLOW_BASE}",
                "probe": "rejected_bogus_handler",
            }
        else:
            checks["flow_create_route"] = {
                "ok": False,
                "endpoint": f"POST {_FLOW_BASE}",
                "error": str(e)[:200],
                "impact": "Config entries cannot be created over MCP.",
            }
    except Exception as e:
        checks["flow_create_route"] = {
            "ok": False,
            "endpoint": f"POST {_FLOW_BASE}",
            "error": str(e)[:200],
            "impact": "Config entries cannot be created over MCP.",
        }
    else:
        # A nonexistent handler must never be accepted. If it is, HA changed
        # its validation and the probe is no longer trustworthy.
        checks["flow_create_route"] = {
            "ok": False,
            "endpoint": f"POST {_FLOW_BASE}",
            "error": (
                f"HA accepted the bogus handler '{_PROBE_HANDLER}' — flow "
                "validation changed; a stray flow may now be pending."
            ),
        }

    # ── pending-flow listing (WS) ──
    try:
        flows = await ctx.ws.send_command(_FLOW_PROGRESS_WS)
        checks["flow_progress"] = {
            # Answering at all is the signal — zero pending flows is normal.
            "ok": isinstance(flows, list),
            "command": _FLOW_PROGRESS_WS,
            "pending_flows": len(flows) if isinstance(flows, list) else 0,
        }
        if not isinstance(flows, list):
            checks["flow_progress"]["error"] = (
                f"Expected a list of pending flows, got {type(flows).__name__}"
            )
    except Exception as e:
        checks["flow_progress"] = {
            "ok": False,
            "command": _FLOW_PROGRESS_WS,
            "error": str(e)[:200],
            "impact": (
                "flow_start cannot warn about duplicate pending flows. "
                "Creation itself still works."
            ),
        }

    # The creation route is what the group is really about; losing only the
    # progress listing costs a warning, not a capability.
    if all(c.get("ok") for c in checks.values()):
        status = "pass"
    elif checks["flow_create_route"].get("ok"):
        status = "partial"
    else:
        status = "fail"
    return {
        "status": status,
        "tools_affected": tools_affected,
        "tests": checks,
    }


@registry.tool(
    name="haops_tools_check",
    description=(
        "Passive integration test — validate each tool group works against "
        "your real HA instance. No mutations. Useful after HA upgrades or "
        "when developing/testing ha-ops-mcp. "
        "Tests each group with real READ-ONLY operations and reports which "
        "haops_* tools are functional. "
        "Groups tested: REST API, WebSocket, Database, Filesystem, "
        "Registries, Config flow, Supervisor API, Shell execution, Docker, "
        "ESPHome, References, Debugger, Helpers, Marketplace, Zigbee, UI, Users. "
        "Read-only, no parameters. For configuration/connectivity issues, "
        "use haops_self_check instead."
    ),
)
async def haops_tools_check(ctx: HaOpsContext) -> dict[str, Any]:
    results: dict[str, Any] = {}

    results["rest_api"] = await _check_rest_api(ctx)
    results["websocket"] = await _check_websocket(ctx)
    results["database"] = await _check_database(ctx)
    results["filesystem"] = await _check_filesystem(ctx)
    results["registries"] = await _check_registries(ctx)
    results["config_flow"] = await _check_config_flow(ctx)
    results["supervisor"] = await _check_supervisor(ctx)
    results["shell"] = await _check_shell(ctx)
    results["docker"] = await _check_docker(ctx)
    results["esphome"] = await _check_esphome(ctx)
    results["refs"] = await _check_refs(ctx)
    results["debugger"] = await _check_debugger(ctx)
    results["helpers"] = await _check_helpers(ctx)
    results["marketplace"] = await _check_marketplace(ctx)
    results["zigbee"] = await _check_zigbee(ctx)
    results["ui"] = await _check_ui(ctx)
    results["user"] = await _check_user(ctx)

    # Summary
    statuses = [r.get("status") for r in results.values()]
    pass_count = sum(1 for s in statuses if s == "pass")
    fail_count = sum(1 for s in statuses if s == "fail")
    partial_count = sum(1 for s in statuses if s == "partial")
    skip_count = sum(1 for s in statuses if s == "skip")

    if fail_count == 0 and partial_count == 0:
        overall = "all_pass"
    elif fail_count == 0:
        overall = "pass_with_degradation"
    elif pass_count > 0:
        overall = "partial_failure"
    else:
        overall = "all_fail"

    # Collect broken tools
    broken_tools: list[str] = []
    for group in results.values():
        if group.get("status") in ("fail", "partial"):
            broken_tools.extend(group.get("tools_affected", []))

    # Compatibility window — added after the status tally so it can't be
    # mistaken for a check group by the loops above.
    live_ha = results.get("rest_api", {}).get("tests", {}).get(
        "api_config", {}
    ).get("ha_version")
    results["summary"] = {
        "overall": overall,
        "groups_passing": pass_count,
        "groups_failing": fail_count,
        "groups_partial": partial_count,
        "groups_skipped": skip_count,
        "broken_tools": broken_tools,
        "compatibility": compat_info(live_ha),
    }

    return results
