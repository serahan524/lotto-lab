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
    apply_corrections,
    find_matching_draws,
    validate_unique_correction_targets,
    validate_unique_correction_destinations,
    validate_no_chained_corrections,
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


@pytest.fixture
def sample_draw():
    return {
        "game": "Western 649",
        "draw_date": "2025-01-02",
        "numbers": [7, 14, 22, 38, 47, 49],
        "bonus": 3,
        "source": "Test source",
    }


def test_find_matching_draws(
    sample_draw, valid_correction
):
    result = find_matching_draws(
        [sample_draw], valid_correction
    )

    assert result == [sample_draw]


@pytest.mark.parametrize(
    "field, value",
    [
        ("game", "Lotto Max"),
        ("source", "Website"),
        ("draw_date", "2025-01-04"),
    ],
)
def test_find_matching_draws_no_match(
    sample_draw, valid_correction, field, value
):
    sample_draw[field] = value

    result = find_matching_draws(
        [sample_draw], valid_correction
    )

    assert result == []


def test_apply_verified_correction(
    sample_draw, valid_correction
):
    result = apply_corrections(
        [sample_draw], [valid_correction]
    )

    assert (
        result["corrected_draws"][0]["draw_date"]
        == "2025-01-01"
    )
    assert result["applied_corrections"] == ["TEST-001"]
    assert result["unmatched_corrections"] == []


@pytest.mark.parametrize(
    "status",
    [
        "detected",
        "suspected",
        "corrected",
        "unresolved",
    ],
)
def test_apply_non_verified_correction(
    sample_draw, valid_correction, status
):
    valid_correction["status"] = status

    result = apply_corrections(
        [sample_draw], [valid_correction]
    )

    assert result["corrected_draws"] == [sample_draw]
    assert result["applied_corrections"] == []
    assert result["unmatched_corrections"] == []
    assert result["audit_trail"] == []


def test_apply_unmatched_correction(
    sample_draw, valid_correction
):
    sample_draw["draw_date"] = "2025-01-04"

    result = apply_corrections(
        [sample_draw], [valid_correction]
    )

    assert result["corrected_draws"] == [sample_draw]
    assert result["applied_corrections"] == []
    assert result["unmatched_corrections"] == ["TEST-001"]


def test_apply_corrections_preserves_original(
    sample_draw, valid_correction
):
    result = apply_corrections(
        [sample_draw], [valid_correction]
    )

    assert sample_draw["draw_date"] == "2025-01-02"

    assert (
        result["corrected_draws"][0]["draw_date"]
        == "2025-01-01"
    )


def test_apply_corrections_deep_copy(
    sample_draw, valid_correction
):
    result = apply_corrections(
        [sample_draw], [valid_correction]
    )

    result["corrected_draws"][0]["numbers"].append(1)

    assert sample_draw["numbers"] == [
        7, 14, 22, 38, 47, 49
    ]


def test_duplicate_correction_targets(valid_correction):
    duplicate = valid_correction.copy()
    duplicate["id"] = "TEST-002"
    duplicate["proposed_value"] = "2025-01-04"

    with pytest.raises(
        ValueError, match="Duplicate correction targets"
    ):
        validate_unique_correction_targets(
            [valid_correction, duplicate]
        )


def test_duplicate_correction_destinations(valid_correction):
    duplicate = valid_correction.copy()
    duplicate["id"] = "TEST-002"
    duplicate["original_value"] = "2025-01-04"

    with pytest.raises(
        ValueError, match="Duplicate correction destinations"
    ):
        validate_unique_correction_destinations(
            [valid_correction, duplicate]
        )


def test_chained_corrections(valid_correction):
    chained = valid_correction.copy()
    chained["id"] = "TEST-002"
    chained["original_value"] = "2025-01-01"
    chained["proposed_value"] = "2025-01-04"

    with pytest.raises(
        ValueError, match="Chained corrections detected"
    ):
        validate_no_chained_corrections(
            [valid_correction, chained]
        )


def test_apply_ambiguous_target(
    sample_draw, valid_correction
):
    duplicate = sample_draw.copy()

    with pytest.raises(
        ValueError, match="Ambiguous correction target"
    ):
        apply_corrections(
            [sample_draw, duplicate],
            [valid_correction]
        )


@pytest.mark.parametrize(
    "source",
    ["Test source", "Website"],
)
def test_apply_destination_conflict(
    sample_draw, valid_correction, source
):
    existing_draw = sample_draw.copy()
    existing_draw["draw_date"] = "2025-01-01"
    existing_draw["source"] = source

    with pytest.raises(
        ValueError, match="Correction conflict"
    ):
        apply_corrections(
            [sample_draw, existing_draw],
            [valid_correction]
        )


