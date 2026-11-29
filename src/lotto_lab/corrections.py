import json
from collections import Counter
from datetime import datetime


def load_corrections(file_path):
    with open(file_path, "r", encoding="utf-8") as file:
        corrections = json.load(file)

    return corrections


def get_verified_corrections(corrections):
    return [
        correction for correction in corrections
        if correction["status"] == "verified"
    ]


def validate_statuses(corrections):
    allowed_statuses = {
        "detected",
        "suspected",
        "verified",
        "corrected",
        "unresolved",
    }

    for correction in corrections:
        if "status" not in correction:
            raise ValueError(
                f"Missing status: {correction}"
            )

        if correction["status"] not in allowed_statuses:
            raise ValueError(
                f"Invalid status: {correction}"
            )


def validate_required_fields(correction):
    required_fields = {
        "id",
        "game",
        "field",
        "original_value",
        "proposed_value",
        "reason",
        "source",
        "evidence",
        "status",
    }

    missing_fields = required_fields - set(correction.keys())

    if missing_fields:
        raise ValueError(
            f"Missing required fields: {sorted(missing_fields)}"
        )


def validate_unique_ids(corrections):
    ids = [
        correction["id"]
        for correction in corrections
    ]

    id_counts = Counter(ids)

    duplicates = {
        correction_id: count
        for correction_id, count in id_counts.items()
        if count > 1
    }

    if duplicates:
        raise ValueError(
            f"Duplicate correction IDs: {duplicates}"
        )


def validate_corrections(corrections):
    if not isinstance(corrections, list):
        raise ValueError("Corrections must be a list")

    for correction in corrections:
        if not isinstance(correction, dict):
            raise ValueError("Correction must be a dictionary")

        validate_required_fields(correction)
        validate_field_values(correction)

    validate_statuses(corrections)
    validate_unique_ids(corrections)

    for correction in corrections:
        validate_correction_target(correction)


def validate_field_values(correction):
    for field, value in correction.items():
        if not isinstance(value, str):
            raise ValueError(
                f"Invalid value type for {field}: "
                f"expected string"
            )

        if not value.strip():
            raise ValueError(
                f"Empty value for {field}"
            )


def validate_date_value(value):
    try:
        parsed_date = datetime.strptime(
            value, "%Y-%m-%d"
        )
    except ValueError as error:
        raise ValueError(
            f"Invalid date value: {value}"
        ) from error

    if parsed_date.strftime("%Y-%m-%d") != value:
        raise ValueError(
            f"Invalid date format: {value}"
        )


def validate_correction_target(correction):
    allowed_fields = {"draw_date"}

    field = correction["field"]

    if field not in allowed_fields:
        raise ValueError(
            f"Unsupported correction field: {field}"
        )

    if field == "draw_date":
        validate_date_value(
            correction["original_value"]
        )
        validate_date_value(
            correction["proposed_value"]
        )

    if correction["original_value"] == correction["proposed_value"]:
        raise ValueError(
            "Original and proposed values are identical"
        )