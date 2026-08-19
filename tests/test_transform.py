import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from transform import transform  # noqa: E402


def _sample_df():
    return pd.DataFrame([
        {
            "order_id": "PO-1",
            "contract_id": "МН-1",
            "material_code": "МТР-0001",
            "material_name": "Задвижка клиновая",
            "material_group": "Трубопроводная арматура",
            "supplier_name": "ООО Тест",
            "planned_qty": 100,
            "actual_qty": 110,
            "planned_price": 1000,
            "actual_price": 1200,
            "planned_delivery_date": "2026-01-01",
            "actual_delivery_date": "2026-01-15",
            "export_batch_date": "2026-01-01",
        },
        {
            "order_id": "PO-2",
            "contract_id": "МН-2",
            "material_code": "МТР-0002",
            "material_name": "Клапан обратный",
            "material_group": "Трубопроводная арматура",
            "supplier_name": "ООО Тест",
            "planned_qty": 50,
            "actual_qty": 50,
            "planned_price": 500,
            "actual_price": 500,
            "planned_delivery_date": "2026-01-01",
            "actual_delivery_date": "2026-01-01",
            "export_batch_date": "2026-01-01",
        },
    ])


def test_qty_and_price_deviation_calculated_correctly():
    result = transform(_sample_df())
    fact = result["fact_purchase"].set_index("order_id")

    assert fact.loc["PO-1", "qty_deviation_pct"] == 10.0
    assert fact.loc["PO-1", "price_deviation_pct"] == 20.0
    assert fact.loc["PO-2", "qty_deviation_pct"] == 0.0
    assert fact.loc["PO-2", "price_deviation_pct"] == 0.0


def test_delay_days_and_status_classification():
    result = transform(_sample_df())
    fact = result["fact_purchase"].set_index("order_id")

    assert fact.loc["PO-1", "delay_days"] == 14
    assert fact.loc["PO-1", "delivery_status"] == "существенная просрочка"
    assert fact.loc["PO-2", "delay_days"] == 0
    assert fact.loc["PO-2", "delivery_status"] == "в срок"

    assert fact.loc["PO-1", "price_status"] == "превышение бюджета"
    assert fact.loc["PO-2", "price_status"] == "в бюджете"


def test_dim_tables_deduplicated():
    result = transform(_sample_df())
    # оба заказа от одного поставщика -> в dim_supplier одна строка
    assert len(result["dim_supplier"]) == 1
    # два разных материала -> две строки в dim_material
    assert len(result["dim_material"]) == 2


def test_rows_with_invalid_numeric_values_are_dropped():
    df = _sample_df()
    extra_row = df.loc[0].copy()
    extra_row["order_id"] = "PO-3"
    extra_row["planned_qty"] = "не число"  # некорректное значение из выгрузки
    df = pd.concat([df, extra_row.to_frame().T], ignore_index=True)

    result = transform(df)
    assert result["rows_dropped"] == 1
    assert "PO-3" not in result["fact_purchase"]["order_id"].values
