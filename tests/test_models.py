"""Models — to_dict / from_row 직렬화 검증 (POC merge 인터페이스)"""

from datetime import datetime
import pytest
from models.sample import Sample
from models.order import Order
from models.production import ProductionJob
from models.enums import OrderStatus, JobStatus


_NOW = datetime(2026, 5, 8, 12, 0, 0)


# ──────────────────────────────────────────
# Sample
# ──────────────────────────────────────────

class TestSampleToDict:

    def test_all_keys_present(self):
        s = Sample(name="CHIP-X", avg_production_time=60.0, yield_rate=0.9)
        d = s.to_dict()
        assert set(d) == {"sample_id", "name", "avg_production_time",
                          "yield_rate", "stock", "description",
                          "created_at", "updated_at"}

    def test_values_match_fields(self):
        s = Sample(name="CHIP-X", avg_production_time=60.0, yield_rate=0.9,
                   stock=100, description="테스트", sample_id=7,
                   created_at=_NOW, updated_at=_NOW)
        d = s.to_dict()
        assert d["sample_id"] == 7
        assert d["name"] == "CHIP-X"
        assert d["avg_production_time"] == 60.0
        assert d["yield_rate"] == 0.9
        assert d["stock"] == 100
        assert d["description"] == "테스트"

    def test_datetime_serialized_as_isoformat(self):
        s = Sample(name="CHIP-X", avg_production_time=60.0, yield_rate=0.9,
                   created_at=_NOW, updated_at=_NOW)
        d = s.to_dict()
        assert d["created_at"] == _NOW.isoformat()
        assert d["updated_at"] == _NOW.isoformat()

    def test_none_datetime_serialized_as_none(self):
        s = Sample(name="CHIP-X", avg_production_time=60.0, yield_rate=0.9)
        d = s.to_dict()
        assert d["created_at"] is None
        assert d["updated_at"] is None


class TestSampleFromRow:

    def _row(self, **kwargs):
        base = {
            "sample_id": 3,
            "name": "CHIP-Y",
            "avg_production_time": 90.0,
            "yield_rate": 0.85,
            "stock": 50,
            "description": "설명",
            "created_at": _NOW.isoformat(),
            "updated_at": _NOW.isoformat(),
        }
        base.update(kwargs)
        return base

    def test_fields_are_restored(self):
        s = Sample.from_row(self._row())
        assert s.sample_id == 3
        assert s.name == "CHIP-Y"
        assert s.avg_production_time == 90.0
        assert s.yield_rate == 0.85
        assert s.stock == 50
        assert s.description == "설명"

    def test_datetime_is_parsed(self):
        s = Sample.from_row(self._row())
        assert s.created_at == _NOW
        assert s.updated_at == _NOW

    def test_none_datetime_stays_none(self):
        s = Sample.from_row(self._row(created_at=None, updated_at=None))
        assert s.created_at is None
        assert s.updated_at is None

    def test_roundtrip_to_dict_and_from_row(self):
        original = Sample(name="CHIP-Z", avg_production_time=45.0, yield_rate=0.92,
                          stock=200, description="왕복", sample_id=9,
                          created_at=_NOW, updated_at=_NOW)
        restored = Sample.from_row(original.to_dict())
        assert restored.name == original.name
        assert restored.avg_production_time == original.avg_production_time
        assert restored.yield_rate == original.yield_rate
        assert restored.stock == original.stock
        assert restored.sample_id == original.sample_id
        assert restored.created_at == original.created_at


# ──────────────────────────────────────────
# Order
# ──────────────────────────────────────────

class TestOrderToDict:

    def test_all_keys_present(self):
        o = Order(customer_name="삼성", sample_id=1, quantity=50)
        d = o.to_dict()
        assert set(d) == {"order_id", "customer_name", "sample_id",
                          "quantity", "status", "created_at", "updated_at"}

    def test_status_is_string_value(self):
        o = Order(customer_name="삼성", sample_id=1, quantity=50,
                  status=OrderStatus.PRODUCING)
        d = o.to_dict()
        assert d["status"] == "PRODUCING"
        assert isinstance(d["status"], str)

    def test_datetime_serialized_as_isoformat(self):
        o = Order(customer_name="삼성", sample_id=1, quantity=50,
                  created_at=_NOW, updated_at=_NOW)
        d = o.to_dict()
        assert d["created_at"] == _NOW.isoformat()

    def test_none_datetime_serialized_as_none(self):
        o = Order(customer_name="삼성", sample_id=1, quantity=50)
        d = o.to_dict()
        assert d["created_at"] is None

    def test_sample_name_not_included(self):
        """sample_name은 조인 필드라 to_dict에 포함되지 않는다."""
        o = Order(customer_name="삼성", sample_id=1, quantity=50,
                  sample_name="CHIP-X")
        assert "sample_name" not in o.to_dict()


