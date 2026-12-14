
from datetime import timedelta

import pendulum

from airflow.sdk import DAG
from airflow.providers.standard.operators.python import PythonOperator
from src.utils.airflow_monitoring import (
    record_task_failure,
    record_task_retry,
)

# =====================================================
# SIMULATED FAILURE FUNCTION
# =====================================================

def fail_once_then_succeed(ti):
    """
    Simulasi kegagalan pada percobaan pertama.
    Percobaan kedua akan berhasil.
    """

    attempt = ti.try_number

    print(f"Current attempt: {attempt}")

    if attempt == 1:
        print("SIMULATED FAILURE: intentional first-attempt failure.")

        raise RuntimeError(
            "Simulasi kegagalan untuk menguji mekanisme retry Airflow."
        )

    print("RETRY SUCCESS: task berhasil pada percobaan ulang.")


# =====================================================
# TEST DAG
# =====================================================

with DAG(
    dag_id="edubalance_retry_test",

    description=(
        "DAG khusus untuk menguji mekanisme "
        "failure handling dan retry EduBalance."
    ),

    schedule=None,

    start_date=pendulum.datetime(
        2026, 12, 13, 0, 0,
        tz="Asia/Jakarta"
    ),

    catchup=False,
    max_active_runs=1,

    tags=[
        "edubalance",
        "testing",
        "retry"
    ],

    doc_md="""
    # EduBalance Retry Test

    DAG ini digunakan untuk menguji mekanisme retry Airflow.

    - Percobaan pertama sengaja dibuat gagal.
    - Airflow melakukan satu kali retry.
    - Percobaan kedua diharapkan berhasil.

    DAG ini tidak mengubah dataset atau database utama.
    """
) as dag:

    retry_test_task = PythonOperator(
    task_id="simulate_failure_then_recover",
    python_callable=fail_once_then_succeed,

    retries=1,
    retry_delay=timedelta(seconds=30),

    on_retry_callback=record_task_retry,
    on_failure_callback=record_task_failure,
)
