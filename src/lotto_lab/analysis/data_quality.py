from collections import Counter
from datetime import datetime, timedelta


def calculate_quality_metrics(result):
    valid_count = len(result["valid_draws"])
    error_count = len(result["errors"])

    total_count = valid_count + error_count

    if total_count == 0:
        pass_rate = 0.0
    else:
        pass_rate = valid_count / total_count * 100

    return {
        "total_count": total_count,
        "valid_count": valid_count,
        "error_count": error_count,
        "pass_rate": round(pass_rate, 2),
    }


def find_duplicate_dates(draws):
    dates = [draw["draw_date"] for draw in draws]

    date_counts = Counter(dates)

    duplicates = {
        date: count
        for date, count in date_counts.items()
        if count > 1
    }

    return duplicates


def generate_expected_dates(start_date, end_date, draw_weekdays=(2, 5)):
    current_date = datetime.strptime(start_date, "%Y-%m-%d")
    last_date = datetime.strptime(end_date, "%Y-%m-%d")

    expected_dates = set()

    while current_date <= last_date:
        if current_date.weekday() in draw_weekdays:
            expected_dates.add(current_date.strftime("%Y-%m-%d"))

        current_date += timedelta(days=1)

    return expected_dates


def compare_draw_dates(draws, expected_dates):
    actual_dates = {
        draw["draw_date"] for draw in draws
    }

    missing_dates = expected_dates - actual_dates
    unexpected_dates = actual_dates - expected_dates
    matched_dates = expected_dates & actual_dates

    return {
        "expected_count": len(expected_dates),
        "actual_count": len(actual_dates),
        "matched_count": len(matched_dates),
        "missing_dates": sorted(missing_dates),
        "unexpected_dates": sorted(unexpected_dates),
    }


def summarize_duplicates(draws):
    duplicate_dates = find_duplicate_dates(draws)

    return {
        "duplicate_count": len(duplicate_dates),
        "duplicate_dates": duplicate_dates,
    }


def summarize_completeness(draws, expected_dates):
    comparison = compare_draw_dates(
        draws,
        expected_dates,
    )

    expected_count = comparison["expected_count"]
    matched_count = comparison["matched_count"]

    if expected_count == 0:
        completeness_rate = None
    else:
        completeness_rate = (
            matched_count / expected_count * 100
        )

        completeness_rate = round(completeness_rate, 2)

    return {
        **comparison,
        "missing_count": len(comparison["missing_dates"]),
        "unexpected_count": len(comparison["unexpected_dates"]),
        "completeness_rate": completeness_rate,
    }


def summarize_corrections(corrections, prepared_result):
    status_counts = Counter(
        correction["status"]
        for correction in corrections
    )

    applied = prepared_result["applied_corrections"]
    unmatched = prepared_result["unmatched_corrections"]

    return {
        "registered_count": len(corrections),
        "status_counts": dict(status_counts),
        "verified_count": status_counts["verified"],
        "applied_count": len(applied),
        "unmatched_count": len(unmatched),
        "applied_corrections": applied,
        "unmatched_corrections": unmatched,
        "audit_trail": prepared_result["audit_trail"],
    }


def determine_quality_status(
    parsing_quality,
    duplicates,
    completeness,
    corrections,
):
    if parsing_quality["valid_count"] == 0:
        return "FAIL"

    status_counts = corrections["status_counts"]

    has_issues = any([
        parsing_quality["error_count"] > 0,
        duplicates["duplicate_count"] > 0,
        completeness["missing_count"] > 0,
        completeness["unexpected_count"] > 0,
        completeness["expected_count"] == 0,
        corrections["unmatched_count"] > 0,
        status_counts.get("detected", 0) > 0,
        status_counts.get("suspected", 0) > 0,
        status_counts.get("unresolved", 0) > 0,
    ])

    if has_issues:
        return "NEEDS_REVIEW"

    return "PASS"


def generate_data_quality_report(
    prepared_result,
    corrections,
    expected_dates,
):
    draws = prepared_result["valid_draws"]

    parsing_quality = calculate_quality_metrics(
        prepared_result
    )

    duplicates = summarize_duplicates(draws)

    completeness = summarize_completeness(
        draws,
        expected_dates,
    )

    correction_summary = summarize_corrections(
        corrections,
        prepared_result,
    )

    overall_status = determine_quality_status(
        parsing_quality,
        duplicates,
        completeness,
        correction_summary,
    )

    return {
        "overall_status": overall_status,
        "parsing_quality": parsing_quality,
        "duplicates": duplicates,
        "completeness": completeness,
        "corrections": correction_summary,
        "errors": prepared_result["errors"],
    }