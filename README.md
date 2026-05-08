# POC4 — 더미 데이터 생성 도구

반도체 주문/생산 관리 시스템의 테스트용 더미 데이터를 생성하여 SQLite DB에 삽입하는 콘솔 도구.

---

## 실행 방법

```bash
python dummy_data_tool.py
python dummy_data_tool.py --db 경로/semiconductor.db   # DB 경로 직접 지정
```

> Windows 콘솔에서 한글/특수문자 깨짐이 발생하면 `set PYTHONIOENCODING=utf-8` 후 실행

---

## 메뉴 기능

```
1. 전체 생성    시료 → 주문 → 생산 큐 순서로 한 번에 생성
2. 시료 생성    samples 테이블에 시료 N건 삽입
3. 주문 생성    orders 테이블에 주문 N건 삽입 (시료 먼저 있어야 함)
4. 생산 큐 생성  PRODUCING 상태 주문을 스캔하여 production_jobs 자동 생성
5. DB 현황 조회  현재 DB의 데이터 수, 주문 상태별 분포, 시료 재고 현황 출력
6. 전체 초기화   모든 테이블 DROP 후 스키마 재생성, 새 더미 데이터 삽입
0. 종료
```

---

## 생성 데이터 상세

### 시료 (samples)

20종의 반도체 프리셋 중 N개를 랜덤 선택하여 삽입한다.

| 필드 | 생성 방식 |
|---|---|
| `name` | 프리셋 고정값 (DRAM-DDR5-16GB, CPU-ARM-A78 등 20종) |
| `avg_production_time` | 프리셋 기준값 ± 10분 범위에서 랜덤 |
| `yield_rate` | 프리셋 기준 수율 ± 0.03 범위에서 랜덤 |
| `stock` | 0 ~ 400 균등 랜덤 |

프리셋 수율 기준값 예시: EEPROM(0.98), NAND-SLC(0.95), DRAM-DDR4(0.92), CPU-ARM-A78(0.72), AP-5NM(0.68)

### 주문 (orders)

등록된 시료 중 랜덤 조합으로 N건 생성. 5가지 상태를 아래 분포로 배정한다.

| 상태 | 비율 | 의미 |
|---|---|---|
| RESERVED | 25% | 접수 대기 |
| CONFIRMED | 30% | 재고 충분, 출고 대기 |
| PRODUCING | 20% | 재고 부족, 생산 중 |
| RELEASE | 15% | 출고 완료 |
| REJECTED | 10% | 거절 |

- `customer_name`: 국내 반도체 관련 기업 20개 사 중 랜덤
- `quantity`: 10 ~ 300 균등 랜덤

### 생산 큐 (production_jobs)

**PRODUCING 상태 주문 중 production_jobs 레코드가 없는 것**을 자동으로 탐색하여 생성한다. 수동으로 건수를 지정하지 않는다.

생산량 계산식 (POC1 ProductionController 기준):

```
부족분       = max(0, order.quantity - sample.stock)
planned_qty  = ceil(부족분 / (yield_rate × 0.9))
total_time   = avg_production_time × planned_qty  [분]
```

FIFO 큐 순서(`queue_order`)는 기존 최댓값 + 1부터 자동 부여된다.  
첫 번째 항목만 `IN_PROGRESS`, 나머지는 `WAITING` 상태로 삽입된다.

---

## 프로젝트 구조

```
DummyDataGenerator/
├── dummy_data_tool.py          # 콘솔 메뉴 진입점
├── config.py                   # DB 경로 및 기본값
├── models/
│   ├── enums.py                # OrderStatus, JobStatus
│   ├── sample.py               # Sample
│   ├── order.py                # Order
│   └── production.py           # ProductionJob
├── database/
│   └── db_manager.py           # DatabaseManager 싱글턴
└── generators/
    ├── sample_generator.py
    ├── order_generator.py
    └── production_generator.py
```

---

## DB 스키마

POC2(DataPersistence)와 동일한 스키마를 사용한다.

```
data/semiconductor.db
├── samples         (sample_id PK, name UNIQUE, avg_production_time, yield_rate, stock, ...)
├── orders          (order_id PK, customer_name, sample_id FK, quantity, status, ...)
└── production_jobs (job_id PK, order_id FK UNIQUE, sample_id FK, planned_quantity,
                     actual_quantity, total_time_min, status, queue_order, ...)
```

---

## 다른 POC와 merge 시 교체 지점

| POC4 파일 | 교체 대상 | 비고 |
|---|---|---|
| `database/db_manager.py` | POC2 `database/db_manager.py` | 인터페이스 동일 |
| `models/` 전체 | POC1/POC2 통합 `models/` | 필드명·타입 정렬 완료 |
| `generators/` | 최종 프로그램에 dev-tool로 포함 | 교체 불필요 |