@pytest.mark.parametrize(
    "original, proposed, expected_error",
    [
        (
            "2025-01-02",
            "2025-01-04",
            "Duplicate correction targets",
        ),
        (
            "2025-01-04",
            "2025-01-01",
            "Duplicate correction destinations",
        ),
        (
            "2025-01-01",
            "2025-01-04",
            "Chained corrections detected",
        ),
    ],
)
def test_apply_verified_rule_conflicts(
    sample_draw,
    valid_correction,
    original,
    proposed,
    expected_error,
):
    duplicate = valid_correction.copy()
    duplicate["id"] = "TEST-002"
    duplicate["original_value"] = original
    duplicate["proposed_value"] = proposed

    with pytest.raises(ValueError, match=expected_error):
        apply_corrections(
            [sample_draw],
            [valid_correction, duplicate]
        )


def test_apply_suspected_conflict_allowed(
    sample_draw, valid_correction
):
    duplicate = valid_correction.copy()
    duplicate["id"] = "TEST-002"
    duplicate["proposed_value"] = "2025-01-04"
    duplicate["status"] = "suspected"

    result = apply_corrections(
        [sample_draw],
        [valid_correction, duplicate]
    )

    assert result["applied_corrections"] == ["TEST-001"]
    assert result["unmatched_corrections"] == []
    assert (
        result["corrected_draws"][0]["draw_date"]
        == "2025-01-01"
    )


def test_apply_corrections_idempotency(
    sample_draw, valid_correction
):
    first_result = apply_corrections(
        [sample_draw], [valid_correction]
    )

    second_result = apply_corrections(
        first_result["corrected_draws"],
        [valid_correction]
    )

    assert (
        first_result["corrected_draws"]
        == second_result["corrected_draws"]
    )

    assert second_result["applied_corrections"] == []


def test_apply_corrections_deterministic(
    sample_draw, valid_correction
):
    first_result = apply_corrections(
        [sample_draw], [valid_correction]
    )

    second_result = apply_corrections(
        [sample_draw], [valid_correction]
    )

    assert first_result == second_result


def test_apply_corrections_audit_record(
    sample_draw, valid_correction
):
    result = apply_corrections(
        [sample_draw], [valid_correction]
    )

    assert result["audit_trail"] == [
        {
            "correction_id": "TEST-001",
            "game": "Western 649",
            "source": "Test source",
            "field": "draw_date",
            "before": "2025-01-02",
            "after": "2025-01-01",
            "reason": "Test correction",
            "evidence": "Synthetic test evidence",
            "status": "applied",
        }
    ]


def test_unmatched_correction_no_audit(
    sample_draw, valid_correction
):
    sample_draw["draw_date"] = "2025-01-04"

    result = apply_corrections(
        [sample_draw], [valid_correction]
    )

    assert result["audit_trail"] == []
    assert result["unmatched_corrections"] == [
        "TEST-001"
    ]


def test_repeated_correction_no_duplicate_audit(
    sample_draw, valid_correction
):
    first_result = apply_corrections(
        [sample_draw], [valid_correction]
    )

    second_result = apply_corrections(
        first_result["corrected_draws"],
        [valid_correction]
    )

    assert len(first_result["audit_trail"]) == 1
    assert second_result["audit_trail"] == []


def test_apply_empty_corrections(sample_draw):
    result = apply_corrections(
        [sample_draw], []
    )

    assert result == {
        "corrected_draws": [sample_draw],
        "applied_corrections": [],
        "unmatched_corrections": [],
        "audit_trail": [],
    }


def test_apply_corrections_empty_draws(
    valid_correction
):
    result = apply_corrections(
        [], [valid_correction]
    )

    assert result == {
        "corrected_draws": [],
        "applied_corrections": [],
        "unmatched_corrections": ["TEST-001"],
        "audit_trail": [],
    }


@pytest.mark.parametrize("reverse_order", [False, True])
def test_cross_source_chained_corrections(
    valid_correction, reverse_order
):
    chained = valid_correction.copy()

    chained["id"] = "TEST-002"
    chained["source"] = "Website"
    chained["original_value"] = "2025-01-01"
    chained["proposed_value"] = "2025-01-04"

    corrections = [valid_correction, chained]

    if reverse_order:
        corrections.reverse()

    with pytest.raises(
        ValueError, match="Chained corrections detected"
    ):
        validate_no_chained_corrections(corrections)


def test_chained_corrections_different_games(
    valid_correction
):
    chained = valid_correction.copy()

    chained["id"] = "TEST-002"
    chained["game"] = "Lotto Max"
    chained["original_value"] = "2025-01-01"
    chained["proposed_value"] = "2025-01-04"

    assert validate_no_chained_corrections(
        [valid_correction, chained]
    ) is None



