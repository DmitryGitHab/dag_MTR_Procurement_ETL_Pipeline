"""Extract: чтение и первичная валидация "сырой" выгрузки заявок на закуп."""
from datetime import datetime

import pandas as pd

from config import RAW_DATA_DIR

REQUIRED_COLUMNS = [
    "order_id", "contract_id", "material_code", "material_name", "material_group",
    "supplier_name", "planned_qty", "actual_qty", "planned_price", "actual_price",
    "planned_delivery_date", "actual_delivery_date", "export_batch_date",
]


class ExtractError(Exception):
    pass


def extract_batch(batch_date: datetime = None) -> pd.DataFrame:
    """Читает CSV-выгрузку за указанную дату (по умолчанию — сегодняшнюю)."""
    batch_date = batch_date or datetime.today()
    file_path = RAW_DATA_DIR / f"purchase_orders_{batch_date.strftime('%Y%m%d')}.csv"

    if not file_path.exists():
        raise ExtractError(f"Файл выгрузки не найден: {file_path}")

    df = pd.read_csv(file_path, encoding="utf-8")

    missing_cols = set(REQUIRED_COLUMNS) - set(df.columns)
    if missing_cols:
        raise ExtractError(f"В выгрузке отсутствуют обязательные колонки: {missing_cols}")

    if df.empty:
        raise ExtractError(f"Выгрузка {file_path} пуста")

    duplicate_ids = df["order_id"][df["order_id"].duplicated()].tolist()
    if duplicate_ids:
        raise ExtractError(f"В выгрузке найдены дублирующиеся order_id: {duplicate_ids[:5]}")

    return df


if __name__ == "__main__":
    data = extract_batch()
    print(f"Извлечено строк: {len(data)}")
    print(data.head())
