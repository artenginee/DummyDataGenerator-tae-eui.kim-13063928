import random
from typing import List
from database.db_manager import DatabaseManager
from models.sample import Sample


# (이름, 평균생산시간(분/개), 기준수율) - 반도체 공정별 현실적 수치
_SAMPLE_PRESETS = [
    ("DRAM-DDR4-8GB",    120, 0.92),
    ("DRAM-DDR5-16GB",   150, 0.88),
    ("NAND-SLC-128GB",    90, 0.95),
    ("NAND-MLC-256GB",   100, 0.91),
    ("NAND-TLC-512GB",   110, 0.87),
    ("CPU-ARM-A55",      240, 0.76),
    ("CPU-ARM-A78",      300, 0.72),
    ("GPU-MOBILE-G78",   360, 0.70),
    ("AP-FLAGSHIP-5NM",  480, 0.68),
    ("AP-MID-7NM",       420, 0.73),
    ("SENSOR-CMOS-64MP", 180, 0.85),
    ("SENSOR-TOF-3D",    200, 0.80),
    ("PMIC-5G-RF",        60, 0.93),
    ("MODEM-5G-SUB6",    270, 0.78),
    ("MCU-32BIT-M4",      45, 0.96),
    ("FPGA-MID-16NM",    360, 0.71),
    ("NOR-FLASH-64MB",    30, 0.97),
    ("EEPROM-256KB",      20, 0.98),
    ("ADC-24BIT-PREC",    80, 0.90),
    ("DAC-16BIT-AUDIO",   70, 0.92),
]


class SampleGenerator:

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def generate(self, count: int) -> List[Sample]:
        presets = random.sample(_SAMPLE_PRESETS, min(count, len(_SAMPLE_PRESETS)))
        samples = []
        for name, base_time, base_yield in presets:
            yield_rate = round(random.uniform(
                max(0.01, base_yield - 0.03),
                min(0.99, base_yield + 0.03)
            ), 3)
            prod_time = max(1.0, base_time + random.uniform(-10, 10))
            stock = random.randint(0, 400)
            samples.append(Sample(
                name=name,
                avg_production_time=round(prod_time, 1),
                yield_rate=yield_rate,
                stock=stock,
                description=f"반도체 시료 - {name}",
            ))
        return samples

    def save(self, samples: List[Sample]) -> int:
        rows = [
            (s.name, s.avg_production_time, s.yield_rate, s.stock, s.description)
            for s in samples
        ]
        saved = 0
        for row in rows:
            try:
                self._db.execute(
                    "INSERT INTO samples (name, avg_production_time, yield_rate, stock, description) "
                    "VALUES (?, ?, ?, ?, ?)",
                    row,
                )
                saved += 1
            except Exception as e:
                print(f"    [경고] 시료 '{row[0]}' 이미 존재하거나 저장 실패: {e}")
        return saved

    def generate_and_save(self, count: int) -> int:
        return self.save(self.generate(count))

    def clear(self) -> None:
        """production_jobs → orders → samples 순으로 삭제 (FK 제약)"""
        self._db.execute("DELETE FROM production_jobs")
        self._db.execute("DELETE FROM orders")
        self._db.execute("DELETE FROM samples")
