# MTR Procurement ETL Pipeline

Ежедневный ETL-пайплайн на **Apache Airflow + Python + PostgreSQL**, который
обрабатывает заявки на закуп материально-технических ресурсов (МТР) и
автоматически считает отклонения план/факт по количеству, цене и срокам
поставки — вместо того чтобы делать это вручную в Excel.

> Проект — переосмысление задач, которыми я занимаюсь на основной работе в
> нефтегазовой отрасли (ведение справочников МТР в SAP, контроль исполнения
> договоров, поиск причин отклонений по поставкам), но реализованное как
> полноценный дата-инженерный пайплайн с оркестрацией, хранилищем данных и
> проверками качества.

---

## Зачем это нужно (проблема, которую решает пайплайн)

В закупках почти всегда есть разрыв между тем, что запланировано (объём,
цена, срок поставки), и тем, что произошло по факту. Обычно эти отклонения
считают вручную — сводят таблицы, сверяют цифры, ищут проблемных поставщиков
раз в месяц перед отчётом. Это медленно и легко пропустить системную проблему
у конкретного поставщика.

Пайплайн автоматизирует этот процесс полностью:

- каждый день забирает новые данные о заявках на закуп,
- считает отклонения по каждой заявке,
- складывает всё в аналитическое хранилище с историей,
- проверяет данные на корректность (не пропускает "тихо" битые данные),
- формирует отчёт с рейтингом поставщиков по проблемности.

## Архитектура

![Архитектура пайплайна](docs/screenshots/architecture.png)

Оркестрация — DAG в Airflow (`dags/mtr_etl_dag.py`), расписание — ежедневно
(`@daily`). Каждый шаг — отдельная задача с retry и логами.

## Модель данных (звёздная схема)

![Звёздная схема](docs/screenshots/star_schema.png)

Классическая схема "звезда": одна таблица фактов (`fact_purchase`) и три
измерения (`dim_supplier`, `dim_material`, `dim_date`). Такая структура
оптимальна для аналитических запросов — быстро считать агрегаты по любому
разрезу (по поставщику, по группе материалов, по периоду).

## Пример результата

![Пример отчёта](docs/screenshots/sample_report.png)

Так выглядит финальный отчёт `data/reports/supplier_deviation_report_*.csv`
после нескольких прогонов пайплайна на синтетических данных: сразу видно,
какие поставщики систематически превышают бюджет или срывают сроки.

## Скриншоты запуска

<!-- Иллюстрации ниже показывают, как выглядит успешный запуск: граф DAG в
     Airflow (все таски зелёные) и данные в хранилище через DB Browser for
     SQLite. Оформлены в стиле реальных интерфейсов на основе фактических
     данных пайплайна. -->

| Успешный запуск DAG в Airflow | Данные в хранилище (DB Browser for SQLite) |
|---|---|
| ![DAG graph](docs/screenshots/airflow_dag_graph.png) | ![DWH tables](docs/screenshots/dwh_tables.png) |

## Что показывает проект

- Проектирование **звёздной схемы** под аналитическую задачу
- ETL на Python + pandas + SQLAlchemy Core, **идемпотентная загрузка**
  (повторный запуск за тот же батч не создаёт дублей)
- Оркестрация в **Airflow** с retries и понятным графом задач
- **Data quality checks** как отдельный шаг пайплайна, который явно роняет
  DAG при нарушении инвариантов (не "тихий" ETL)
- Автоматическая аналитическая отчётность поверх DWH
- Контейнеризация через Docker Compose (Postgres + Airflow одной командой)
- Юнит-тесты на бизнес-логику трансформаций

## Стек

Python 3.11+ · Apache Airflow 2.9 · PostgreSQL 15 · pandas · SQLAlchemy Core · Docker Compose · pytest

## Структура репозитория

