from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from .enums import OrderStatus


@dataclass
class Order:
    """POC2 orders 테이블과 1:1 매핑.
    order_id는 DB AUTOINCREMENT이므로 생성 전에는 None.
    sample_name은 조인 결과 필드로 DB에 저장되지 않음.
    """
    customer_name: str
    sample_id: int
    quantity: int
    status: OrderStatus = OrderStatus.RESERVED
    order_id: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    sample_name: Optional[str] = field(default=None, compare=False, repr=False)

    def to_dict(self) -> dict:
        return {
            "order_id": self.order_id,
            "customer_name": self.customer_name,
            "sample_id": self.sample_id,
            "quantity": self.quantity,
            "status": self.status.value,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    @classmethod
    def from_row(cls, row) -> "Order":
        d = dict(row)
        obj = cls(
            customer_name=d["customer_name"],
            sample_id=d["sample_id"],
            quantity=d["quantity"],
            status=OrderStatus(d["status"]),
        )
        obj.order_id = d.get("order_id")
        obj.created_at = datetime.fromisoformat(d["created_at"]) if d.get("created_at") else None
        obj.updated_at = datetime.fromisoformat(d["updated_at"]) if d.get("updated_at") else None
        obj.sample_name = d.get("sample_name")
        return obj
