import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from database.db_manager import DatabaseManager


@pytest.fixture
def db(tmp_path):
    """각 테스트마다 격리된 임시 SQLite DB를 제공한다."""
    DatabaseManager.reset_instance()
    instance = DatabaseManager(str(tmp_path / "test.db"))
    yield instance
    DatabaseManager.reset_instance()


@pytest.fixture
def db_with_samples(db):
    """시료 5건이 미리 삽입된 DB를 제공한다."""
    from generators.sample_generator import SampleGenerator
    SampleGenerator(db).generate_and_save(5)
    return db


@pytest.fixture
def db_with_orders(db_with_samples):
    """시료 5건 + 주문 20건이 삽입된 DB를 제공한다."""
    from generators.order_generator import OrderGenerator
    OrderGenerator(db_with_samples).generate_and_save(20)
    return db_with_samples
