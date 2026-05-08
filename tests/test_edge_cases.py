"""미커버 경로 보완 — execute_many, save() 예외 경로"""

import pytest
from database.db_manager import DatabaseManager
from generators.order_generator import OrderGenerator
from generators.production_generator import ProductionGenerator
from models.order import Order
from models.production import ProductionJob
from models.enums import OrderStatus, JobStatus


# ──────────────────────────────────────────
# DatabaseManager.execute_many
# ──────────────────────────────────────────

class TestExecuteMany:

    def test_inserts_multiple_rows(self, db):
        rows = [
            ("CHIP-A", 60.0, 0.9),
            ("CHIP-B", 90.0, 0.85),
            ("CHIP-C", 120.0, 0.8),
        ]
        count = db.execute_many(
            "INSERT INTO samples (name, avg_production_time, yield_rate) VALUES (?,?,?)",
            rows,
        )
        assert count == 3
        assert db.query_one("SELECT COUNT(*) AS c FROM samples")["c"] == 3

    def test_returns_zero_for_empty_list(self, db):
        count = db.execute_many(
            "INSERT INTO samples (name, avg_production_time, yield_rate) VALUES (?,?,?)",
            [],
        )
        assert count == 0

    def test_rollback_on_constraint_violation(self, db):
        db.execute("INSERT INTO samples (name, avg_production_time, yield_rate) VALUES (?,?,?)",
                   ("DUP-CHIP", 60.0, 0.9))
        # UNIQUE 제약 위반 → 전체 롤백
        with pytest.raises(Exception):
            db.execute_many(
                "INSERT INTO samples (name, avg_production_time, yield_rate) VALUES (?,?,?)",
                [("NEW-CHIP", 30.0, 0.95), ("DUP-CHIP", 60.0, 0.9)],
            )
        # 롤백됐으므로 NEW-CHIP도 삽입되지 않음
        count = db.query_one("SELECT COUNT(*) AS c FROM samples")["c"]
        assert count == 1


# ──────────────────────────────────────────
# OrderGenerator.save — 예외 경로
# ──────────────────────────────────────────

class TestOrderGeneratorSaveException:

    def test_invalid_sample_id_is_skipped_and_returns_zero(self, db, capsys):
        """존재하지 않는 sample_id를 가진 주문은 저장 실패하고 경고를 출력한다."""
        bad_order = Order(
            customer_name="테스트",
            sample_id=9999,   # FK 위반
            quantity=10,
            status=OrderStatus.RESERVED,
        )
        saved = OrderGenerator(db).save([bad_order])
        assert saved == 0
        captured = capsys.readouterr()
        assert "경고" in captured.out

    def test_partial_save_skips_failed_rows(self, db):
        """일부 주문만 유효할 때 유효한 것만 저장된다."""
        sample_id = db.execute(
            "INSERT INTO samples (name, avg_production_time, yield_rate) VALUES (?,?,?)",
            ("CHIP-VALID", 60.0, 0.9),
        )
        good = Order(customer_name="정상고객", sample_id=sample_id,
                     quantity=10, status=OrderStatus.RESERVED)
        bad = Order(customer_name="오류고객", sample_id=9999,
                    quantity=10, status=OrderStatus.RESERVED)

        saved = OrderGenerator(db).save([good, bad])
        assert saved == 1
        count = db.query_one("SELECT COUNT(*) AS c FROM orders")["c"]
        assert count == 1


# ──────────────────────────────────────────
# ProductionGenerator.save — 예외 경로
# ──────────────────────────────────────────

class TestProductionGeneratorSaveException:

    def test_invalid_order_id_is_skipped_and_returns_zero(self, db, capsys):
        """존재하지 않는 order_id를 가진 job은 저장 실패하고 경고를 출력한다."""
        sample_id = db.execute(
            "INSERT INTO samples (name, avg_production_time, yield_rate) VALUES (?,?,?)",
            ("CHIP-X", 60.0, 0.9),
        )
        bad_job = ProductionJob(
            order_id=9999,    # FK 위반
            sample_id=sample_id,
            planned_quantity=10,
            total_time_min=600.0,
        )
        saved = ProductionGenerator(db).save([bad_job])
        assert saved == 0
        captured = capsys.readouterr()
        assert "경고" in captured.out

    def test_partial_save_skips_failed_jobs(self, db):
        """일부 job만 유효할 때 유효한 것만 저장된다."""
        sample_id = db.execute(
            "INSERT INTO samples (name, avg_production_time, yield_rate) VALUES (?,?,?)",
            ("CHIP-Y", 60.0, 0.9),
        )
        order_id = db.execute(
            "INSERT INTO orders (customer_name, sample_id, quantity, status) VALUES (?,?,?,?)",
            ("고객", sample_id, 100, "PRODUCING"),
        )
        good_job = ProductionJob(
            order_id=order_id, sample_id=sample_id,
            planned_quantity=50, total_time_min=3000.0,
            status=JobStatus.IN_PROGRESS, queue_order=1,
        )
        bad_job = ProductionJob(
            order_id=9999, sample_id=sample_id,
            planned_quantity=50, total_time_min=3000.0,
            status=JobStatus.WAITING, queue_order=2,
        )
        saved = ProductionGenerator(db).save([good_job, bad_job])
        assert saved == 1
        count = db.query_one("SELECT COUNT(*) AS c FROM production_jobs")["c"]
        assert count == 1
