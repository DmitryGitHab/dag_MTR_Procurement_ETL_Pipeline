"""
Transform: очистка данных, расчёт отклонений план/факт по количеству, цене
и срокам поставки — это ключевая аналитика, которая в реальной работе
используется для выявления корневых причин отклонений по договорам.
Также готовим таблицы измерений (dim) и фактов (fact) для звёздной схемы DWH.
"""
import hashlib

import pandas as pd


def _surrogate_key(*parts: str) -> str:
    """Детерминированный суррогатный ключ на основе натуральных атрибутов."""
    raw = "|".join(str(p) for p in parts)
    return hashlib.md5(raw.encode("utf-8")).hexdigest()[:12]


def transform(df: pd.DataFrame) -> dict:
    df = df.copy()

    # --- приведение типов ---
    for col in ["planned_qty", "actual_qty", "planned_price", "actual_price"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    for col in ["planned_delivery_date", "actual_delivery_date", "export_batch_date"]:
        df[col] = pd.to_datetime(df[col], errors="coerce")

    before = len(df)
    df = df.dropna(subset=["planned_qty", "actual_qty", "planned_price", "actual_price"])
    dropped = before - len(df)

    # --- расчёт отклонений ---
    df["qty_deviation_pct"] = ((df["actual_qty"] - df["planned_qty"]) / df["planned_qty"] * 100).round(2)
    df["price_deviation_pct"] = ((df["actual_price"] - df["planned_price"]) / df["planned_price"] * 100).round(2)
    df["delay_days"] = (df["actual_delivery_date"] - df["planned_delivery_date"]).dt.days

    df["delivery_status"] = df["delay_days"].apply(
        lambda d: "в срок" if d <= 0 else ("незначительная просрочка" if d <= 5 else "существенная просрочка")
    )
    df["price_status"] = df["price_deviation_pct"].apply(
        lambda p: "в бюджете" if p <= 3 else ("допустимое отклонение" if p <= 10 else "превышение бюджета")
    )

    # --- измерение: поставщики ---
    dim_supplier = (
        df[["supplier_name"]].drop_duplicates().reset_index(drop=True)
    )
    dim_supplier["supplier_key"] = dim_supplier["supplier_name"].apply(lambda x: _surrogate_key("supplier", x))
    dim_supplier = dim_supplier[["supplier_key", "supplier_name"]]

    # --- измерение: номенклатура (материалы) ---
    dim_material = (
        df[["material_code", "material_name", "material_group"]].drop_duplicates().reset_index(drop=True)
    )
    dim_material["material_key"] = dim_material["material_code"].apply(lambda x: _surrogate_key("material", x))
    dim_material = dim_material[["material_key", "material_code", "material_name", "material_group"]]

    # --- измерение: даты (упрощённое) ---
    all_dates = pd.concat([df["planned_delivery_date"], df["actual_delivery_date"]]).dropna().drop_duplicates()
    dim_date = pd.DataFrame({"date": all_dates.sort_values().reset_index(drop=True)})
    dim_date["date_key"] = dim_date["date"].dt.strftime("%Y%m%d")
    dim_date["year"] = dim_date["date"].dt.year
    dim_date["month"] = dim_date["date"].dt.month
    dim_date["quarter"] = dim_date["date"].dt.quarter

    # --- факт: заявки на закуп ---
    fact = df.merge(dim_supplier, on="supplier_name", how="left")
    fact = fact.merge(dim_material, on=["material_code", "material_name", "material_group"], how="left")
    fact["planned_date_key"] = fact["planned_delivery_date"].dt.strftime("%Y%m%d")
    fact["actual_date_key"] = fact["actual_delivery_date"].dt.strftime("%Y%m%d")

    fact_purchase = fact[[
        "order_id", "contract_id", "supplier_key", "material_key",
        "planned_date_key", "actual_date_key",
        "planned_qty", "actual_qty", "qty_deviation_pct",
        "planned_price", "actual_price", "price_deviation_pct",
        "delay_days", "delivery_status", "price_status",
        "export_batch_date",
    ]].rename(columns={"export_batch_date": "batch_date"})

    return {
        "dim_supplier": dim_supplier,
        "dim_material": dim_material,
        "dim_date": dim_date,
        "fact_purchase": fact_purchase,
        "rows_in": before,
        "rows_dropped": dropped,
    }


if __name__ == "__main__":
    from extract import extract_batch

    raw = extract_batch()
    result = transform(raw)
    print(f"Строк на входе: {result['rows_in']}, отброшено (некорректные): {result['rows_dropped']}")
    print(f"fact_purchase: {len(result['fact_purchase'])} строк")
    print(result["fact_purchase"].head())