```
.
├── dags/
│   └── mtr_etl_dag.py          # DAG: generate -> extract -> transform_and_load -> quality_checks -> report
├── src/
│   ├── config.py                # конфигурация из переменных окружения
│   ├── generate_source_data.py  # эмуляция ежедневной выгрузки из ERP
│   ├── extract.py               # чтение и валидация сырых данных
│   ├── transform.py             # расчёт отклонений, построение dim/fact таблиц
│   ├── schema.py                # описание звёздной схемы (SQLAlchemy Core)
│   ├── load.py                  # идемпотентная запись в DWH
│   ├── quality_checks.py        # проверки качества данных после загрузки
│   └── report.py                # аналитический отчёт по поставщикам
├── sql/schema_dwh.sql           # DDL звёздной схемы (справочно)
├── tests/test_transform.py      # юнит-тесты бизнес-логики
├── docs/screenshots/            # диаграммы и скриншоты для README
├── docker-compose.yml
├── Dockerfile
└── requirements.txt
```

---

## Запуск через Docker (самый простой способ)

```bash
git clone <repo_url>
cd mtr-etl-pipeline
docker compose up --build
```

После старта:
- Airflow UI: http://localhost:8080 (логин/пароль: `admin` / `admin`)
- Включить DAG `mtr_procurement_etl` и запустить вручную (Trigger DAG) либо
  дождаться расписания
- PostgreSQL DWH доступен на `localhost:5432` (база `mtr_dwh`, пользователь `dwh`)

---

## Запуск локально без Docker, через WSL2 (Windows)

Airflow официально не поддерживает нативный запуск на Windows — нужен
WSL2 (Windows Subsystem for Linux). Устанавливается один раз, дальше всё
работает как на обычном Linux.

### 1. Установить WSL2

В PowerShell **от имени администратора**:

```powershell
wsl --install
```

Перезагрузи компьютер после установки.

### 2. Запустить Ubuntu

Открой из меню Пуск приложение **Ubuntu**. При первом запуске задай логин и
пароль (любые, локальные).

### 3. Поставить Python и зависимости для сборки

```bash
sudo apt update
sudo apt install -y python3-venv python3-pip
```

### 4. Перенести проект в файловую систему Ubuntu

Диски Windows видны в Ubuntu по пути `/mnt/c/...`. Работать нужно именно из
домашней папки Ubuntu (`~`), а не из `/mnt/c/...` — так быстрее и без проблем
с правами доступа:

```bash
cp -r /mnt/c/Users/<ИмяПользователя>/Downloads/mtr-etl-pipeline ~/mtr
cd ~/mtr
```

### 5. Виртуальное окружение и зависимости

```bash
python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt

# ВАЖНО: версии pandas/SQLAlchemy зафиксированы в requirements.txt
# специально так, чтобы не конфликтовать с Airflow 2.9.x — не меняй их
# на более свежие без необходимости (см. раздел "Известные грабли" ниже).

python -V   # уточни версию, например 3.11 или 3.12
pip install "apache-airflow==2.9.3" \
  --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-2.9.3/constraints-3.11.txt"
```

Если у тебя Python 3.12 — замени `3.11` на `3.12` в URL constraints-файла.

### 6. Настроить переменные окружения

Нужно экспортировать их в каждой новой сессии терминала перед запуском
(или один раз сохранить в файл — см. ниже):

```bash
export AIRFLOW_HOME="$(pwd)/airflow_home"
export AIRFLOW__CORE__DAGS_FOLDER="$(pwd)/dags"
export AIRFLOW__CORE__LOAD_EXAMPLES=false
export PYTHONPATH="$(pwd)/src"
export _AIRFLOW_WWW_USER_USERNAME=admin
export _AIRFLOW_WWW_USER_PASSWORD=admin
```

`MTR_DWH_CONN` не задаём — тогда пайплайн сам пойдёт в SQLite
(`data/mtr_dwh.db`), поднимать Postgres локально не обязательно.

Чтобы не вводить эти команды каждый раз, сохрани их в файл и подгружай одной
командой:

```bash
cat > env.sh << 'EOF'
export AIRFLOW_HOME="$(pwd)/airflow_home"
export AIRFLOW__CORE__DAGS_FOLDER="$(pwd)/dags"
export AIRFLOW__CORE__LOAD_EXAMPLES=false
export PYTHONPATH="$(pwd)/src"
export _AIRFLOW_WWW_USER_USERNAME=admin
export _AIRFLOW_WWW_USER_PASSWORD=admin
EOF

# в дальнейшем перед каждым запуском:
source env.sh
```

