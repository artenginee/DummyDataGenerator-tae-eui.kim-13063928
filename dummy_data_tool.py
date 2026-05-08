"""반도체 주문/생산 관리 시스템 - 더미 데이터 생성 도구 (POC4)

실행: python dummy_data_tool.py [--db <경로>]

merge 가이드:
  - database/db_manager.py → POC2 database/db_manager.py 로 교체
  - models/ → POC1/POC2 models/ 와 통합
  - generators/ 는 독립 유지 (main 시스템에 dev-tool로 포함)
"""

import sys
import argparse
from pathlib import Path

# Windows 콘솔 UTF-8 출력 설정
if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf-8-sig"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, str(Path(__file__).parent))

from config import DB_PATH, DEFAULT_SAMPLE_COUNT, DEFAULT_ORDER_COUNT
from database.db_manager import DatabaseManager
from generators.sample_generator import SampleGenerator
from generators.order_generator import OrderGenerator
from generators.production_generator import ProductionGenerator


# ────────────────────────────────────────────
# 출력 헬퍼
# ────────────────────────────────────────────

def _sep(char: str = "─", width: int = 62) -> str:
    return char * width


def _header() -> None:
    print(_sep("═"))
    print("   반도체 주문/생산 관리 시스템  │  더미 데이터 생성 도구 (POC4)")
    print(_sep("═"))


def _menu() -> None:
    print(f"\n{_sep()}")
    print("  1. 전체 생성  (시료 → 주문 → 생산 큐)")
    print("  2. 시료(Samples) 생성")
    print("  3. 주문(Orders) 생성")
    print("  4. 생산 큐(Production Jobs) 생성")
    print("  5. DB 현황 조회")
    print("  6. 전체 데이터 초기화 후 재생성")
    print("  0. 종료")
    print(_sep())


def _prompt_int(label: str, default: int) -> int:
    raw = input(f"  {label} [기본값: {default}]: ").strip()
    try:
        return int(raw) if raw else default
    except ValueError:
        return default


# ────────────────────────────────────────────
# DB 현황 표시
# ────────────────────────────────────────────

def _show_stats(db: DatabaseManager) -> None:
    print(f"\n{_sep('─')}")
    print("  [ DB 현황 ]")

    sample_cnt = db.query_one("SELECT COUNT(*) AS c FROM samples")["c"]
    order_cnt  = db.query_one("SELECT COUNT(*) AS c FROM orders")["c"]
    job_cnt    = db.query_one("SELECT COUNT(*) AS c FROM production_jobs")["c"]

    print(f"  {'시료(samples)':<22}: {sample_cnt:>5} 건")
    print(f"  {'주문(orders)':<22}: {order_cnt:>5} 건")
    print(f"  {'생산큐(production_jobs)':<22}: {job_cnt:>5} 건")

    if order_cnt > 0:
        rows = db.query(
            "SELECT status, COUNT(*) AS c FROM orders GROUP BY status ORDER BY status"
        )
        print(f"\n  [ 주문 상태별 ]")
        labels = {
            "RESERVED":  "RESERVED  (접수)",
            "REJECTED":  "REJECTED  (거절)",
            "PRODUCING": "PRODUCING (생산중)",
            "CONFIRMED": "CONFIRMED (출고대기)",
            "RELEASE":   "RELEASE   (출고완료)",
        }
        for row in rows:
            label = labels.get(row["status"], row["status"])
            bar = "█" * min(row["c"], 25)
            print(f"    {label:<24} {row['c']:>4}  {bar}")

    if sample_cnt > 0:
        rows = db.query(
            "SELECT name, stock FROM samples ORDER BY name LIMIT 10"
        )
        print(f"\n  [ 시료 재고 현황 (상위 10건) ]")
        for row in rows:
            bar = "▪" * min(row["stock"] // 20, 20)
            print(f"    {row['name']:<25} 재고: {row['stock']:>4}  {bar}")

    print(_sep("─"))


# ────────────────────────────────────────────
# 생성 동작
# ────────────────────────────────────────────

def _do_generate_all(db: DatabaseManager, sample_count: int, order_count: int) -> None:
    print()
    sg = SampleGenerator(db)
    n = sg.generate_and_save(sample_count)
    print(f"  ✓ 시료     {n:>3} 건 저장")

    og = OrderGenerator(db)
    try:
        n = og.generate_and_save(order_count)
        print(f"  ✓ 주문     {n:>3} 건 저장")
    except RuntimeError as e:
        print(f"  ✗ 주문 생성 실패: {e}")
        return

    pg = ProductionGenerator(db)
    n = pg.generate_and_save()
    print(f"  ✓ 생산 큐  {n:>3} 건 저장")


def _do_reset_and_generate(db: DatabaseManager, sample_count: int, order_count: int) -> None:
    confirm = input("  ⚠  모든 데이터를 삭제하고 재생성합니다. 계속하려면 'yes' 입력: ").strip()
    if confirm.lower() != "yes":
        print("  취소되었습니다.")
        return
    print("  DB 초기화 중...")
    db.recreate()
    print("  ✓ DB 초기화 완료")
    _do_generate_all(db, sample_count, order_count)


# ────────────────────────────────────────────
# 메인
# ────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(description="반도체 더미 데이터 생성 도구")
    parser.add_argument("--db", default=DB_PATH, help=f"SQLite DB 경로 (기본: {DB_PATH})")
    args = parser.parse_args()

    db = DatabaseManager(args.db)

    _header()
    print(f"\n  DB 경로: {args.db}")

    while True:
        _show_stats(db)
        _menu()
        try:
            choice = input("  선택 > ").strip()
        except EOFError:
            print("\n  종료합니다.")
            break

        if choice == "0":
            print("\n  종료합니다.")
            break

        elif choice == "1":
            sc = _prompt_int("시료 생성 수", DEFAULT_SAMPLE_COUNT)
            oc = _prompt_int("주문 생성 수", DEFAULT_ORDER_COUNT)
            _do_generate_all(db, sc, oc)

        elif choice == "2":
            sc = _prompt_int("시료 생성 수", DEFAULT_SAMPLE_COUNT)
            n = SampleGenerator(db).generate_and_save(sc)
            print(f"\n  ✓ 시료 {n} 건 저장")

        elif choice == "3":
            oc = _prompt_int("주문 생성 수", DEFAULT_ORDER_COUNT)
            try:
                n = OrderGenerator(db).generate_and_save(oc)
                print(f"\n  ✓ 주문 {n} 건 저장")
            except RuntimeError as e:
                print(f"\n  ✗ {e}")

        elif choice == "4":
            n = ProductionGenerator(db).generate_and_save()
            print(f"\n  ✓ 생산 큐 {n} 건 저장")

        elif choice == "5":
            pass  # 루프 상단에서 _show_stats 호출

        elif choice == "6":
            sc = _prompt_int("재생성 시료 수", DEFAULT_SAMPLE_COUNT)
            oc = _prompt_int("재생성 주문 수", DEFAULT_ORDER_COUNT)
            _do_reset_and_generate(db, sc, oc)

        else:
            print("  올바른 번호를 입력하세요.")

        try:
            input("\n  [Enter] 계속...")
        except EOFError:
            pass


if __name__ == "__main__":
    main()
