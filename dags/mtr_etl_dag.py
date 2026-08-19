"""
DAG: ежедневный ETL-пайплайн по заявкам на закуп МТР.

Extract -> Transform -> Load -> Data Quality Checks -> Report

PYTHONPATH внутри контейнера настроен на /opt/airflow/src (см. docker-compose.yml),
поэтому модули src/ импортируются напрямую по имени.
"""
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator

default_args = {
    "owner": "data-engineering",
    "retries": 2,
    "retry_delay": timedelta(minutes=3),
}


def _generate_task(**context):
    from generate_source_data import save_batch
    path = save_batch(batch_date=context["logical_date"])
    print(f"Сгенерирована выгрузка: {path}")


def _extract_task(**context):
    from extract import extract_batch
    df = extract_batch(batch_date=context["logical_date"])
    context["ti"].xcom_push(key="rows_extracted", value=len(df))
    print(f"Извлечено строк: {len(df)}")


def _transform_and_load_task(**context):
    from extract import extract_batch
    from transform import transform
    from load import load

    df = extract_batch(batch_date=context["logical_date"])
    result = transform(df)
    stats = load(result)
    print(f"Отброшено некорректных строк: {result['rows_dropped']}")
    print(f"Загружено: {stats}")


def _quality_checks_task(**context):
    from quality_checks import run_quality_checks
    run_quality_checks()


def _report_task(**context):
    from report import build_supplier_report
    report_df = build_supplier_report()
    print(report_df.to_string())


with DAG(
    dag_id="mtr_procurement_etl",
    description="Ежедневный ETL по заявкам на закуп МТР: extract -> transform -> load -> DQ checks -> report",
    default_args=default_args,
    schedule_interval="@daily",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=["etl", "procurement", "mtr", "portfolio"],
) as dag:

    generate = PythonOperator(
        task_id="generate_source_export",
        python_callable=_generate_task,
    )

    extract = PythonOperator(
        task_id="extract",
        python_callable=_extract_task,
    )

    transform_and_load = PythonOperator(
        task_id="transform_and_load",
        python_callable=_transform_and_load_task,
    )

    quality_checks = PythonOperator(
        task_id="quality_checks",
        python_callable=_quality_checks_task,
    )

    report = PythonOperator(
        task_id="build_supplier_report",
        python_callable=_report_task,
    )

    generate >> extract >> transform_and_load >> quality_checks >> report
