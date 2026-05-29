from __future__ import annotations

from scripts.postgresql_common import DDL_PATH, source_tables
from scripts.simulator_common import ADAPTIVE_TABLES, ADP_TABLES


def test_postgresql_ddl_covers_source_tables():
    ddl = DDL_PATH.read_text(encoding="utf-8")

    assert "create schema if not exists adp_like" in ddl
    assert "create schema if not exists workday_adaptive_like" in ddl
    assert "create schema if not exists simulator_metadata" in ddl
    assert "payload jsonb not null" in ddl

    for table_name in ADP_TABLES + ADAPTIVE_TABLES:
        assert table_name in ddl


def test_postgresql_source_table_catalog_matches_contract():
    tables = source_tables()

    assert len(tables) == len(ADP_TABLES) + len(ADAPTIVE_TABLES)
    assert ("adp", "adp_like", "adp_workers") in tables
    assert ("workday_adaptive", "workday_adaptive_like", "adaptive_headcount_plan") in tables
