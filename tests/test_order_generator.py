"""OrderGenerator — 주문 더미 데이터 생성 및 DB 삽입 검증"""

import pytest
from generators.order_generator import OrderGenerator, _STATUS_WEIGHTS
from models.order import Order
from models.enums import OrderStatus


class TestGenerate:

    def test_returns_requested_count(self, db_with_samples):
        orders = OrderGenerator(db_with_samples).generate(15)
        assert len(orders) == 15

    def test_raises_when_no_samples_exist(self, db):
        with pytest.raises(RuntimeError, match="시료 데이터가 없습니다"):
            OrderGenerator(db).generate(10)

    def test_all_statuses_are_valid(self, db_with_samples):
        valid = set(OrderStatus)
        orders = OrderGenerator(db_with_samples).generate(30)
        for o in orders:
            assert o.status in valid

    def test_all_five_statuses_appear_in_large_batch(self, db_with_samples):
        # 충분히 많은 수를 생성하면 5가지 상태가 모두 등장해야 함
        orders = OrderGenerator(db_with_samples).generate(100)
        statuses = {o.status for o in orders}
        assert statuses == set(OrderStatus)

    def test_quantity_is_positive(self, db_with_samples):
        orders = OrderGenerator(db_with_samples).generate(20)
        for o in orders:
            assert o.quantity > 0

    def test_sample_ids_reference_existing_samples(self, db_with_samples):
        existing_ids = {r["sample_id"] for r in db_with_samples.query("SELECT sample_id FROM samples")}
        orders = OrderGenerator(db_with_samples).generate(20)
        for o in orders:
            assert o.sample_id in existing_ids

    def test_customer_name_is_not_empty(self, db_with_samples):
        orders = OrderGenerator(db_with_samples).generate(10)
        for o in orders:
            assert o.customer_name.strip() != ""

    def test_returns_order_instances(self, db_with_samples):
        orders = OrderGenerator(db_with_samples).generate(5)
        for o in orders:
            assert isinstance(o, Order)

    def test_explicit_sample_ids_are_used(self, db_with_samples):
        sample_ids = [r["sample_id"] for r in db_with_samples.query("SELECT sample_id FROM samples LIMIT 2")]
        orders = OrderGenerator(db_with_samples).generate(20, sample_ids=sample_ids)
        for o in orders:
            assert o.sample_id in sample_ids


class TestSave:

    def test_save_inserts_correct_count(self, db_with_samples):
        gen = OrderGenerator(db_with_samples)
        orders = gen.generate(10)
        saved = gen.save(orders)
        assert saved == 10

    def test_saved_rows_exist_in_db(self, db_with_samples):
        gen = OrderGenerator(db_with_samples)
        gen.save(gen.generate(10))
        count = db_with_samples.query_one("SELECT COUNT(*) AS c FROM orders")["c"]
        assert count == 10

    def test_default_status_is_reserved_when_inserted(self, db_with_samples):
        """명시적 status 없이 삽입한 경우 DB 기본값 RESERVED가 들어간다."""
        sample_id = db_with_samples.query_one("SELECT sample_id FROM samples")["sample_id"]
        db_with_samples.execute(
            "INSERT INTO orders (customer_name, sample_id, quantity) VALUES (?,?,?)",
            ("테스트고객", sample_id, 50),
        )
        row = db_with_samples.query_one("SELECT status FROM orders ORDER BY order_id DESC")
        assert row["status"] == OrderStatus.RESERVED.value

    def test_saved_status_values_are_uppercase_strings(self, db_with_samples):
        gen = OrderGenerator(db_with_samples)
        gen.save(gen.generate(20))
        rows = db_with_samples.query("SELECT DISTINCT status FROM orders")
        for r in rows:
            assert r["status"] == r["status"].upper()


class TestGenerateAndSave:

    def test_generate_and_save_returns_saved_count(self, db_with_samples):
        saved = OrderGenerator(db_with_samples).generate_and_save(15)
        assert saved == 15

    def test_generate_and_save_persists_to_db(self, db_with_samples):
        OrderGenerator(db_with_samples).generate_and_save(15)
        count = db_with_samples.query_one("SELECT COUNT(*) AS c FROM orders")["c"]
        assert count == 15


class TestClear:

    def test_clear_removes_all_orders(self, db_with_orders):
        OrderGenerator(db_with_orders).clear()
        count = db_with_orders.query_one("SELECT COUNT(*) AS c FROM orders")["c"]
        assert count == 0

    def test_clear_also_removes_production_jobs(self, db_with_orders):
        from generators.production_generator import ProductionGenerator
        ProductionGenerator(db_with_orders).generate_and_save()
        OrderGenerator(db_with_orders).clear()
        count = db_with_orders.query_one("SELECT COUNT(*) AS c FROM production_jobs")["c"]
        assert count == 0
