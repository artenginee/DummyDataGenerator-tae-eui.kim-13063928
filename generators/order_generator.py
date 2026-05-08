import random
from typing import List, Optional
from database.db_manager import DatabaseManager
from models.order import Order
from models.enums import OrderStatus


_CUSTOMER_NAMES = [
    "삼성전자", "SK하이닉스", "LG이노텍", "삼성전기",
    "LG전자", "현대모비스", "한화시스템", "두산전자",
    "LS일렉트릭", "OEM파트너스", "글로벌칩스", "미래반도체",
    "코리아IC", "넥스트칩", "실리콘웍스", "아이스크린",
    "인텍플러스", "이오테크닉스", "원익IPS", "주성엔지니어링",
]

# 상태 분포 — 실제 운영 환경과 유사하게 설정
_STATUS_WEIGHTS = {
    OrderStatus.RESERVED:  0.25,
    OrderStatus.REJECTED:  0.10,
    OrderStatus.PRODUCING: 0.20,
    OrderStatus.CONFIRMED: 0.30,
    OrderStatus.RELEASE:   0.15,
}


class OrderGenerator:

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def _fetch_sample_ids(self) -> List[int]:
        rows = self._db.query("SELECT sample_id FROM samples")
        return [row["sample_id"] for row in rows]

    def generate(self, count: int, sample_ids: Optional[List[int]] = None) -> List[Order]:
        ids = sample_ids or self._fetch_sample_ids()
        if not ids:
            raise RuntimeError("시료 데이터가 없습니다. 먼저 시료 더미 데이터를 생성하세요.")

        statuses = list(_STATUS_WEIGHTS.keys())
        weights = list(_STATUS_WEIGHTS.values())
        orders = []

        for _ in range(count):
            orders.append(Order(
                customer_name=random.choice(_CUSTOMER_NAMES),
                sample_id=random.choice(ids),
                quantity=random.randint(10, 300),
                status=random.choices(statuses, weights=weights)[0],
            ))
        return orders

    def save(self, orders: List[Order]) -> int:
        saved = 0
        for order in orders:
            try:
                self._db.execute(
                    "INSERT INTO orders (customer_name, sample_id, quantity, status) "
                    "VALUES (?, ?, ?, ?)",
                    (order.customer_name, order.sample_id,
                     order.quantity, order.status.value),
                )
                saved += 1
            except Exception as e:
                print(f"    [경고] 주문 저장 실패: {e}")
        return saved

    def generate_and_save(self, count: int) -> int:
        return self.save(self.generate(count))

    def clear(self) -> None:
        self._db.execute("DELETE FROM production_jobs")
        self._db.execute("DELETE FROM orders")
