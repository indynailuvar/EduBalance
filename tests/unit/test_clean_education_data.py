import pandas as pd
import pytest

from src.transformation.clean_education_data import (
    calculate_ratio,
    is_blank,
    parse_count,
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
    assert is_blank("0") is False


# =====================================================
# TEST 2: COUNT PARSING
# =====================================================

def test_parse_count_normal_integer():
    result, issue = parse_count(
        "1500", "sd_murid", "2023", "Juni"
    )

    assert result == 1500
    assert issue is None


def test_parse_count_normalizes_june_2022_student_value():
    result, issue = parse_count(
        "1.234", "sd_murid", "2022", "Juni"
    )

    assert result == 1234
    assert issue is not None
    assert "Normalisasi" in issue


def test_parse_count_does_not_normalize_other_period():
    result, issue = parse_count(
        "1.234", "sd_murid", "2023", "Juni"
    )

    assert pd.isna(result)
    assert issue is not None
    assert "Format perlu diperiksa" in issue


def test_parse_count_rejects_negative_value():
    result, issue = parse_count(
        "-10", "sd_murid", "2023", "Juni"
    )

    assert pd.isna(result)
    assert issue is not None
    assert "Nilai negatif" in issue


def test_parse_count_handles_blank_value():
    result, issue = parse_count(
        "", "sd_murid", "2023", "Juni"
    )

    assert pd.isna(result)
    assert issue is not None
    assert "Nilai kosong" in issue


# =====================================================
# TEST 3: STUDENT-TEACHER RATIO
# =====================================================

def test_calculate_ratio():
    result = calculate_ratio(25, 5)

    assert result == 5.0


def test_calculate_ratio_uses_round_half_up():
    result = calculate_ratio(1, 8)

    assert result == 0.13
