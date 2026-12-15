import pandas as pd
import pytest

from src.validation import validate_raw_data as validation


def build_valid_row(region_number, region_name):
    """Membuat satu baris data sintetis yang valid."""

    row = {
        "kode_provinsi": "35",
        "nama_provinsi": "JAWA TIMUR",
        "kode_kota": "3578",
        "nama_kota": "KOTA SURABAYA",
        "kode_kecamatan_kemendagri": f"35780{region_number}",
        "kode_kecamatan_bps": f"35780{region_number}0",
        "kecamatan": region_name,
        "periode": "Juni",
        "tahun": "2023",
    }

    for level in validation.LEVELS:
        row.update({
            f"{level}_sekolah": "10",
            f"{level}_murid": "100",
            f"{level}_guru": "5",
            f"{level}_rasio": "20",
        })

    return row


def prepare_validation_run(tmp_path, monkeypatch, rows):
    """Menyiapkan input dan output sementara untuk pengujian."""

    landing_dir = tmp_path / "landing"
    processed_dir = tmp_path / "processed"
    quarantine_dir = tmp_path / "quarantine"
    reports_dir = tmp_path / "reports"

    landing_dir.mkdir(parents=True)

    source_file = landing_dir / "education_source.csv"

    pd.DataFrame(rows).to_csv(
        source_file,
        index=False,
        sep=";",
        encoding="utf-8-sig",
    )

    # Mengarahkan semua input/output ke temporary directory.
    monkeypatch.setattr(
        validation, "DATA_FILE", source_file
    )
    monkeypatch.setattr(
        validation, "PROCESSED_DIR", processed_dir
    )
    monkeypatch.setattr(
        validation, "QUARANTINE_DIR", quarantine_dir
    )
    monkeypatch.setattr(
        validation, "REPORTS_DIR", reports_dir
    )

    validation.main()

    return processed_dir, quarantine_dir


# =====================================================
# TEST 1: VALID, REVIEW, AND REJECTED CLASSIFICATION
# =====================================================

def test_validation_classifies_data_correctly(
    tmp_path,
    monkeypatch,
):
    valid_row = build_valid_row(1, "KECAMATAN SATU")

    review_row = build_valid_row(2, "KECAMATAN DUA")
    review_row["sd_rasio"] = "120"

    rejected_row = build_valid_row(3, "KECAMATAN TIGA")
    rejected_row["sd_murid"] = "-5"

    processed_dir, quarantine_dir = prepare_validation_run(
        tmp_path,
        monkeypatch,
        [valid_row, review_row, rejected_row],
    )

    valid = pd.read_csv(
        processed_dir / "validation_pass.csv",
        sep=";",
        dtype="string",
    )

    review = pd.read_csv(
        quarantine_dir / "validation_review.csv",
        sep=";",
        dtype="string",
    )

    rejected = pd.read_csv(
        quarantine_dir / "validation_rejected.csv",
        sep=";",
        dtype="string",
    )

    assert len(valid) == 1
    assert len(review) == 1
    assert len(rejected) == 1

    assert valid["validation_status"].iloc[0] == "VALID"
    assert review["validation_status"].iloc[0] == "REVIEW"
    assert rejected["validation_status"].iloc[0] == "REJECTED"

    assert "Skala rasio perlu diperiksa" in (
        review["review_notes"].iloc[0]
    )

    assert "Nilai negatif" in (
        rejected["validation_errors"].iloc[0]
    )


# =====================================================
# TEST 2: MISSING SOURCE FILE
# =====================================================

def test_validation_raises_error_when_source_missing(
    tmp_path,
    monkeypatch,
):
    missing_file = tmp_path / "missing" / "source.csv"

    monkeypatch.setattr(
        validation, "DATA_FILE", missing_file
    )

    with pytest.raises(FileNotFoundError):
        validation.main()
