
from datetime import timedelta

import pendulum

from airflow.sdk import DAG
from airflow.providers.standard.operators.bash import BashOperator
from src.utils.airflow_monitoring import (
    record_task_failure,
    record_task_retry,
)


# =====================================================
# PROJECT CONFIGURATION
# =====================================================

PROJECT_DIR = "/opt/airflow"

DEFAULT_ARGS = {
    "owner": "edubalance",
    "retries": 1,
    "retry_delay": timedelta(minutes=2),

    # Monitoring callbacks
    "on_failure_callback": record_task_failure,
    "on_retry_callback": record_task_retry,
}


# =====================================================
# DAG DEFINITION
# =====================================================

with DAG(
    dag_id="edubalance_education_pipeline",
    description=(
        "End-to-end data processing pipeline "
        "for Education Distribution and Student-Teacher "
        "Ratio Analytics."
    ),

    # Jadwal setiap hari Senin pukul 06.00 WIB
    schedule="0 6 * * 1",

    start_date=pendulum.datetime(
    2026, 12, 13, 0, 0, tz="Asia/Jakarta"
    ),

    catchup=False,
    max_active_runs=1,

    default_args=DEFAULT_ARGS,

    tags=[
        "edubalance",
        "education",
        "data-pipeline",
    ],

    doc_md="""
    # EduBalance Data Pipeline

    Pipeline ini mengolah dataset sekolah, murid, guru,
    dan rasio murid-guru berdasarkan kecamatan di Surabaya.

    ## Tahapan

    1. Data ingestion
    2. Data validation
    3. Data cleaning
    4. Post-cleaning verification
    5. Data transformation
    6. Transformation verification
    7. Analytical storage menggunakan DuckDB

    Sumber data berasal dari file CSV lokal.
    """
) as dag:

    # =================================================
    # TASK 1: DATA INGESTION
    # =================================================

    ingestion = BashOperator(
        task_id="ingest_source_data",
        bash_command=(
            "python -u src/ingestion/ingest_education_data.py"
        ),
        cwd=PROJECT_DIR,
        do_xcom_push=False,
    )


    # =================================================
    # TASK 2: DATA VALIDATION
    # =================================================

    validation = BashOperator(
        task_id="validate_source_data",
        bash_command=(
            "python -u src/validation/validate_raw_data.py"
        ),
        cwd=PROJECT_DIR,
        do_xcom_push=False,
    )

    # =================================================
    # TASK 3: VALIDATION QUALITY GATE
    # =================================================

    quality_gate = BashOperator(
        task_id="validation_quality_gate",
        bash_command=(
            "python -u src/validation/check_validation_quality_gate.py"
        ),
        cwd=PROJECT_DIR,
        do_xcom_push=False,
    )

    # =================================================
    # TASK 3: DATA CLEANING
    # =================================================

    cleaning = BashOperator(
        task_id="clean_education_data",
        bash_command=(
            "python -u src/transformation/clean_education_data.py"
        ),
        cwd=PROJECT_DIR,
        do_xcom_push=False,
    )


    # =================================================
    # TASK 4: VERIFY CLEANED DATA
    # =================================================

    verify_cleaning = BashOperator(
        task_id="verify_cleaned_data",
        bash_command=(
            "python -u src/validation/verify_cleaned_data.py"
        ),
        cwd=PROJECT_DIR,
        do_xcom_push=False,
    )


    # =================================================
    # TASK 5: DATA TRANSFORMATION
    # =================================================

    transformation = BashOperator(
        task_id="reshape_education_data",
        bash_command=(
            "python -u src/transformation/reshape_education_data.py"
        ),
        cwd=PROJECT_DIR,
        do_xcom_push=False,
    )


    # =================================================
    # TASK 6: VERIFY TRANSFORMATION
    # =================================================

    verify_transformation = BashOperator(
        task_id="verify_transformation",
        bash_command=(
            "python -u src/validation/verify_transformation.py"
        ),
        cwd=PROJECT_DIR,
        do_xcom_push=False,
    )


    # =================================================
    # TASK 7: BUILD ANALYTICAL STORAGE
    # =================================================

    build_storage = BashOperator(
        task_id="build_analytical_storage",
        bash_command=(
            "python -u src/analytics/build_analytical_storage.py"
        ),
        cwd=PROJECT_DIR,
        do_xcom_push=False,
    )


    # =================================================
    # TASK DEPENDENCIES
    # =================================================

    (
        ingestion
    >> validation
    >> quality_gate
    >> cleaning
    >> verify_cleaning
    >> transformation
    >> verify_transformation
    >> build_storage
    )
