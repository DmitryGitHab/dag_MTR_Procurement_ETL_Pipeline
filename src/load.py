"""
Load: запись измерений и фактов в хранилище (DWH) через SQLAlchemy Core —
без pandas.to_sql/pandas.read_sql. Причина: в связке некоторых версий
pandas + SQLAlchemy автоопределение типа подключения ломается и pandas
скатывается в устаревший режим, рассчитанный на голое DBAPI-соединение
(см. issue с 'Connection' object has no attribute 'cursor'). Прямая работа
через SQLAlchemy Core не зависит от этой "магии" и является более явным,
предсказуемым способом работы с БД в data-инженерных пайплайнах.
"""
import pandas as pd
from sqlalchemy import create_engine, select

from config import DWH_CONN
from schema import metadata, dim_supplier, dim_material, dim_date, fact_purchase


def get_engine():
    return create_engine(DWH_CONN)


def _to_records(df: pd.DataFrame, date_cols=None) -> list:
    """Приводит DataFrame к списку словарей с нативными Python-типами,
    пригодными для параметризованной вставки через DBAPI."""
    df = df.copy()
    for col in (date_cols or []):
        df[col] = pd.to_datetime(df[col]).dt.date
    df = df.astype(object).where(pd.notnull(df), None)
    return df.to_dict("records")


def _insert_new_rows(conn, table, df: pd.DataFrame, key_col: str, date_cols=None) -> int:
    if df.empty:
        return 0
    existing = {row[0] for row in conn.execute(select(table.c[key_col]))}
    new_df = df[~df[key_col].isin(existing)]
    if new_df.empty:
        return 0
    records = _to_records(new_df, date_cols)
    conn.execute(table.insert(), records)
    return len(records)


def load(transformed: dict) -> dict:
    engine = get_engine()
    metadata.create_all(engine)  # создаёт таблицы, если их ещё нет

    with engine.begin() as conn:
        n_supplier = _insert_new_rows(conn, dim_supplier, transformed["dim_supplier"], "supplier_key")
        n_material = _insert_new_rows(conn, dim_material, transformed["dim_material"], "material_key")
        n_date = _insert_new_rows(conn, dim_date, transformed["dim_date"], "date_key", date_cols=["date"])
        n_fact = _insert_new_rows(conn, fact_purchase, transformed["fact_purchase"], "order_id", date_cols=["batch_date"])

    return {
        "dim_supplier_inserted": n_supplier,
        "dim_material_inserted": n_material,
        "dim_date_inserted": n_date,
        "fact_purchase_inserted": n_fact,
    }


if __name__ == "__main__":
    from extract import extract_batch
    from transform import transform

    raw = extract_batch()
    result = transform(raw)
    stats = load(result)
    print("Загрузка завершена:", stats)
