"""DatabaseManager — 스키마 초기화 및 CRUD 기본 동작 검증"""

import pytest
from database.db_manager import DatabaseManager


EXPECTED_TABLES = {"samples", "orders", "production_jobs"}


class TestSchemaInitialization:

    def test_required_tables_are_created(self, db):
        rows = db.query("SELECT name FROM sqlite_master WHERE type='table'")
        tables = {r["name"] for r in rows}
        assert EXPECTED_TABLES.issubset(tables)

    def test_samples_columns(self, db):
        rows = db.query("PRAGMA table_info(samples)")
        cols = {r["name"] for r in rows}
        assert {"sample_id", "name", "avg_production_time", "yield_rate", "stock",
                "description", "created_at", "updated_at"}.issubset(cols)

    def test_orders_columns(self, db):
        rows = db.query("PRAGMA table_info(orders)")
        cols = {r["name"] for r in rows}
        assert {"order_id", "customer_name", "sample_id", "quantity",
                "status", "created_at", "updated_at"}.issubset(cols)

    def test_production_jobs_columns(self, db):
        rows = db.query("PRAGMA table_info(production_jobs)")
        cols = {r["name"] for r in rows}
        assert {"job_id", "order_id", "sample_id", "planned_quantity",
                "actual_quantity", "total_time_min", "status",
                "queue_order", "notes"}.issubset(cols)

    def test_recreate_clears_all_data(self, db):
        db.execute("INSERT INTO samples (name, avg_production_time, yield_rate) VALUES (?,?,?)",
                   ("TEST", 10.0, 0.9))
        db.recreate()
        count = db.query_one("SELECT COUNT(*) AS c FROM samples")["c"]
        assert count == 0

    def test_foreign_key_constraint_is_enforced(self, db):
        with pytest.raises(Exception):
            db.execute(
                "INSERT INTO orders (customer_name, sample_id, quantity) VALUES (?,?,?)",
                ("고객A", 9999, 10),
            )


class TestSingleton:

    def test_get_instance_returns_same_object(self, tmp_path):
        DatabaseManager.reset_instance()
        path = str(tmp_path / "singleton.db")
        a = DatabaseManager.get_instance(path)
        b = DatabaseManager.get_instance(path)
        assert a is b
        DatabaseManager.reset_instance()

    def test_reset_allows_new_instance(self, tmp_path):
        DatabaseManager.reset_instance()
        path = str(tmp_path / "reset.db")
        a = DatabaseManager.get_instance(path)
        DatabaseManager.reset_instance()
        b = DatabaseManager.get_instance(path)
        assert a is not b
        DatabaseManager.reset_instance()


class TestQueryHelpers:

    def test_execute_returns_lastrowid(self, db):
        rowid = db.execute(
            "INSERT INTO samples (name, avg_production_time, yield_rate) VALUES (?,?,?)",
            ("CHIP-X", 60.0, 0.85),
        )
        assert rowid == 1

    def test_query_returns_all_rows(self, db):
        for i in range(3):
            db.execute(
                "INSERT INTO samples (name, avg_production_time, yield_rate) VALUES (?,?,?)",
                (f"CHIP-{i}", 60.0, 0.85),
            )
        rows = db.query("SELECT * FROM samples")
        assert len(rows) == 3

    def test_query_one_returns_none_when_empty(self, db):
        row = db.query_one("SELECT * FROM samples WHERE sample_id = 9999")
        assert row is None
