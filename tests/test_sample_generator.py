"""SampleGenerator — 시료 더미 데이터 생성 및 DB 삽입 검증"""

import pytest
from generators.sample_generator import SampleGenerator, _SAMPLE_PRESETS
from models.sample import Sample


class TestGenerate:

    def test_returns_requested_count(self, db):
        samples = SampleGenerator(db).generate(5)
        assert len(samples) == 5

    def test_cannot_exceed_preset_count(self, db):
        # 프리셋보다 많이 요청하면 프리셋 수만큼만 반환
        samples = SampleGenerator(db).generate(len(_SAMPLE_PRESETS) + 10)
        assert len(samples) == len(_SAMPLE_PRESETS)

    def test_single_sample(self, db):
        samples = SampleGenerator(db).generate(1)
        assert len(samples) == 1

    def test_yield_rate_in_valid_range(self, db):
        samples = SampleGenerator(db).generate(10)
        for s in samples:
            assert 0 < s.yield_rate <= 1.0, f"수율 범위 초과: {s.yield_rate}"

    def test_avg_production_time_is_positive(self, db):
        samples = SampleGenerator(db).generate(10)
        for s in samples:
            assert s.avg_production_time > 0, f"생산시간이 0 이하: {s.avg_production_time}"

    def test_stock_is_non_negative(self, db):
        samples = SampleGenerator(db).generate(10)
        for s in samples:
            assert s.stock >= 0, f"재고가 음수: {s.stock}"

    def test_names_are_unique_within_batch(self, db):
        samples = SampleGenerator(db).generate(10)
        names = [s.name for s in samples]
        assert len(names) == len(set(names))

    def test_returns_sample_instances(self, db):
        samples = SampleGenerator(db).generate(3)
        for s in samples:
            assert isinstance(s, Sample)


class TestSave:

    def test_save_inserts_correct_count(self, db):
        gen = SampleGenerator(db)
        samples = gen.generate(5)
        saved = gen.save(samples)
        assert saved == 5

    def test_saved_rows_exist_in_db(self, db):
        gen = SampleGenerator(db)
        gen.save(gen.generate(5))
        count = db.query_one("SELECT COUNT(*) AS c FROM samples")["c"]
        assert count == 5

    def test_saved_values_match_model(self, db):
        gen = SampleGenerator(db)
        samples = gen.generate(1)
        gen.save(samples)
        row = db.query_one("SELECT * FROM samples WHERE name = ?", (samples[0].name,))
        assert row["avg_production_time"] == pytest.approx(samples[0].avg_production_time)
        assert row["yield_rate"] == pytest.approx(samples[0].yield_rate)
        assert row["stock"] == samples[0].stock

    def test_duplicate_name_does_not_raise(self, db):
        gen = SampleGenerator(db)
        samples = gen.generate(1)
        gen.save(samples)
        # 동일 이름 재삽입 시 경고만 출력하고 예외 없이 0 반환
        saved = gen.save(samples)
        assert saved == 0

    def test_db_count_unchanged_after_duplicate(self, db):
        gen = SampleGenerator(db)
        samples = gen.generate(1)
        gen.save(samples)
        gen.save(samples)
        count = db.query_one("SELECT COUNT(*) AS c FROM samples")["c"]
        assert count == 1


class TestGenerateAndSave:

    def test_generate_and_save_returns_saved_count(self, db):
        saved = SampleGenerator(db).generate_and_save(8)
        assert saved == 8

    def test_generate_and_save_persists_to_db(self, db):
        SampleGenerator(db).generate_and_save(8)
        count = db.query_one("SELECT COUNT(*) AS c FROM samples")["c"]
        assert count == 8


class TestClear:

    def test_clear_removes_all_samples(self, db):
        gen = SampleGenerator(db)
        gen.generate_and_save(5)
        gen.clear()
        count = db.query_one("SELECT COUNT(*) AS c FROM samples")["c"]
        assert count == 0

    def test_clear_also_removes_dependent_orders(self, db_with_orders):
        SampleGenerator(db_with_orders).clear()
        order_count = db_with_orders.query_one("SELECT COUNT(*) AS c FROM orders")["c"]
        assert order_count == 0
