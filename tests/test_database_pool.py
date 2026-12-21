"""Engine pool settings per backend (create_backend)."""

from __future__ import annotations

from unittest.mock import patch

from ha_ops_mcp.connections import database


def _kwargs_for(url: str) -> dict:
    with patch.object(database, "create_async_engine") as cae:
        database.create_backend(url)
        return cae.call_args.kwargs


def test_mariadb_engine_pre_pings_and_recycles():
    """Idle MariaDB connections get dropped; the pool must detect that."""
    kw = _kwargs_for("mysql://u:p@db/ha")
    assert kw["pool_pre_ping"] is True
    assert kw["pool_recycle"] == 1800


def test_postgres_engine_pre_pings():
    kw = _kwargs_for("postgresql://u:p@db/ha")
    assert kw["pool_pre_ping"] is True


def test_sqlite_engine_has_no_pool_options():
    kw = _kwargs_for("sqlite:////config/home-assistant_v2.db")
    assert "pool_pre_ping" not in kw
