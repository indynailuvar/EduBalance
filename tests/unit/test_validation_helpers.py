from collections import defaultdict

import pandas as pd
import pytest

from src.validation.validate_raw_data import (
    add_issue,
    is_blank,
    summarize_issues,
)

# =====================================================
# TEST 1: BLANK VALUE CHECKING
# =====================================================

@pytest.mark.parametrize(
    "value",
    [
        None,
        pd.NA,
        float("nan"),
        "",
        " ",
        " NA ",
        "null",
        "None",
    ],
)
def test_is_blank_detects_empty_values(value):
    assert is_blank(value) is True


def test_is_blank_does_not_treat_zero_as_empty():
    assert is_blank(0) is False


def test_is_blank_does_not_treat_normal_text_as_empty():
    assert is_blank("Surabaya") is False


# =====================================================
# TEST 2: ADD ISSUE
# =====================================================

def test_add_issue_records_problem():
    container = defaultdict(list)

    add_issue(
        container,
        0,
        "Nilai kosong: sd_murid",
    )

    assert container[0] == [
        "Nilai kosong: sd_murid"
    ]


def test_add_issue_appends_multiple_problems():
    container = defaultdict(list)

    add_issue(container, 0, "Nilai kosong: sd_murid")
    add_issue(container, 0, "Format perlu diperiksa: sd_guru")

    assert len(container[0]) == 2
    assert "Nilai kosong: sd_murid" in container[0]
    assert "Format perlu diperiksa: sd_guru" in container[0]


# =====================================================
# TEST 3: ISSUE SUMMARY
# =====================================================

def test_summarize_issues_counts_categories():
    issue_lists = [
        [
            "Nilai kosong: sd_murid",
            "Format perlu diperiksa: sd_guru",
        ],
        [
            "Nilai kosong: smp_murid",
        ],
        [],
    ]

    result = summarize_issues(issue_lists)

    assert dict(result) == {
        "Nilai kosong": 2,
        "Format perlu diperiksa": 1,
    }


def test_summarize_issues_handles_empty_input():
    result = summarize_issues([])

    assert dict(result) == {}


def test_summarize_issues_handles_rows_without_problems():
    issue_lists = [[], [], []]

    result = summarize_issues(issue_lists)

    assert dict(result) == {}
