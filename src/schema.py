"""
Явное описание звёздной схемы через SQLAlchemy Core (без ORM и без
pandas.to_sql). Это исключает любые проблемы совместимости версий
pandas/SQLAlchemy при автоопределении типа подключения — мы сами создаём
таблицы и сами формируем INSERT.
"""
from sqlalchemy import (
    MetaData, Table, Column,
    String, Numeric, Integer, Date,
)

metadata = MetaData()

dim_supplier = Table(
    "dim_supplier", metadata,
    Column("supplier_key", String(12), primary_key=True),
    Column("supplier_name", String(255), nullable=False),
)

dim_material = Table(
    "dim_material", metadata,
    Column("material_key", String(12), primary_key=True),
    Column("material_code", String(50), nullable=False),
    Column("material_name", String(255), nullable=False),
    Column("material_group", String(255), nullable=False),
)

dim_date = Table(
    "dim_date", metadata,
    Column("date_key", String(8), primary_key=True),
    Column("date", Date, nullable=False),
    Column("year", Integer, nullable=False),
    Column("month", Integer, nullable=False),
    Column("quarter", Integer, nullable=False),
)

fact_purchase = Table(
    "fact_purchase", metadata,
    Column("order_id", String(50), primary_key=True),
    Column("contract_id", String(50)),
    Column("supplier_key", String(12)),
    Column("material_key", String(12)),
    Column("planned_date_key", String(8)),
    Column("actual_date_key", String(8)),
    Column("planned_qty", Numeric),
    Column("actual_qty", Numeric),
    Column("qty_deviation_pct", Numeric),
    Column("planned_price", Numeric),
    Column("actual_price", Numeric),
    Column("price_deviation_pct", Numeric),
    Column("delay_days", Integer),
    Column("delivery_status", String(50)),
    Column("price_status", String(50)),
    Column("batch_date", Date),
)

TABLES = {
    "dim_supplier": dim_supplier,
    "dim_material": dim_material,
    "dim_date": dim_date,
    "fact_purchase": fact_purchase,
}
