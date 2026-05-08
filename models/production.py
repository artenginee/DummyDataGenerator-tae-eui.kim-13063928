from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from .enums import JobStatus


@dataclass
class ProductionJob:
    """POC2 production_jobs 테이블과 1:1 매핑.
    job_id는 DB AUTOINCREMENT이므로 생성 전에는 None.
    """
    order_id: int
    sample_id: int
    planned_quantity: int   # 실 생산량 = ceil(부족분 / (yield_rate * 0.9))
    total_time_min: float   # avg_production_time * planned_quantity
    actual_quantity: int = 0
    status: JobStatus = JobStatus.WAITING
    queue_order: int = 0    # FIFO 순번
    notes: str = ""
    job_id: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    customer_name: Optional[str] = field(default=None, compare=False, repr=False)
    sample_name: Optional[str] = field(default=None, compare=False, repr=False)

    def to_dict(self) -> dict:
        return {
            "job_id": self.job_id,
            "order_id": self.order_id,
            "sample_id": self.sample_id,
            "planned_quantity": self.planned_quantity,
            "actual_quantity": self.actual_quantity,
            "total_time_min": self.total_time_min,
            "status": self.status.value,
            "queue_order": self.queue_order,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    @classmethod
    def from_row(cls, row) -> "ProductionJob":
        d = dict(row)
        obj = cls(
            order_id=d["order_id"],
            sample_id=d["sample_id"],
            planned_quantity=d["planned_quantity"],
            total_time_min=d["total_time_min"],
            actual_quantity=d.get("actual_quantity", 0),
            status=JobStatus(d["status"]),
            queue_order=d.get("queue_order", 0),
            notes=d.get("notes", ""),
        )
        obj.job_id = d.get("job_id")
        obj.created_at = datetime.fromisoformat(d["created_at"]) if d.get("created_at") else None
        obj.updated_at = datetime.fromisoformat(d["updated_at"]) if d.get("updated_at") else None
        obj.customer_name = d.get("customer_name")
        obj.sample_name = d.get("sample_name")
        return obj
