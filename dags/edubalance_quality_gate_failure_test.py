
import pendulum

from airflow.sdk import DAG
from airflow.providers.standard.operators.bash import BashOperator
from src.utils.airflow_monitoring import (
    record_task_failure,
)

PROJECT_DIR = "/opt/airflow"

TEST_REJECTED_FILE = (
    "/opt/airflow/data/quarantine/"
    "validation_rejected_test.csv"
)


with DAG(
    dag_id="edubalance_quality_gate_failure_test",

    description=(
        "Test that rejected data stops downstream "
        "tasks through the Airflow quality gate."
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
        "quality-gate",
        "failure-test"
    ],

    doc_md="""
    # EduBalance Quality Gate Failure Test

    This isolated DAG tests whether the quality gate
    prevents downstream execution when rejected rows exist.

    Expected result:
    - Quality gate task: FAILED
    - Downstream task: SKIPPED
    - DAG Run: FAILED

    This test does not modify the production dataset.
    """
) as dag:

    quality_gate_test = BashOperator(
        task_id="quality_gate_should_fail",

        bash_command=(
            "python -u "
            "src/validation/check_validation_quality_gate.py"
        ),

        cwd=PROJECT_DIR,

        env={
            "EDUBALANCE_REJECTED_FILE": TEST_REJECTED_FILE
        },

        append_env=True,
        do_xcom_push=False,
        retries=0,

         on_failure_callback=record_task_failure,
    )

    downstream_test = BashOperator(
        task_id="downstream_should_be_skipped",

        bash_command=(
            "echo 'This task should not execute.'"
        ),

        cwd=PROJECT_DIR,
        do_xcom_push=False,
        retries=0,
    )

    quality_gate_test >> downstream_test
