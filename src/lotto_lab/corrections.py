import json
from collections import Counter
from datetime import datetime
from copy import deepcopy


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


def find_matching_draws(draws, correction):
    field = correction["field"]

    return [
        draw for draw in draws
        if draw["game"] == correction["game"]
        and draw["source"] == correction["source"]
        and draw[field] == correction["original_value"]
    ]


def apply_corrections(draws, corrections):
    validate_corrections(corrections)

    verified_corrections = get_verified_corrections(corrections)

    validate_correction_conflicts(verified_corrections)

    corrected_draws = deepcopy(draws)

    applied_corrections = []
    unmatched_corrections = []
    audit_trail = []

    for correction in verified_corrections:
        matches = find_matching_draws(
            corrected_draws, correction
        )

        if len(matches) == 0:
            unmatched_corrections.append(correction["id"])
            continue

        if len(matches) > 1:
            raise ValueError(
                f"Ambiguous correction target: {correction['id']}"
            )

        check_correction_conflict(
            corrected_draws, correction
        )

        draw = matches[0]
        field = correction["field"]

        audit_record = create_audit_record(correction, draw)

        draw[field] = correction["proposed_value"]

        audit_trail.append(audit_record)
        applied_corrections.append(correction["id"])

    return {
        "corrected_draws": corrected_draws,
        "applied_corrections": applied_corrections,
        "unmatched_corrections": unmatched_corrections,
        "audit_trail": audit_trail,
    }


def check_correction_conflict(draws, correction):
    field = correction["field"]

    for draw in draws:
        if (
            draw["game"] == correction["game"]
            and draw[field] == correction["proposed_value"]
        ):
            raise ValueError(
                f"Correction conflict: {correction['id']}"
            )


def validate_unique_correction_targets(corrections):
    targets = [
        (
            correction["game"],
            correction["source"],
            correction["field"],
            correction["original_value"],
        )
        for correction in corrections
    ]

    target_counts = Counter(targets)

    duplicates = {
        target: count
        for target, count in target_counts.items()
        if count > 1
    }

    if duplicates:
        raise ValueError(
            f"Duplicate correction targets: {duplicates}"
        )


def validate_unique_correction_destinations(corrections):
    destinations = [
        (
            correction["game"],
            correction["field"],
            correction["proposed_value"],
        )
        for correction in corrections
    ]

    destination_counts = Counter(destinations)

    duplicates = {
        destination: count
        for destination, count in destination_counts.items()
        if count > 1
    }

    if duplicates:
        raise ValueError(
            f"Duplicate correction destinations: {duplicates}"
        )


def validate_no_chained_corrections(corrections):
    original_targets = {
        (
            correction["game"],
            correction["field"],
            correction["original_value"],
        )
        for correction in corrections
    }

    proposed_targets = {
        (
            correction["game"],
            correction["field"],
            correction["proposed_value"],
        )
        for correction in corrections
    }

    chained_targets = original_targets & proposed_targets

    if chained_targets:
        raise ValueError(
            f"Chained corrections detected: {sorted(chained_targets)}"
        )


def validate_correction_conflicts(corrections):
    validate_unique_correction_targets(corrections)
    validate_unique_correction_destinations(corrections)
    validate_no_chained_corrections(corrections)



def create_audit_record(correction, draw):
    field = correction["field"]

    return {
        "correction_id": correction["id"],
        "game": draw["game"],
        "source": draw["source"],
        "field": field,
        "before": draw[field],
        "after": correction["proposed_value"],
        "reason": correction["reason"],
        "evidence": correction["evidence"],
        "status": "applied",
    }