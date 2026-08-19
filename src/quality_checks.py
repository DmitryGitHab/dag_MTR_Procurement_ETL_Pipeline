"""
Проверки качества данных после загрузки. При нарушении бросаем исключение —
в Airflow это приводит к падению DAG и алерту, что и требуется: лучше
остановить пайплайн, чем молча протащить в отчётность некорректные данные.
"""
from sqlalchemy import text

from load import get_engine


class DataQualityError(Exception):
    pass


CHECKS = [
    ("fact_purchase не пуста", "SELECT COUNT(*) FROM fact_purchase", lambda v: v > 0),
    (
        "нет отрицательных плановых цен",
        "SELECT COUNT(*) FROM fact_purchase WHERE planned_price < 0",
        lambda v: v == 0,
    ),
    (
        "нет отрицательных плановых количеств",
        "SELECT COUNT(*) FROM fact_purchase WHERE planned_qty < 0",
        lambda v: v == 0,
    ),
    (
        "все supplier_key факта существуют в dim_supplier",
        """
        SELECT COUNT(*) FROM fact_purchase f
        LEFT JOIN dim_supplier d ON f.supplier_key = d.supplier_key
        WHERE d.supplier_key IS NULL
        """,
        lambda v: v == 0,
    ),
    (
        "все material_key факта существуют в dim_material",
        """
        SELECT COUNT(*) FROM fact_purchase f
        LEFT JOIN dim_material d ON f.material_key = d.material_key
        WHERE d.material_key IS NULL
        """,
        lambda v: v == 0,
    ),
    (
        "нет дублей order_id",
        "SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM fact_purchase",
        lambda v: v == 0,
    ),
]


def run_quality_checks():
    engine = get_engine()
    failures = []

    with engine.connect() as conn:
        for description, query, predicate in CHECKS:
            value = conn.execute(text(query)).scalar()
            status = "OK" if predicate(value) else "FAIL"
            print(f"[{status}] {description} (значение: {value})")
            if status == "FAIL":
                failures.append(description)

    if failures:
        raise DataQualityError(f"Проверки качества данных не пройдены: {failures}")

    return {"checks_passed": len(CHECKS)}


if __name__ == "__main__":
    run_quality_checks()
    print("Все проверки качества данных пройдены.")
