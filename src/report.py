"""
Отчёт: агрегация отклонений по поставщикам — какие поставщики чаще всего
срывают сроки и превышают согласованный бюджет. Построен через прямой
sqlalchemy.execute + сборку DataFrame из результата, без pd.read_sql
(см. комментарий в load.py про проблемы совместимости pandas/SQLAlchemy).
"""
from datetime import datetime

import pandas as pd
from sqlalchemy import text

from config import REPORTS_DIR
from load import get_engine

QUERY = """
SELECT
    s.supplier_name AS supplier_name,
    COUNT(*) AS orders_count,
    ROUND(AVG(f.price_deviation_pct), 2) AS avg_price_deviation_pct,
    ROUND(AVG(f.delay_days), 1) AS avg_delay_days,
    SUM(CASE WHEN f.price_status = 'превышение бюджета' THEN 1 ELSE 0 END) AS over_budget_orders,
    SUM(CASE WHEN f.delivery_status = 'существенная просрочка' THEN 1 ELSE 0 END) AS late_orders
FROM fact_purchase f
JOIN dim_supplier s ON f.supplier_key = s.supplier_key
GROUP BY s.supplier_name
ORDER BY avg_price_deviation_pct DESC
"""


def build_supplier_report() -> pd.DataFrame:
    engine = get_engine()
    with engine.connect() as conn:
        result = conn.execute(text(QUERY))
        rows = result.fetchall()
        columns = list(result.keys())

    df = pd.DataFrame(rows, columns=columns)

    today = datetime.today().strftime("%Y%m%d")
    out_path = REPORTS_DIR / f"supplier_deviation_report_{today}.csv"
    df.to_csv(out_path, index=False, encoding="utf-8")
    print(f"Отчёт сохранён: {out_path}")
    return df


if __name__ == "__main__":
    report = build_supplier_report()
    print(report)
