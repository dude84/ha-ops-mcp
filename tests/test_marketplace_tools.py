"""Tests for haops_marketplace_list / haops_marketplace_uninstall."""

from __future__ import annotations

import json
import tarfile
from pathlib import Path

import pytest

from ha_ops_mcp.connections.websocket import WebSocketError
from ha_ops_mcp.tools.marketplace import (
    haops_marketplace_list,
    haops_marketplace_uninstall,
)

REPOS = {
    "524783308": {
        "full_name": "berrywhite96/lovelace-shutter-row",
        "category": "plugin",
        "directory": "lovelace-shutter-row",
        "installed": True,
        "version_installed": "v0.3.6",
    },
    "268163975": {
        "full_name": "artem-sedykh/mini-climate-card",
        "category": "plugin",
        "directory": "mini-climate-card",
        "installed": True,
    },
    "879861835": {
        "full_name": "marcelhoogantink/enhanced-shutter-card",
        "category": "plugin",
        "installed": None,
    },
    "1": {"full_name": "x/odd", "category": "python_script", "installed": True},
    "2": {"full_name": "a/amoled", "category": "theme", "file_name": "amoled.yaml",
          "installed": True},
    "3": {"full_name": "a/migrated", "category": "theme", "installed": True},
}


def _seed(ctx) -> Path:
    root = Path(ctx.config.filesystem.config_root)
    (root / ".storage" / "marketplace.repositories").write_text(
        json.dumps({"version": 1, "minor_version": 1, "data": REPOS})
    )
    card = root / "www" / "community" / "lovelace-shutter-row"
    card.mkdir(parents=True)
    (card / "shutter-row.js").write_text("// card")
    return card


@pytest.mark.asyncio
async def test_list_installed_and_query(ctx):
    _seed(ctx)
    result = await haops_marketplace_list(ctx, query="SHUTTER")
    assert [r["repository_id"] for r in result["repositories"]] == ["524783308"]
    assert result["repositories"][0]["local_path"].endswith(
        "www/community/lovelace-shutter-row"
    )
    everything = await haops_marketplace_list(ctx, query="shutter", installed_only=False)
    assert everything["count"] == 2


@pytest.mark.asyncio
async def test_list_without_store_errors(ctx):
    assert "error" in await haops_marketplace_list(ctx)


@pytest.mark.asyncio
async def test_uninstall_two_phase_backs_up_then_sends(ctx, mock_ws):
    card = _seed(ctx)
    preview = await haops_marketplace_uninstall(
        ctx, repository="berrywhite96/lovelace-shutter-row"
    )
    assert preview["files_removed"] == ["shutter-row.js"]
    mock_ws.send_command.assert_not_called()

    result = await haops_marketplace_uninstall(
        ctx, repository="ignored", confirm=True, token=preview["token"]
    )
    assert result["success"] is True
    mock_ws.send_command.assert_called_once_with(
        "marketplace/repository/uninstall", repository="524783308"
    )
    with tarfile.open(result["backup_path"]) as tf:
        assert "lovelace-shutter-row/shutter-row.js" in tf.getnames()
    assert card.exists()  # mock WS deleted nothing
    assert result["files_still_present"] is True

    again = await haops_marketplace_uninstall(
        ctx, repository="x", confirm=True, token=preview["token"]
    )
    assert "error" in again  # token single-use


@pytest.mark.asyncio
async def test_uninstall_refuses_unknown_path_and_not_installed(ctx):
    root = _seed(ctx).parents[2]
    assert "refusing" in (await haops_marketplace_uninstall(ctx, repository="1"))["error"]
    # Theme without directory or file_name: HA itself can't find its folder either.
    assert "refusing" in (await haops_marketplace_uninstall(ctx, repository="3"))["error"]
    listed = {r["repository_id"]: r for r in
              (await haops_marketplace_list(ctx))["repositories"]}
    assert listed["2"]["local_path"] == str(root / "themes" / "amoled")
    assert "not installed" in (
        await haops_marketplace_uninstall(ctx, repository="879861835")
    )["error"]
    assert "not in the Marketplace" in (
        await haops_marketplace_uninstall(ctx, repository="nope/nope")
    )["error"]


@pytest.mark.asyncio
async def test_uninstall_rejects_foreign_token(ctx):
    _seed(ctx)
    tk = ctx.safety.create_token(action="config_apply", details={})
    result = await haops_marketplace_uninstall(
        ctx, repository="524783308", confirm=True, token=tk.id
    )
    assert "not issued" in result["error"]


@pytest.mark.asyncio
async def test_uninstall_ws_failure_is_audited_error(ctx, mock_ws):
    _seed(ctx)
    preview = await haops_marketplace_uninstall(ctx, repository="524783308")
    mock_ws.send_command.side_effect = WebSocketError("repository_not_installed")
    result = await haops_marketplace_uninstall(
        ctx, repository="524783308", confirm=True, token=preview["token"]
    )
    assert "Uninstall failed" in result["error"]
    assert result["backup_path"]
