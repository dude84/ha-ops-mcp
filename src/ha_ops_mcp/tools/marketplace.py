"""HA Marketplace (built-in HACS successor, HA 2026.12+): list and uninstall.

Reads .storage/marketplace.repositories (filesystem first); uninstall goes
through WS marketplace/repository/uninstall so the Marketplace removes the
files AND the dashboard resource itself and its own state stays consistent.
Deleting a Marketplace-installed card by hand leaves it marked installed.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING, Any

from ha_ops_mcp.server import registry

if TYPE_CHECKING:
    from ha_ops_mcp.server import HaOpsContext

_STORE = ".storage/marketplace.repositories"


def _load(ctx: HaOpsContext) -> dict[str, dict[str, Any]] | None:
    path = Path(ctx.config.filesystem.config_root) / _STORE
    try:
        data = json.loads(path.read_text()).get("data")
    except (FileNotFoundError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def _local_path(config_root: Path, repo: dict[str, Any]) -> Path | None:
    """Mirror marketplace/repositories/*.py localpath per category."""
    category = repo.get("category")
    if category == "integration" and repo.get("domain"):
        return config_root / "custom_components" / str(repo["domain"])
    if category == "plugin" and repo.get("directory"):
        return config_root / "www" / "community" / str(repo["directory"])
    if category == "theme":
        # HA's ThemeRepository.directory: stored directory, else the theme file's stem.
        # HACS-migrated themes often have neither; HA then leaves the files too.
        name = repo.get("directory") or str(repo.get("file_name") or "").removesuffix(
            ".yaml"
        )
        return config_root / "themes" / name if name else None
    if category == "template":
        # Templates share one folder; back the folder up whole.
        return config_root / "custom_templates"
    return None


def _summary(config_root: Path, rid: str, repo: dict[str, Any]) -> dict[str, Any]:
    lp = _local_path(config_root, repo)
    return {
        "repository_id": rid,
        "full_name": repo.get("full_name"),
        "category": repo.get("category"),
        "installed": bool(repo.get("installed")),
        "version_installed": repo.get("version_installed"),
        "last_version": repo.get("last_version"),
        "local_path": str(lp) if lp else None,
    }


def _resolve(
    repos: dict[str, dict[str, Any]], repository: str
) -> tuple[str, dict[str, Any]] | None:
    if repository in repos:
        return repository, repos[repository]
    wanted = repository.lower()
    for rid, repo in repos.items():
        if str(repo.get("full_name", "")).lower() == wanted:
            return rid, repo
    return None


@registry.tool(
    name="haops_marketplace_list",
    description=(
        "List repositories from HA's built-in Marketplace (HA 2026.12+, the "
        "HACS successor: custom cards, integrations, themes, templates). Use "
        "to find what a custom card/integration was installed by and its "
        "repository_id before haops_marketplace_uninstall, or to check "
        "installed vs latest versions. Read-only; reads "
        ".storage/marketplace.repositories. Parameters: query (string, "
        "optional — case-insensitive substring of full_name, e.g. "
        "'shutter-row'), installed_only (bool, default true — the catalog "
        "holds ~8000 repos). Returns {repositories: [{repository_id, "
        "full_name, category, installed, version_installed, last_version, "
        "local_path}], count}."
    ),
    params={
        "query": {"type": "string", "description": "Substring of owner/name"},
        "installed_only": {"type": "boolean", "default": True},
    },
)
async def haops_marketplace_list(
    ctx: HaOpsContext,
    query: str | None = None,
    installed_only: bool = True,
) -> dict[str, Any]:
    repos = _load(ctx)
    if repos is None:
        return {
            "error": f"{_STORE} not found or unreadable — Marketplace needs "
            "HA 2026.12+ and must have loaded once."
        }
    root = Path(ctx.config.filesystem.config_root)
    q = (query or "").lower()
    out = [
        _summary(root, rid, r)
        for rid, r in repos.items()
        if isinstance(r, dict)
        and (not installed_only or r.get("installed"))
        and q in str(r.get("full_name", "")).lower()
    ]
    out.sort(key=lambda r: str(r["full_name"]).lower())
    return {"repositories": out, "count": len(out)}


@registry.tool(
    name="haops_marketplace_uninstall",
    description=(
        "Uninstall a repository installed by HA's Marketplace (HA 2026.12+). "
        "The Marketplace deletes its files AND removes its dashboard "
        "resource. Use this instead of deleting www/community files by hand, "
        "which leaves the Marketplace thinking it is still installed. HA "
        "refuses an integration that still has config entries — remove those "
        "first. Two-phase: call without confirm to preview (resolved repo, "
        "files that go); call again with confirm=true + token. Before sending, "
        "the install folder is archived to backups/files/*.tar.gz (manual "
        "restore). Parameters: repository (string, required — repository_id "
        "from haops_marketplace_list, or 'owner/name'), confirm (bool), "
        "token (string). Mutating."
    ),
    params={
        "repository": {"type": "string", "description": "repository_id or owner/name"},
        "confirm": {"type": "boolean", "default": False},
        "token": {"type": "string"},
    },
)
async def haops_marketplace_uninstall(
    ctx: HaOpsContext,
    repository: str,
    confirm: bool = False,
    token: str | None = None,
) -> dict[str, Any]:
    from ha_ops_mcp.connections.websocket import WebSocketError

    root = Path(ctx.config.filesystem.config_root)

    if not confirm:
        repos = _load(ctx)
        if repos is None:
            return {"error": f"{_STORE} not found or unreadable"}
        hit = _resolve(repos, repository)
        if hit is None:
            return {"error": f"Repository '{repository}' not in the Marketplace"}
        rid, repo = hit
        if not repo.get("installed"):
            return {"error": f"{repo.get('full_name')} is not installed"}
        summary = _summary(root, rid, repo)
        lp = _local_path(root, repo)
        if lp is None:
            return {
                "error": "Cannot work out the install folder to back up "
                f"(category {repo.get('category')!r}); refusing.",
                "repository": summary,
            }
        tk = ctx.safety.create_token(
            action="marketplace_uninstall",
            details={"repository_id": rid, "local_path": str(lp),
                     "full_name": repo.get("full_name")},
        )
        files = sorted(p.name for p in lp.iterdir()) if lp.is_dir() else []
        return {
            "repository": summary,
            "files_removed": files,
            "token": tk.id,
            "message": "Review, then call again with confirm=true and this token.",
        }

    if token is None:
        return {"error": "confirm=true requires a token"}
    try:
        tk_data = ctx.safety.claim_token(token)
    except Exception as e:
        return {"error": str(e)}
    if tk_data.action != "marketplace_uninstall":
        return {"error": "Token was not issued by haops_marketplace_uninstall"}
    details = tk_data.details
    rid = details["repository_id"]
    lp = Path(details["local_path"])

    backup_path = None
    if lp.exists():
        entry = await ctx.backup.backup_tree(lp, operation="marketplace_uninstall")
        backup_path = entry.backup_path

    try:
        await ctx.ws.send_command("marketplace/repository/uninstall", repository=rid)
    except WebSocketError as e:
        await ctx.audit.log(
            tool="marketplace_uninstall", details=details, success=False,
            error=str(e), backup_path=backup_path, token_id=token,
        )
        return {"error": f"Uninstall failed: {e}", "backup_path": backup_path}

    await ctx.audit.log(
        tool="marketplace_uninstall", details=details,
        backup_path=backup_path, token_id=token, op_class="mutate",
    )
    return {
        "success": True,
        "full_name": details.get("full_name"),
        "backup_path": backup_path,
        "files_still_present": lp.exists() and lp.name != "custom_templates",
    }