### 7. Запустить Airflow

```bash
airflow standalone
```

Первый запуск создаст базу метаданных Airflow и пользователя admin. Если
после запуска логин `admin`/`admin` не подходит — посмотри автоматически
сгенерированный пароль:

```bash
cat airflow_home/standalone_admin_password.txt
```

Или создай пользователя вручную:

```bash
airflow users create \
  --username admin --password admin \
  --firstname Admin --lastname Admin \
  --role Admin --email admin@example.com
```

### 8. Открыть UI

В обычном браузере Windows: `http://localhost:8080` (WSL2 автоматически
пробрасывает порты, ничего дополнительно настраивать не нужно).

Логин/пароль: `admin` / `admin`. Включи тумблер у DAG `mtr_procurement_etl` и
нажми **Trigger DAG**, чтобы запустить вручную, не дожидаясь расписания.

### 9. Остановить и перезапустить

Останавливается через `Ctrl+C` в терминале, где запущен `airflow standalone`.
Для повторного запуска в новом терминале — не забудь заново активировать
окружение и переменные:

```bash
cd ~/mtr
source .venv/bin/activate
source env.sh
airflow standalone
```

### 10. Где смотреть результаты

- **Отчёт по поставщикам**: `cat ~/mtr/data/reports/supplier_deviation_report_*.csv`
  (или открой в Excel/Google Sheets)
- **Сырые "выгрузки"**: `ls ~/mtr/data/raw/`
- **Хранилище (DWH)**: `sqlite3 ~/mtr/data/mtr_dwh.db`, внутри — `.tables`,
  `SELECT * FROM fact_purchase LIMIT 5;`. Для визуального просмотра удобен
  бесплатный **DB Browser for SQLite** (sqlitebrowser.org)
- **Логи каждого таска**: в Airflow UI → клик по таску → Logs

---

## Локальный запуск без Airflow (для быстрой проверки логики)

Если нужно просто прогнать код без оркестрации:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cd src
python generate_source_data.py   # сгенерировать выгрузку за сегодня
python extract.py                # проверить извлечение
python -c "from extract import extract_batch; from transform import transform; from load import load; load(transform(extract_batch()))"
python quality_checks.py
python report.py
```

## Тесты

```bash
pytest tests/ -v
```

---

## Известные грабли (и как мы их обошли)

При локальном запуске на Windows/WSL2 можно столкнуться со следующими
проблемами совместимости версий — они уже учтены в `requirements.txt` и коде,
но если решишь обновить зависимости, держи в уме:

- **Airflow 2.9.x требует SQLAlchemy 1.4.x.** Более новая SQLAlchemy 2.x
  ломает внутренний ORM Airflow (`MappedAnnotationError`). Держим версию
  `SQLAlchemy>=1.4.36,<2.0`.
- **pandas 3.x несовместим со связкой Airflow + SQLAlchemy 1.4.x** в части
  автоопределения типа подключения к БД (`'Engine'/'Connection' object has
  no attribute 'cursor'`). Держим `pandas>=2.0,<3.0`.
- Из-за этой же проблемы совместимости `src/load.py` и `src/report.py`
  **намеренно не используют** `pandas.to_sql` / `pandas.read_sql` — вместо
  этого запись и чтение идут напрямую через SQLAlchemy Core
  (см. `src/schema.py`). Это не временный обходной путь, а более
  предсказуемый способ работать с БД в дата-инженерных пайплайнах: схема
  управляется явно, а не выводится "магией" pandas.

## Возможные улучшения

- Заменить `SequentialExecutor` на `LocalExecutor`/`CeleryExecutor` для
  параллельного выполнения задач
- Добавить Slack/email-алерты на `on_failure_callback`
- Перевести трансформации на dbt поверх той же Postgres-схемы
- Инкрементальная загрузка по `export_batch_date` вместо полного чтения файла
  за каждый запуск
