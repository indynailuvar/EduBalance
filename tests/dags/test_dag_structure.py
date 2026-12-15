"""Static checks for EduBalance DAG definitions.

These tests use the Python AST so the DAG structure can be checked in the
lightweight development environment without importing an Airflow scheduler.
"""

import ast
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DAG_DIR = PROJECT_ROOT / "dags"


def load_dag_source(filename: str) -> ast.Module:
    """Parse a DAG file and return its abstract syntax tree."""

    dag_path = DAG_DIR / filename
    source = dag_path.read_text(encoding="utf-8")
    return ast.parse(source, filename=str(dag_path))


def find_dag_call(tree: ast.Module) -> ast.Call:
    """Find the DAG(...) constructor call in a DAG file."""

    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "DAG"
        ):
            return node

    raise AssertionError("DAG(...) constructor tidak ditemukan")


def keyword_value(call: ast.Call, name: str):
    """Return a literal value from a call keyword argument."""

    for keyword in call.keywords:
        if keyword.arg == name:
            return ast.literal_eval(keyword.value)

    raise AssertionError(f"Argument {name!r} tidak ditemukan")


def find_operator_tasks(tree: ast.Module) -> dict[str, ast.Call]:
    """Collect operator calls keyed by their task_id."""

    tasks = {}

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue

        operator_name = (
            node.func.id if isinstance(node.func, ast.Name) else None
        )
        if operator_name not in {"BashOperator", "PythonOperator"}:
            continue

        for keyword in node.keywords:
            if keyword.arg == "task_id":
                tasks[ast.literal_eval(keyword.value)] = node
                break

    return tasks


def flatten_dependency_chain(node: ast.AST) -> list[str]:
    """Flatten an Airflow ``task_a >> task_b >> task_c`` expression."""

    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.RShift):
        return (
            flatten_dependency_chain(node.left)
            + flatten_dependency_chain(node.right)
        )

    if isinstance(node, ast.Name):
        return [node.id]

    return []


def test_all_dag_files_have_valid_python_syntax():
    filenames = [
        "edubalance_pipeline.py",
        "edubalance_quality_gate_failure_test.py",
        "edubalance_retry_test.py",
    ]

    for filename in filenames:
        load_dag_source(filename)


def test_production_dag_metadata_and_schedule():
    tree = load_dag_source("edubalance_pipeline.py")
    dag_call = find_dag_call(tree)

    assert keyword_value(dag_call, "dag_id") == (
        "edubalance_education_pipeline"
    )
    assert keyword_value(dag_call, "schedule") == "0 6 * * 1"
    assert keyword_value(dag_call, "catchup") is False
    assert keyword_value(dag_call, "max_active_runs") == 1


def test_production_dag_has_all_tasks_in_dependency_order():
    tree = load_dag_source("edubalance_pipeline.py")
    tasks = find_operator_tasks(tree)

    expected_task_ids = [
        "ingest_source_data",
        "validate_source_data",
        "validation_quality_gate",
        "clean_education_data",
        "verify_cleaned_data",
        "reshape_education_data",
        "verify_transformation",
        "build_analytical_storage",
    ]
    assert list(tasks) == expected_task_ids

    dependency_expressions = [
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Expr)
        and isinstance(node.value, ast.BinOp)
        and isinstance(node.value.op, ast.RShift)
    ]
    assert len(dependency_expressions) == 1

    assert flatten_dependency_chain(dependency_expressions[0]) == [
        "ingestion",
        "validation",
        "quality_gate",
        "cleaning",
        "verify_cleaning",
        "transformation",
        "verify_transformation",
        "build_storage",
    ]


def test_retry_test_dag_is_manual_and_configures_one_retry():
    tree = load_dag_source("edubalance_retry_test.py")
    dag_call = find_dag_call(tree)
    tasks = find_operator_tasks(tree)

    assert keyword_value(dag_call, "dag_id") == "edubalance_retry_test"
    assert keyword_value(dag_call, "schedule") is None
    assert list(tasks) == ["simulate_failure_then_recover"]

    retry_count = next(
        ast.literal_eval(keyword.value)
        for keyword in tasks["simulate_failure_then_recover"].keywords
        if keyword.arg == "retries"
    )
    assert retry_count == 1


def test_quality_gate_failure_dag_has_failure_and_downstream_tasks():
    tree = load_dag_source("edubalance_quality_gate_failure_test.py")
    dag_call = find_dag_call(tree)
    tasks = find_operator_tasks(tree)

    assert keyword_value(dag_call, "dag_id") == (
        "edubalance_quality_gate_failure_test"
    )
    assert keyword_value(dag_call, "schedule") is None
    assert list(tasks) == [
        "quality_gate_should_fail",
        "downstream_should_not_execute",
    ]

    source = (DAG_DIR / "edubalance_quality_gate_failure_test.py").read_text(
        encoding="utf-8"
    )
    assert "Downstream task: UPSTREAM_FAILED" in source
