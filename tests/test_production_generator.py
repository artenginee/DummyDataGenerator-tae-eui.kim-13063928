"""ProductionGenerator — 생산 큐 더미 데이터 생성 및 DB 삽입 검증"""

import math
import pytest
from generators.production_generator import ProductionGenerator
from generators.sample_generator import SampleGenerator
from generators.order_generator import OrderGenerator
from models.production import ProductionJob
from models.enums import JobStatus, OrderStatus


def _insert_order(db, sample_id: int, quantity: int, status: str) -> int:
    return db.execute(
        "INSERT INTO orders (customer_name, sample_id, quantity, status) VALUES (?,?,?,?)",
        ("테스트고객", sample_id, quantity, status),
    )


def _insert_sample(db, name="TEST-CHIP", avg_time=100.0, yield_rate=0.85, stock=50) -> int:
    return db.execute(
        "INSERT INTO samples (name, avg_production_time, yield_rate, stock) VALUES (?,?,?,?)",
        (name, avg_time, yield_rate, stock),
    )


class TestGenerate:

    def test_returns_empty_when_no_producing_orders(self, db):
        sample_id = _insert_sample(db)
        _insert_order(db, sample_id, 10, "CONFIRMED")
        _insert_order(db, sample_id, 10, "RESERVED")
        jobs = ProductionGenerator(db).generate()
        assert jobs == []

    def test_generates_job_only_for_producing_orders(self, db):
        sample_id = _insert_sample(db)
        _insert_order(db, sample_id, 100, "PRODUCING")
        _insert_order(db, sample_id, 100, "CONFIRMED")
        jobs = ProductionGenerator(db).generate()
        assert len(jobs) == 1

    def test_generates_one_job_per_producing_order(self, db):
        sample_id = _insert_sample(db)
        for _ in range(3):
            _insert_order(db, sample_id, 100, "PRODUCING")
        jobs = ProductionGenerator(db).generate()
        assert len(jobs) == 3

    def test_skips_orders_that_already_have_jobs(self, db):
        sample_id = _insert_sample(db)
        order_id = _insert_order(db, sample_id, 100, "PRODUCING")
        # 이미 job이 있는 주문 수동 삽입
        db.execute(
            "INSERT INTO production_jobs (order_id, sample_id, planned_quantity, total_time_min) "
            "VALUES (?,?,?,?)",
            (order_id, sample_id, 10, 1000.0),
        )
        jobs = ProductionGenerator(db).generate()
        assert jobs == []

    def test_returns_productionjob_instances(self, db):
        sample_id = _insert_sample(db)
        _insert_order(db, sample_id, 100, "PRODUCING")
        jobs = ProductionGenerator(db).generate()
        for j in jobs:
            assert isinstance(j, ProductionJob)

    def test_planned_quantity_formula(self, db):
        """planned_qty = ceil(부족분 / (yield_rate * 0.9))"""
        yield_rate = 0.80
        stock = 30
        quantity = 100
        shortage = quantity - stock  # 70
        expected = math.ceil(shortage / (yield_rate * 0.9))

        sample_id = _insert_sample(db, yield_rate=yield_rate, stock=stock)
        _insert_order(db, sample_id, quantity, "PRODUCING")

        jobs = ProductionGenerator(db).generate()
        assert len(jobs) == 1
        assert jobs[0].planned_quantity == expected

    def test_total_time_min_formula(self, db):
        """total_time_min = avg_production_time * planned_quantity"""
        avg_time = 120.0
        yield_rate = 0.90
        stock = 0
        quantity = 50
        shortage = quantity - stock
        planned_qty = math.ceil(shortage / (yield_rate * 0.9))
        expected_time = avg_time * planned_qty

        sample_id = _insert_sample(db, avg_time=avg_time, yield_rate=yield_rate, stock=stock)
        _insert_order(db, sample_id, quantity, "PRODUCING")

        jobs = ProductionGenerator(db).generate()
        assert jobs[0].total_time_min == pytest.approx(expected_time)

    def test_first_job_is_in_progress(self, db):
        sample_id = _insert_sample(db)
        for _ in range(3):
            _insert_order(db, sample_id, 100, "PRODUCING")
        jobs = ProductionGenerator(db).generate()
        sorted_jobs = sorted(jobs, key=lambda j: j.queue_order)
        assert sorted_jobs[0].status == JobStatus.IN_PROGRESS

    def test_remaining_jobs_are_waiting(self, db):
        sample_id = _insert_sample(db)
        for _ in range(4):
            _insert_order(db, sample_id, 100, "PRODUCING")
        jobs = ProductionGenerator(db).generate()
        sorted_jobs = sorted(jobs, key=lambda j: j.queue_order)
        for job in sorted_jobs[1:]:
            assert job.status == JobStatus.WAITING

    def test_queue_order_is_sequential(self, db):
        sample_id = _insert_sample(db)
        for _ in range(4):
            _insert_order(db, sample_id, 100, "PRODUCING")
        jobs = ProductionGenerator(db).generate()
        orders = sorted(j.queue_order for j in jobs)
        assert orders == list(range(orders[0], orders[0] + len(jobs)))

    def test_queue_order_continues_from_existing_max(self, db):
        """기존 큐에 이어서 queue_order가 부여된다."""
        sample_id = _insert_sample(db)
        # 이미 queue_order=5인 job 수동 삽입
        order_id_a = _insert_order(db, sample_id, 50, "CONFIRMED")
        db.execute(
            "INSERT INTO production_jobs (order_id, sample_id, planned_quantity, total_time_min, queue_order) "
            "VALUES (?,?,?,?,?)",
            (order_id_a, sample_id, 10, 1000.0, 5),
        )
        order_id_b = _insert_order(db, sample_id, 100, "PRODUCING")
        jobs = ProductionGenerator(db).generate()
        assert len(jobs) == 1
        assert jobs[0].queue_order == 6

    def test_surplus_stock_shortage_is_handled(self, db):
        """재고가 이미 충분한 PRODUCING 주문도 양수 planned_quantity를 가진다."""
        sample_id = _insert_sample(db, stock=500)
        _insert_order(db, sample_id, 10, "PRODUCING")  # quantity < stock
        jobs = ProductionGenerator(db).generate()
        assert len(jobs) == 1
        assert jobs[0].planned_quantity > 0


