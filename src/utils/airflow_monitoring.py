
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import json
import logging


# =====================================================
# PROJECT CONFIGURATION
# =====================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

REPORTS_DIR = PROJECT_ROOT / "reports"

FAILURE_LOG_FILE = (
    REPORTS_DIR / "airflow_failures.jsonl"
)

LOGGER = logging.getLogger(__name__)


# =====================================================
# INTERNAL EVENT LOGGER
# =====================================================

def _record_task_event(
    context: dict[str, Any],
    event_type: str,
) -> None:
    """
    Mencatat event kegagalan atau retry task Airflow.

    Output disimpan dalam format JSON Lines
    agar setiap event dapat ditelusuri secara terpisah.
    """

    task_instance = (
        context.get("task_instance")
        or context.get("ti")
    )

    dag_run = context.get("dag_run")
    dag = context.get("dag")
    exception = context.get("exception")

    record = {
        "event_type": event_type,

        "timestamp_utc": (
            datetime.now(timezone.utc).isoformat()
        ),

        "dag_id": (
            getattr(task_instance, "dag_id", None)
            or getattr(dag, "dag_id", None)
        ),

        "task_id": getattr(
            task_instance,
            "task_id",
            None,
        ),

        "run_id": (
            getattr(task_instance, "run_id", None)
            or getattr(dag_run, "run_id", None)
            or context.get("run_id")
        ),

        "try_number": getattr(
            task_instance,
            "try_number",
            None,
        ),

        "exception": (
            str(exception)
            if exception is not None
            else None
        ),
    }

    try:
        REPORTS_DIR.mkdir(
            parents=True,
            exist_ok=True,
        )

        with FAILURE_LOG_FILE.open(
            "a",
            encoding="utf-8",
        ) as file:

            file.write(
                json.dumps(
                    record,
                    ensure_ascii=False,
                    default=str,
                )
                + "\n"
            )

        log_message = json.dumps(
            record,
            ensure_ascii=False,
            default=str,
        )

        if event_type == "task_failure":
            LOGGER.error(
                "EDUBALANCE_TASK_FAILURE: %s",
                log_message,
            )
        else:
            LOGGER.warning(
                "EDUBALANCE_TASK_RETRY: %s",
                log_message,
            )

    except Exception:
        # Jangan sampai kegagalan pencatatan
        # menutupi error asli dari task Airflow.
        LOGGER.exception(
            "Gagal menyimpan monitoring event EduBalance."
        )


# =====================================================
# AIRFLOW CALLBACKS
# =====================================================

def record_task_failure(
    context: dict[str, Any],
) -> None:
    """
    Callback ketika task gagal secara final.
    """

    _record_task_event(
        context,
        event_type="task_failure",
    )


def record_task_retry(
    context: dict[str, Any],
) -> None:
    """
    Callback ketika task memasuki status retry.
    """

    _record_task_event(
        context,
        event_type="task_retry",
    )
