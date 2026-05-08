import os
from pathlib import Path

BASE_DIR = Path(__file__).parent

# POC2 DatabaseManager와 동일한 경로 규칙
DB_PATH = str(BASE_DIR / "data" / "semiconductor.db")

DEFAULT_SAMPLE_COUNT = 10
DEFAULT_ORDER_COUNT = 30