class TestSave:

    def test_save_inserts_correct_count(self, db):
        sample_id = _insert_sample(db)
        for _ in range(3):
            _insert_order(db, sample_id, 100, "PRODUCING")
        gen = ProductionGenerator(db)
        jobs = gen.generate()
        saved = gen.save(jobs)
        assert saved == 3

    def test_saved_rows_exist_in_db(self, db):
        sample_id = _insert_sample(db)
        for _ in range(3):
            _insert_order(db, sample_id, 100, "PRODUCING")
        gen = ProductionGenerator(db)
        gen.save(gen.generate())
        count = db.query_one("SELECT COUNT(*) AS c FROM production_jobs")["c"]
        assert count == 3

    def test_saved_status_values_are_stored_correctly(self, db):
        sample_id = _insert_sample(db)
        for _ in range(3):
            _insert_order(db, sample_id, 100, "PRODUCING")
        gen = ProductionGenerator(db)
        gen.save(gen.generate())
        rows = db.query("SELECT status FROM production_jobs ORDER BY queue_order")
        statuses = [r["status"] for r in rows]
        assert statuses[0] == JobStatus.IN_PROGRESS.value
        for s in statuses[1:]:
            assert s == JobStatus.WAITING.value

    def test_saved_planned_quantity_matches_formula(self, db):
        yield_rate = 0.75
        stock = 20
        quantity = 120
        shortage = quantity - stock
        expected = math.ceil(shortage / (yield_rate * 0.9))

        sample_id = _insert_sample(db, yield_rate=yield_rate, stock=stock)
        _insert_order(db, sample_id, quantity, "PRODUCING")
        gen = ProductionGenerator(db)
        gen.save(gen.generate())

        row = db.query_one("SELECT planned_quantity FROM production_jobs")
        assert row["planned_quantity"] == expected


class TestGenerateAndSave:

    def test_generate_and_save_end_to_end(self, db):
        sample_id = _insert_sample(db)
        for _ in range(4):
            _insert_order(db, sample_id, 100, "PRODUCING")

        saved = ProductionGenerator(db).generate_and_save()

        assert saved == 4
        count = db.query_one("SELECT COUNT(*) AS c FROM production_jobs")["c"]
        assert count == 4

    def test_generate_and_save_idempotent_on_second_call(self, db):
        """같은 PRODUCING 주문에 두 번 호출해도 중복 삽입되지 않는다."""
        sample_id = _insert_sample(db)
        for _ in range(3):
            _insert_order(db, sample_id, 100, "PRODUCING")

        gen = ProductionGenerator(db)
        gen.generate_and_save()
        second = gen.generate_and_save()

        assert second == 0
        count = db.query_one("SELECT COUNT(*) AS c FROM production_jobs")["c"]
        assert count == 3


class TestClear:

    def test_clear_removes_all_production_jobs(self, db):
        sample_id = _insert_sample(db)
        for _ in range(3):
            _insert_order(db, sample_id, 100, "PRODUCING")
        gen = ProductionGenerator(db)
        gen.generate_and_save()
        gen.clear()
        count = db.query_one("SELECT COUNT(*) AS c FROM production_jobs")["c"]
        assert count == 0

    def test_clear_does_not_remove_orders(self, db):
        sample_id = _insert_sample(db)
        for _ in range(3):
            _insert_order(db, sample_id, 100, "PRODUCING")
        gen = ProductionGenerator(db)
        gen.generate_and_save()
        gen.clear()
        count = db.query_one("SELECT COUNT(*) AS c FROM orders")["c"]
        assert count == 3
