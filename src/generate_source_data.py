"""
Эмулирует ежедневную выгрузку заявок на закуп МТР (материально-технических
ресурсов) из учётной системы, например SAP. В реальном проекте на этом месте
был бы вызов API/экспорт из ERP — здесь генерируем правдоподобные синтетические
данные, чтобы пайплайн можно было запускать и демонстрировать без доступа
к закрытым корпоративным системам.
"""
import random
import string
from datetime import datetime, timedelta

import pandas as pd

from config import RAW_DATA_DIR, BATCH_SIZE

random.seed()

SUPPLIERS = [
    "ООО \"ТехноСнаб\"", "АО \"НефтеГазКомплект\"", "ООО \"УралМетИзделия\"",
    "ЗАО \"СибПромПоставка\"", "ООО \"ТрубоДеталь\"", "АО \"ЗапСибАрматура\"",
    "ООО \"НГК-Комплект\"", "ООО \"ПромРезерв\"",
]

MATERIAL_GROUPS = {
    "Трубопроводная арматура": ["Задвижка клиновая", "Клапан обратный", "Кран шаровой", "Затвор дисковый"],
    "Трубы и фитинги": ["Труба стальная бесшовная", "Отвод приварной", "Фланец плоский", "Тройник переходной"],
    "Электрооборудование": ["Кабель силовой", "Автоматический выключатель", "Светильник взрывозащищённый"],
    "Насосное оборудование": ["Насос центробежный", "Насос погружной", "Электродвигатель насосный"],
    "КИПиА": ["Датчик давления", "Расходомер", "Термопреобразователь", "Манометр"],
}

CONTRACT_PREFIX = "МН-"


def _build_material_catalog() -> dict:
    """Фиксированный справочник материалов с постоянными кодами (эмуляция
    справочника МТР в SAP — коды не меняются от выгрузки к выгрузке)."""
    catalog = {}
    for group_idx, (group_name, items) in enumerate(MATERIAL_GROUPS.items()):
        for item_idx, item_name in enumerate(items):
            code = f"МТР-{group_idx:02d}{item_idx:02d}"
            catalog[(group_name, item_name)] = code
    return catalog


MATERIAL_CATALOG = _build_material_catalog()


def _random_order_id(batch_date: datetime) -> str:
    suffix = "".join(random.choices(string.digits, k=5))
    return f"PO-{batch_date.strftime('%Y%m%d')}-{suffix}"


def generate_batch(batch_date: datetime = None, n_rows: int = None) -> pd.DataFrame:
    """Генерирует один батч заявок на закуп (эмуляция выгрузки за день)."""
    batch_date = batch_date or datetime.today()
    n_rows = n_rows or BATCH_SIZE

    rows = []
    for _ in range(n_rows):
        group_name = random.choice(list(MATERIAL_GROUPS.keys()))
        item_name = random.choice(MATERIAL_GROUPS[group_name])
        material_code = MATERIAL_CATALOG[(group_name, item_name)]

        supplier = random.choice(SUPPLIERS)

        planned_qty = random.randint(5, 500)
        # фактическое количество обычно близко к плану, но иногда сильно отклоняется
        qty_noise = random.choices(
            [random.uniform(-0.05, 0.05), random.uniform(-0.3, -0.1), random.uniform(0.1, 0.4)],
            weights=[0.75, 0.15, 0.10],
        )[0]
        actual_qty = max(0, round(planned_qty * (1 + qty_noise)))

        planned_price = round(random.uniform(500, 250000), 2)
        price_noise = random.choices(
            [random.uniform(-0.03, 0.03), random.uniform(0.05, 0.25), random.uniform(-0.2, -0.05)],
            weights=[0.7, 0.2, 0.1],
        )[0]
        actual_price = round(planned_price * (1 + price_noise), 2)

        planned_date = batch_date - timedelta(days=random.randint(10, 60))
        delay_days = random.choices([0, random.randint(1, 20), random.randint(-5, -1)], weights=[0.6, 0.3, 0.1])[0]
        actual_delivery_date = planned_date + timedelta(days=max(0, delay_days))

        rows.append({
            "order_id": _random_order_id(batch_date),
            "contract_id": f"{CONTRACT_PREFIX}{random.randint(1000, 9999)}",
            "material_code": material_code,
            "material_name": item_name,
            "material_group": group_name,
            "supplier_name": supplier,
            "planned_qty": planned_qty,
            "actual_qty": actual_qty,
            "planned_price": planned_price,
            "actual_price": actual_price,
            "planned_delivery_date": planned_date.date().isoformat(),
            "actual_delivery_date": actual_delivery_date.date().isoformat(),
            "export_batch_date": batch_date.date().isoformat(),
        })

    return pd.DataFrame(rows)


def save_batch(batch_date: datetime = None, n_rows: int = None) -> str:
    """Генерирует батч и сохраняет в data/raw как CSV. Возвращает путь к файлу."""
    batch_date = batch_date or datetime.today()
    df = generate_batch(batch_date, n_rows)
    file_path = RAW_DATA_DIR / f"purchase_orders_{batch_date.strftime('%Y%m%d')}.csv"
    df.to_csv(file_path, index=False, encoding="utf-8")
    return str(file_path)


if __name__ == "__main__":
    path = save_batch()
    print(f"Сгенерирован батч: {path}")
