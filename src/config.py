"""
Конфигурация пайплайна. Все параметры берутся из переменных окружения,
чтобы один и тот же код работал и локально (SQLite/Postgres), и в Docker/Airflow.
"""
import os
from pathlib import Path

# Корень проекта (на два уровня выше src/config.py)
BASE_DIR = Path(__file__).resolve().parent.parent

RAW_DATA_DIR = Path(os.getenv("MTR_RAW_DIR", BASE_DIR / "data" / "raw"))
REPORTS_DIR = Path(os.getenv("MTR_REPORTS_DIR", BASE_DIR / "data" / "reports"))

# Строка подключения к хранилищу (DWH).
# Для локальной разработки без Docker используем SQLite,
# в docker-compose пробрасывается переменная MTR_DWH_CONN с postgresql+psycopg2://...
DWH_CONN = os.getenv("MTR_DWH_CONN", f"sqlite:///{BASE_DIR / 'data' / 'mtr_dwh.db'}")

# Сколько строк генерировать за один "выгрузочный" батч (эмуляция выгрузки из SAP)
BATCH_SIZE = int(os.getenv("MTR_BATCH_SIZE", "150"))

RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)
