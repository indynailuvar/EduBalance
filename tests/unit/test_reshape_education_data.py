import pandas as pd
import pytest

from src.transformation.reshape_education_data import (
    EDUCATION_LEVELS,
    IDENTITY_COLUMNS,
    convert_integer,
    convert_numeric,
    transform_to_long,
)


def build_sample_wide_data():
    """Membuat satu baris data wide untuk pengujian."""

    data = {
        column: [None]
        for column in IDENTITY_COLUMNS
    }

    data.update({
        "source_row_number": [1],
        "kode_provinsi": ["35"],
        "nama_provinsi": ["Jawa Timur"],
        "kode_kota": ["3578"],
        "nama_kota": ["Surabaya"],
        "kode_kecamatan_kemendagri": ["357801"],
        "kode_kecamatan_bps": ["3578010"],
        "kecamatan": ["Kecamatan Contoh"],
        "kecamatan_bersih": ["Kecamatan Contoh"],
        "periode": ["Juni"],
        "tahun": ["2023"],
        "cleaning_notes": [""],
    })

    for level in EDUCATION_LEVELS:
        code = level["code"]

        data.update({
            f"{code}_sekolah": [10],
            f"{code}_murid": [100],
            f"{code}_guru": [5],
            f"{code}_sekolah_bersih": [10],
            f"{code}_murid_bersih": [100],
            f"{code}_guru_bersih": [5],
            f"{code}_rasio_sumber": [20.0],
            f"{code}_rasio_hitung": [20.0],
        })

    return pd.DataFrame(data)


# =====================================================
# TEST 1: NUMERIC CONVERSION
# =====================================================

def test_convert_numeric_accepts_valid_values():
    series = pd.Series(["10", "20.5", None])

    result = convert_numeric(series, "jumlah_murid")

    assert result.iloc[0] == 10
    assert result.iloc[1] == 20.5
    assert pd.isna(result.iloc[2])


def test_convert_numeric_rejects_invalid_values():
    series = pd.Series(["10", "abc"])

    with pytest.raises(ValueError, match="nonnumerik"):
        convert_numeric(series, "jumlah_murid")


# =====================================================
# TEST 2: INTEGER CONVERSION
# =====================================================

def test_convert_integer_preserves_zero_and_missing_values():
    series = pd.Series(["10", "0", None])

    result = convert_integer(series, "jumlah_murid")

    assert str(result.dtype) == "Int64"
    assert result.iloc[0] == 10
    assert result.iloc[1] == 0
    assert pd.isna(result.iloc[2])


def test_convert_integer_rejects_fractional_values():
    series = pd.Series(["10", "20.5"])

    with pytest.raises(ValueError, match="nilai desimal"):
        convert_integer(series, "jumlah_murid")


# =====================================================
# TEST 3: WIDE TO LONG TRANSFORMATION
# =====================================================

def test_transform_to_long_creates_four_rows():
    wide = build_sample_wide_data()

    result = transform_to_long(wide)

    assert len(result) == 4
    assert result["jenjang_pendidikan_kode"].nunique() == 4


def test_transform_to_long_preserves_level_order():
    wide = build_sample_wide_data()

    result = transform_to_long(wide)

    expected_codes = [
        level["code"]
        for level in EDUCATION_LEVELS
    ]

    assert result["jenjang_pendidikan_kode"].tolist() == (
        expected_codes
    )


def test_transform_to_long_preserves_identity():
    wide = build_sample_wide_data()

    result = transform_to_long(wide)

    assert result["source_row_number"].nunique() == 1
    assert (result["kecamatan"] == "Kecamatan Contoh").all()
    assert (result["tahun"] == "2023").all()


def test_transform_to_long_preserves_zero_values():
    wide = build_sample_wide_data()

    wide.loc[0, "sd_murid_bersih"] = 0
    wide.loc[0, "sd_guru_bersih"] = 0
    wide.loc[0, "sd_rasio_hitung"] = None

    result = transform_to_long(wide)

    sd_data = result[
        result["jenjang_pendidikan_kode"] == "sd"
    ].iloc[0]

    assert sd_data["jumlah_murid"] == 0
    assert sd_data["jumlah_guru"] == 0
    assert pd.isna(sd_data["rasio_murid_guru_hitung"])


# =====================================================
# TEST 4: INPUT VALIDATION
# =====================================================

def test_transform_to_long_rejects_duplicate_source_rows():
    wide = build_sample_wide_data()

    duplicated = pd.concat(
        [wide, wide],
        ignore_index=True,
    )

    with pytest.raises(ValueError, match="tidak unik"):
        transform_to_long(duplicated)


def test_transform_to_long_rejects_missing_identity_column():
    wide = build_sample_wide_data()

    wide = wide.drop(columns=["kecamatan"])

    with pytest.raises(ValueError, match="identitas"):
        transform_to_long(wide)



def test_transform_to_long_rejects_missing_level_column():
    wide = build_sample_wide_data()

    wide = wide.drop(columns=["mts_rasio_hitung"])

    with pytest.raises(ValueError, match="MTS tidak ditemukan"):
        transform_to_long(wide)
