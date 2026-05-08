import math
import random
from typing import List
from database.db_manager import DatabaseManager
from models.production import ProductionJob
from models.enums import JobStatus


class ProductionGenerator:
    """PRODUCING 상태 주문에 대해 production_jobs 레코드를 생성.

    생산량 계산식 (POC1 ProductionController 기준):
        부족분 = max(0, order.quantity - sample.stock)
        planned_quantity = ceil(부족분 / (yield_rate * 0.9))
        total_time_min = avg_production_time * planned_quantity
    """

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def _fetch_producing_orders(self) -> List[dict]:
        """production_jobs가 없는 PRODUCING 상태 주문 조회"""
        rows = self._db.query("""
            SELECT
                o.order_id,
                o.sample_id,
                o.quantity,
                s.avg_production_time,
                s.yield_rate,
                s.stock
            FROM orders o
            JOIN samples s ON o.sample_id = s.sample_id
            WHERE o.status = 'PRODUCING'
              AND o.order_id NOT IN (SELECT order_id FROM production_jobs)
        """)
        return [dict(r) for r in rows]

    def _next_queue_order(self) -> int:
        row = self._db.query_one("SELECT COALESCE(MAX(queue_order), 0) AS mx FROM production_jobs")
        return (row["mx"] if row else 0) + 1

    def generate(self) -> List[ProductionJob]:
        producing = self._fetch_producing_orders()
        jobs: List[ProductionJob] = []
        queue_counter = self._next_queue_order()

        for row in producing:
            shortage = max(0, row["quantity"] - row["stock"])
            if shortage == 0:
                shortage = random.randint(10, 50)  # 재고가 이미 충분하지만 PRODUCING 상태인 경우

            planned_qty = math.ceil(shortage / (row["yield_rate"] * 0.9))
            total_time = row["avg_production_time"] * planned_qty

            # 첫 번째 큐 항목은 IN_PROGRESS, 나머지는 WAITING
            status = JobStatus.IN_PROGRESS if queue_counter == 1 else JobStatus.WAITING
            actual_qty = random.randint(0, planned_qty - 1) if status == JobStatus.IN_PROGRESS else 0

            jobs.append(ProductionJob(
                order_id=row["order_id"],
                sample_id=row["sample_id"],
                planned_quantity=planned_qty,
                total_time_min=round(total_time, 1),
                actual_quantity=actual_qty,
                status=status,
                queue_order=queue_counter,
                notes=f"부족분={shortage}, 수율={row['yield_rate']:.3f}",
            ))
            queue_counter += 1

        return jobs

    def save(self, jobs: List[ProductionJob]) -> int:
        saved = 0
        for job in jobs:
            try:
                self._db.execute(
                    "INSERT INTO production_jobs "
                    "(order_id, sample_id, planned_quantity, actual_quantity, "
                    "total_time_min, status, queue_order, notes) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (job.order_id, job.sample_id, job.planned_quantity,
                     job.actual_quantity, job.total_time_min, job.status.value,
                     job.queue_order, job.notes),
                )
                saved += 1
            except Exception as e:
                print(f"    [경고] 생산 작업 저장 실패 (order_id={job.order_id}): {e}")
        return saved

    def generate_and_save(self) -> int:
        return self.save(self.generate())

    def clear(self) -> None:
        self._db.execute("DELETE FROM production_jobs")
