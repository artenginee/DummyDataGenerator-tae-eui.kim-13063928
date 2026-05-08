from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class Sample:
    """POC2 samples 테이블과 1:1 매핑.
    sample_id는 DB AUTOINCREMENT이므로 생성 전에는 None.
    """
    name: str
    avg_production_time: float  # 분/개
    yield_rate: float           # 0.0 < yield_rate <= 1.0
    stock: int = 0
    description: str = ""
    sample_id: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        return {
            "sample_id": self.sample_id,
            "name": self.name,
            "avg_production_time": self.avg_production_time,
            "yield_rate": self.yield_rate,
            "stock": self.stock,
            "description": self.description,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    @classmethod
    def from_row(cls, row) -> "Sample":
        """sqlite3.Row 또는 dict로부터 생성"""
        d = dict(row)
        obj = cls(
            name=d["name"],
            avg_production_time=d["avg_production_time"],
            yield_rate=d["yield_rate"],
            stock=d.get("stock", 0),
            description=d.get("description", ""),
        )
        obj.sample_id = d.get("sample_id")
        obj.created_at = datetime.fromisoformat(d["created_at"]) if d.get("created_at") else None
        obj.updated_at = datetime.fromisoformat(d["updated_at"]) if d.get("updated_at") else None
        return obj
