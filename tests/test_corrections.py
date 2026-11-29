import json
import pytest

from lotto_lab.corrections import (
    load_corrections,
    validate_corrections,
    get_verified_corrections,
    validate_statuses,
    validate_required_fields,
    validate_unique_ids,
    validate_field_values,
    validate_date_value,
    validate_correction_target,
)


@pytest.fixture
def valid_correction():
    return {
        "id": "TEST-001",
        "game": "Western 649",
        "field": "draw_date",
        "original_value": "2025-01-02",
        "proposed_value": "2025-01-01",
        "reason": "Test correction",
        "source": "Test source",
        "evidence": "Synthetic test evidence",
        "status": "verified",
    }

# JSON Loader test
def test_load_corrections(tmp_path):
    sample = [
        {"id": "TEST-001", "status": "suspected"}
    ]

    file_path = tmp_path / "corrections.json"
    file_path.write_text(
        json.dumps(sample),
        encoding="utf-8",
    )

    result = load_corrections(file_path)

    assert result == sample


# Verified Corrections test
def test_get_verified_corrections():
    corrections = [
        {"id": "TEST-001", "status": "suspected"},
        {"id": "TEST-002", "status": "verified"},
        {"id": "TEST-003", "status": "unresolved"},
    ]

    result = get_verified_corrections(corrections)

    assert result == [
        {"id": "TEST-002", "status": "verified"}
    ]


# Validation test
def test_validate_statuses_valid():
    corrections = [
        {"id": "TEST-001", "status": "verified"}
    ]

    assert validate_statuses(corrections) is None


def test_validate_statuses_missing_status():
    corrections = [
        {"id": "TEST-002"}
    ]

    with pytest.raises(ValueError, match="Missing status"):
        validate_statuses(corrections)


def test_validate_statuses_invalid_status():
    corrections = [
        {"id": "TEST-003", "status": "verifed"}
    ]

    with pytest.raises(ValueError, match="Invalid status"):
        validate_statuses(corrections)


# Required Fields Test
def test_validate_required_fields_valid(valid_correction):
    assert validate_required_fields(valid_correction) is None


def test_validate_required_fields_missing(valid_correction):
    del valid_correction["evidence"]

    with pytest.raises(ValueError, match="Missing required fields"):
        validate_required_fields(valid_correction)


# Duplicate ID Test
def test_validate_unique_ids_valid():
    corrections = [
        {"id": "TEST-001"},
        {"id": "TEST-002"},
    ]

    assert validate_unique_ids(corrections) is None


def test_validate_unique_ids_duplicate():
    corrections = [
        {"id": "TEST-001"},
        {"id": "TEST-001"},
    ]

    with pytest.raises(ValueError, match="Duplicate correction IDs"):
        validate_unique_ids(corrections)


# Integrated Validation Test 
def test_validate_corrections_valid(valid_correction):
    assert validate_corrections([valid_correction]) is None


def test_validate_corrections_invalid(valid_correction):
    del valid_correction["game"]

    with pytest.raises(ValueError, match="Missing required fields"):
        validate_corrections([valid_correction])


# Field Value Validation Test
def test_validate_field_values_valid(valid_correction):
    assert validate_field_values(valid_correction) is None


@pytest.mark.parametrize(
    "value, expected_error",
    [
        (123, "Invalid value type"),
        (None, "Invalid value type"),
        ("", "Empty value"),
        ("   ", "Empty value"),
    ],
)
def test_validate_field_values_invalid(
    valid_correction, value, expected_error
):
    valid_correction["reason"] = value

    with pytest.raises(ValueError, match=expected_error):
        validate_field_values(valid_correction)


# Date Value Validation Test
@pytest.mark.parametrize(
    "value",
    [
        "2025-01-01",
        "2024-02-29",
    ],
)
def test_validate_date_value_valid(value):
    assert validate_date_value(value) is None


@pytest.mark.parametrize(
    "value, expected_error",
    [
        ("2025-02-30", "Invalid date value"),
        ("2025-02-29", "Invalid date value"),
        ("2025-1-1", "Invalid date format"),
        ("hello", "Invalid date value"),
    ],
)
def test_validate_date_value_invalid(value, expected_error):
    with pytest.raises(ValueError, match=expected_error):
        validate_date_value(value)


# Correction Target Validation Test
def test_validate_correction_target_valid(valid_correction):
    assert validate_correction_target(valid_correction) is None


@pytest.mark.parametrize(
    "field, value, expected_error",
    [
        ("field", "game", "Unsupported correction field"),
        ("proposed_value", "2025-02-30", "Invalid date value"),
        ("original_value", "2025-13-01", "Invalid date value"),
        (
            "proposed_value",
            "2025-01-02",
            "Original and proposed values are identical",
        ),
    ],
)
def test_validate_correction_target_invalid(
    valid_correction, field, value, expected_error
):
    valid_correction[field] = value

    with pytest.raises(ValueError, match=expected_error):
        validate_correction_target(valid_correction)


# Integrated Validation Test
@pytest.mark.parametrize(
    "corrections, expected_error",
    [
        ({}, "Corrections must be a list"),
        (["TEST-001"], "Correction must be a dictionary"),
    ],
)
def test_validate_corrections_invalid_structure(
    corrections, expected_error
):
    with pytest.raises(ValueError, match=expected_error):
        validate_corrections(corrections)


def test_validate_corrections_empty():
    assert validate_corrections([]) is None


def test_validate_corrections_duplicate(valid_correction):
    corrections = [
        valid_correction,
        valid_correction.copy(),
    ]

    with pytest.raises(ValueError, match="Duplicate correction IDs"):
        validate_corrections(corrections)