class TestOrderFromRow:

    def _row(self, **kwargs):
        base = {
            "order_id": 5,
            "customer_name": "LG전자",
            "sample_id": 2,
            "quantity": 100,
            "status": "CONFIRMED",
            "created_at": _NOW.isoformat(),
            "updated_at": _NOW.isoformat(),
            "sample_name": "CHIP-A",
        }
        base.update(kwargs)
        return base

    def test_fields_are_restored(self):
        o = Order.from_row(self._row())
        assert o.order_id == 5
        assert o.customer_name == "LG전자"
        assert o.sample_id == 2
        assert o.quantity == 100
        assert o.status == OrderStatus.CONFIRMED

    def test_status_is_enum(self):
        o = Order.from_row(self._row())
        assert isinstance(o.status, OrderStatus)

    def test_sample_name_join_field_is_loaded(self):
        o = Order.from_row(self._row())
        assert o.sample_name == "CHIP-A"

    def test_missing_sample_name_defaults_to_none(self):
        row = self._row()
        del row["sample_name"]
        o = Order.from_row(row)
        assert o.sample_name is None

    def test_roundtrip(self):
        original = Order(customer_name="현대", sample_id=3, quantity=77,
                         status=OrderStatus.RESERVED, order_id=11,
                         created_at=_NOW, updated_at=_NOW)
        restored = Order.from_row(original.to_dict())
        assert restored.customer_name == original.customer_name
        assert restored.sample_id == original.sample_id
        assert restored.quantity == original.quantity
        assert restored.status == original.status
        assert restored.order_id == original.order_id


# ──────────────────────────────────────────
# ProductionJob
# ──────────────────────────────────────────

class TestProductionJobToDict:

    def test_all_keys_present(self):
        j = ProductionJob(order_id=1, sample_id=2, planned_quantity=50,
                          total_time_min=5000.0)
        d = j.to_dict()
        assert set(d) == {"job_id", "order_id", "sample_id", "planned_quantity",
                          "actual_quantity", "total_time_min", "status",
                          "queue_order", "notes", "created_at", "updated_at"}

    def test_status_is_string_value(self):
        j = ProductionJob(order_id=1, sample_id=2, planned_quantity=50,
                          total_time_min=5000.0, status=JobStatus.IN_PROGRESS)
        assert j.to_dict()["status"] == "IN_PROGRESS"

    def test_datetime_serialized_as_isoformat(self):
        j = ProductionJob(order_id=1, sample_id=2, planned_quantity=50,
                          total_time_min=5000.0, created_at=_NOW, updated_at=_NOW)
        d = j.to_dict()
        assert d["created_at"] == _NOW.isoformat()

    def test_none_datetime_serialized_as_none(self):
        j = ProductionJob(order_id=1, sample_id=2, planned_quantity=50,
                          total_time_min=5000.0)
        d = j.to_dict()
        assert d["created_at"] is None

    def test_customer_and_sample_name_not_included(self):
        j = ProductionJob(order_id=1, sample_id=2, planned_quantity=50,
                          total_time_min=5000.0,
                          customer_name="삼성", sample_name="CHIP-X")
        d = j.to_dict()
        assert "customer_name" not in d
        assert "sample_name" not in d


class TestProductionJobFromRow:

    def _row(self, **kwargs):
        base = {
            "job_id": 10,
            "order_id": 3,
            "sample_id": 4,
            "planned_quantity": 120,
            "actual_quantity": 30,
            "total_time_min": 14400.0,
            "status": "IN_PROGRESS",
            "queue_order": 1,
            "notes": "부족분=100",
            "created_at": _NOW.isoformat(),
            "updated_at": _NOW.isoformat(),
            "customer_name": "SK하이닉스",
            "sample_name": "DRAM-DDR5",
        }
        base.update(kwargs)
        return base

    def test_fields_are_restored(self):
        j = ProductionJob.from_row(self._row())
        assert j.job_id == 10
        assert j.order_id == 3
        assert j.planned_quantity == 120
        assert j.actual_quantity == 30
        assert j.status == JobStatus.IN_PROGRESS
        assert j.queue_order == 1
        assert j.notes == "부족분=100"

    def test_status_is_enum(self):
        j = ProductionJob.from_row(self._row())
        assert isinstance(j.status, JobStatus)

    def test_join_fields_are_loaded(self):
        j = ProductionJob.from_row(self._row())
        assert j.customer_name == "SK하이닉스"
        assert j.sample_name == "DRAM-DDR5"

    def test_missing_join_fields_default_to_none(self):
        row = self._row()
        del row["customer_name"]
        del row["sample_name"]
        j = ProductionJob.from_row(row)
        assert j.customer_name is None
        assert j.sample_name is None

    def test_roundtrip(self):
        original = ProductionJob(
            order_id=7, sample_id=8, planned_quantity=200,
            total_time_min=20000.0, actual_quantity=50,
            status=JobStatus.WAITING, queue_order=3,
            notes="테스트", job_id=15, created_at=_NOW, updated_at=_NOW,
        )
        restored = ProductionJob.from_row(original.to_dict())
        assert restored.order_id == original.order_id
        assert restored.planned_quantity == original.planned_quantity
        assert restored.actual_quantity == original.actual_quantity
        assert restored.status == original.status
        assert restored.queue_order == original.queue_order
        assert restored.job_id == original.job_id
        assert restored.created_at == original.created_at
