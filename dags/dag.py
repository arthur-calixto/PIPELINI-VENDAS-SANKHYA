from datetime import datetime, timedelta
from airflow.sdk import dag, task
import sys

sys.path.insert(0, "/opt/airflow/src")

from extract_data import extract_sankhya_data
from transform_data import transform_sankhya_data
from load_data import load_sankhya_data


@dag(
    dag_id="sankhya_etl_pipeline",
    default_args={
        "owner": "airflow",
        "depends_on_past": False,
        "retries": 2,
        "retry_delay": timedelta(minutes=5),
    },
    description="Pipeline ETL - Vendas Sankhya",
    schedule="0 2 * * *",
    start_date=datetime(2026, 2, 7),
    catchup=False,
    tags=["Sankhya", "etl", "vendas"],
)
def sankhya_pipeline():

    @task
    def extract():
        extract_sankhya_data()

    @task
    def transform():
        transform_sankhya_data()

    @task
    def load():
        load_sankhya_data()

    extract() >> transform() >> load()


sankhya_pipeline()