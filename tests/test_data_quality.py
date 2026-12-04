import pytest

from lotto_lab.analysis.data_quality import (
    calculate_quality_metrics,
    find_duplicate_dates,
    generate_expected_dates,
    compare_draw_dates,
    summarize_duplicates,
    summarize_completeness,
    summarize_corrections,
    determine_quality_status,
    generate_data_quality_report,
)


def test_calculate_quality_metrics():
    result = {
        "valid_draws": [
            {"draw_date": "2025-07-02"},
            {"draw_date": "2025-07-05"},
        ],
        "errors": [
            {"error": "Main number out of range"},
        ],
    }

    metrics = calculate_quality_metrics(result)

    assert metrics["total_count"] == 3
    assert metrics["valid_count"] == 2
    assert metrics["error_count"] == 1
    assert metrics["pass_rate"] == 66.67


def test_calculate_quality_metrics_empty_data():
    result = {
        "valid_draws": [],
        "errors": [],
    }

    metrics = calculate_quality_metrics(result)

    assert metrics["total_count"] == 0
    assert metrics["valid_count"] == 0
    assert metrics["error_count"] == 0
    assert metrics["pass_rate"] == 0.0


@pytest.mark.parametrize(
    "valid_count, error_count, expected_pass_rate",
    [
        (3, 0, 100.0),
        (0, 3, 0.0),
    ],
)
def test_calculate_quality_metrics_pass_rate(
    valid_count, error_count, expected_pass_rate
):
    result = {
        "valid_draws": [{} for _ in range(valid_count)],
        "errors": [{} for _ in range(error_count)],
    }

    metrics = calculate_quality_metrics(result)

    assert metrics["pass_rate"] == expected_pass_rate


@pytest.mark.parametrize(
    "draws, expected_duplicates",
    [
        (
            [
                {"draw_date": "2025-07-02"},
                {"draw_date": "2025-07-05"},
                {"draw_date": "2025-07-02"},
            ],
            {"2025-07-02": 2},
        ),
        (
            [
                {"draw_date": "2025-07-02"},
                {"draw_date": "2025-07-05"},
            ],
            {},
        ),
        (
            [],
            {},
        ),
    ],
)
def test_find_duplicate_dates(draws, expected_duplicates):
    duplicates = find_duplicate_dates(draws)

    assert duplicates == expected_duplicates


def test_generate_expected_dates_default():
    result = generate_expected_dates(
        "2025-07-01",
        "2025-07-12"
    )

    assert result == {
        "2025-07-02",
        "2025-07-05",
        "2025-07-09",
        "2025-07-12",
    }


def test_generate_expected_dates_custom_weekdays():
    result = generate_expected_dates(
        "2025-07-01",
        "2025-07-12",
        draw_weekdays=(5,)
    )

    assert result == {
        "2025-07-05",
        "2025-07-12",
    }


def test_generate_expected_dates_no_draws():
    result = generate_expected_dates(
        "2025-07-07",
        "2025-07-08"
    )

    assert result == set()


def test_compare_draw_dates_with_differences():
    expected_dates = {
        "2025-07-02",
        "2025-07-05",
        "2025-07-09",
    }

    draws = [
        {"draw_date": "2025-07-02"},
        {"draw_date": "2025-07-05"},
        {"draw_date": "2025-07-10"},
    ]

    result = compare_draw_dates(draws, expected_dates)

    assert result == {
        "expected_count": 3,
        "actual_count": 3,
        "matched_count": 2,
        "missing_dates": ["2025-07-09"],
        "unexpected_dates": ["2025-07-10"],
    }


def test_compare_draw_dates_all_matched():
    expected_dates = {
        "2025-07-02",
        "2025-07-05",
    }

    draws = [
        {"draw_date": "2025-07-02"},
        {"draw_date": "2025-07-05"},
    ]

    result = compare_draw_dates(draws, expected_dates)

    assert result == {
        "expected_count": 2,
        "actual_count": 2,
        "matched_count": 2,
        "missing_dates": [],
        "unexpected_dates": [],
    }


def test_compare_draw_dates_empty_draws():
    expected_dates = {
        "2025-07-02",
        "2025-07-05",
    }

    result = compare_draw_dates([], expected_dates)

    assert result == {
        "expected_count": 2,
        "actual_count": 0,
        "matched_count": 0,
        "missing_dates": [
            "2025-07-02",
            "2025-07-05",
        ],
        "unexpected_dates": [],
    }


# Duplicate Summary Test
@pytest.mark.parametrize(
    "dates, expected",
    [
        (
            ["2025-01-01", "2025-01-04"],
            {
                "duplicate_count": 0,
                "duplicate_dates": {},
            },
        ),
        (
            [
                "2025-01-01",
                "2025-01-01",
                "2025-01-01",
                "2025-01-04",
                "2025-01-04",
            ],
            {
                "duplicate_count": 2,
                "duplicate_dates": {
                    "2025-01-01": 3,
                    "2025-01-04": 2,
                },
            },
        ),
        (
            [],
            {
                "duplicate_count": 0,
                "duplicate_dates": {},
            },
        ),
    ],
)
def test_summarize_duplicates(dates, expected):
    draws = [
        {"draw_date": date}
        for date in dates
    ]

    result = summarize_duplicates(draws)

    assert result == expected


# Completeness Summary Tests
@pytest.mark.parametrize(
    "dates, expected_dates, expected_rate",
    [
        (
            ["2025-01-01", "2025-01-04"],
            {"2025-01-01", "2025-01-04"},
            100.0,
        ),
        (
            ["2025-01-01", "2025-01-05"],
            {"2025-01-01", "2025-01-04"},
            50.0,
        ),
        (
            [],
            {"2025-01-01", "2025-01-04"},
            0.0,
        ),
        (
            [],
            set(),
            None,
        ),
        (
            ["2025-01-01", "2025-01-01"],
            {"2025-01-01", "2025-01-04"},
            50.0,
        ),
        (
            ["2025-01-01"],
            {
                "2025-01-01",
                "2025-01-04",
                "2025-01-08",
            },
            33.33,
        ),
    ],
)
def test_summarize_completeness_rate(
    dates,
    expected_dates,
    expected_rate,
):
    draws = [
        {"draw_date": date}
        for date in dates
    ]

    result = summarize_completeness(
        draws,
        expected_dates,
    )

    assert result["completeness_rate"] == expected_rate


# Full Output Structure Test
def test_summarize_completeness_full_result():
    draws = [
        {"draw_date": "2025-01-01"},
        {"draw_date": "2025-01-05"},
    ]

    expected_dates = {
        "2025-01-01",
        "2025-01-04",
    }

    result = summarize_completeness(
        draws,
        expected_dates,
    )

    assert result == {
        "expected_count": 2,
        "actual_count": 2,
        "matched_count": 1,
        "missing_dates": ["2025-01-04"],
        "unexpected_dates": ["2025-01-05"],
        "missing_count": 1,
        "unexpected_count": 1,
        "completeness_rate": 50.0,
    }


# Correction Summary Test
@pytest.mark.parametrize(
    "statuses, expected_counts, expected_verified",
    [
        (
            ["suspected", "suspected"],
            {"suspected": 2},
            0,
        ),
        (
            ["verified", "verified", "suspected", "unresolved"],
            {"verified": 2, "suspected": 1, "unresolved": 1},
            2,
        ),
        (
            [],
            {},
            0,
        ),
    ],
)
def test_summarize_correction_statuses(
    statuses,
    expected_counts,
    expected_verified,
):
    corrections = [
        {"status": status}
        for status in statuses
    ]

    prepared_result = {
        "applied_corrections": [],
        "unmatched_corrections": [],
        "audit_trail": [],
    }

    result = summarize_corrections(
        corrections,
        prepared_result,
    )

    assert result["registered_count"] == len(statuses)
    assert result["status_counts"] == expected_counts
    assert result["verified_count"] == expected_verified


# Correction Execution Test
def test_summarize_correction_execution():
    corrections = [
        {"status": "verified"},
        {"status": "verified"},
    ]

    audit_trail = [
        {
            "correction_id": "TEST-001",
            "before": "2025-01-02",
            "after": "2025-01-01",
        }
    ]

    prepared_result = {
        "applied_corrections": ["TEST-001"],
        "unmatched_corrections": ["TEST-002"],
        "audit_trail": audit_trail,
    }

    result = summarize_corrections(
        corrections,
        prepared_result,
    )

    assert result == {
        "registered_count": 2,
        "status_counts": {"verified": 2},
        "verified_count": 2,
        "applied_count": 1,
        "unmatched_count": 1,
        "applied_corrections": ["TEST-001"],
        "unmatched_corrections": ["TEST-002"],
        "audit_trail": audit_trail,
    }


# Quality Status Fixture
@pytest.fixture
def clean_quality_metrics():
    return {
        "parsing_quality": {
            "valid_count": 100,
            "error_count": 0,
        },
        "duplicates": {
            "duplicate_count": 0,
        },
        "completeness": {
            "expected_count": 100,
            "missing_count": 0,
            "unexpected_count": 0,
        },
        "corrections": {
            "status_counts": {},
            "unmatched_count": 0,
        },
    }


# Clean Data Test
def test_quality_status_pass(clean_quality_metrics):
    result = determine_quality_status(
        **clean_quality_metrics
    )

    assert result == "PASS"


# Individual Quality Issue Test
@pytest.mark.parametrize(
    "section, key, value",
    [
        ("parsing_quality", "error_count", 1),
        ("duplicates", "duplicate_count", 1),
        ("completeness", "missing_count", 1),
        ("completeness", "unexpected_count", 1),
        ("completeness", "expected_count", 0),
        ("corrections", "unmatched_count", 1),
        ("corrections", "status_counts", {"detected": 1}),
        ("corrections", "status_counts", {"suspected": 1}),
        ("corrections", "status_counts", {"unresolved": 1}),
    ],
)
def test_quality_status_needs_review(
    clean_quality_metrics,
    section,
    key,
    value,
):
    clean_quality_metrics[section][key] = value

    result = determine_quality_status(
        **clean_quality_metrics
    )

    assert result == "NEEDS_REVIEW"


# FAIL & Decision Priority Test
def test_quality_status_fail(clean_quality_metrics):
    clean_quality_metrics["parsing_quality"]["valid_count"] = 0

    result = determine_quality_status(
        **clean_quality_metrics
    )

    assert result == "FAIL"

def test_quality_status_fail_priority(clean_quality_metrics):
    clean_quality_metrics["parsing_quality"]["valid_count"] = 0
    clean_quality_metrics["parsing_quality"]["error_count"] = 10
    clean_quality_metrics["completeness"]["missing_count"] = 100
    clean_quality_metrics["corrections"]["status_counts"] = {
        "suspected": 2
    }

    result = determine_quality_status(
        **clean_quality_metrics
    )

    assert result == "FAIL"


# Report Test Fixture 
@pytest.fixture
def clean_report_inputs():
    return {
        "prepared_result": {
            "valid_draws": [
                {"draw_date": "2025-01-01"},
                {"draw_date": "2025-01-04"},
            ],
            "errors": [],
            "applied_corrections": [],
            "unmatched_corrections": [],
            "audit_trail": [],
        },
        "corrections": [],
        "expected_dates": {
            "2025-01-01",
            "2025-01-04",
        },
    }

# Clean Report Test
def test_generate_data_quality_report_clean(
    clean_report_inputs,
):
    report = generate_data_quality_report(
        **clean_report_inputs
    )

    assert report["overall_status"] == "PASS"
    assert report["parsing_quality"]["total_count"] == 2
    assert report["parsing_quality"]["pass_rate"] == 100.0
    assert report["duplicates"]["duplicate_count"] == 0
    assert report["completeness"]["completeness_rate"] == 100.0
    assert report["corrections"]["registered_count"] == 0
    assert report["errors"] == []


# Missing Data Test
def test_generate_data_quality_report_missing_date(
    clean_report_inputs,
):
    clean_report_inputs["expected_dates"].add(
        "2025-01-08"
    )

    report = generate_data_quality_report(
        **clean_report_inputs
    )

    assert report["overall_status"] == "NEEDS_REVIEW"
    assert report["completeness"]["missing_count"] == 1
    assert report["completeness"]["missing_dates"] == [
        "2025-01-08"
    ]
    assert report["completeness"]["completeness_rate"] == 66.67
    assert report["parsing_quality"]["pass_rate"] == 100.0


# Multiple Quality Issues Test
def test_generate_data_quality_report_multiple_issues(
    clean_report_inputs,
):
    prepared_result = clean_report_inputs["prepared_result"]

    prepared_result["valid_draws"].append(
        {"draw_date": "2025-01-01"}
    )

    prepared_result["errors"].append(
        {
            "line": "Invalid draw",
            "error": "Main number out of range",
        }
    )

    clean_report_inputs["expected_dates"].add(
        "2025-01-08"
    )

    clean_report_inputs["corrections"] = [
        {"status": "suspected"}
    ]

    report = generate_data_quality_report(
        **clean_report_inputs
    )

    assert report["overall_status"] == "NEEDS_REVIEW"
    assert report["parsing_quality"]["total_count"] == 4
    assert report["parsing_quality"]["valid_count"] == 3
    assert report["parsing_quality"]["error_count"] == 1
    assert report["parsing_quality"]["pass_rate"] == 75.0
    assert report["duplicates"]["duplicate_count"] == 1
    assert report["completeness"]["actual_count"] == 2
    assert report["completeness"]["missing_count"] == 1
    assert report["completeness"]["completeness_rate"] == 66.67
    assert report["corrections"]["status_counts"] == {
        "suspected": 1
    }
    assert report["errors"] == prepared_result["errors"]


# Empty Report Test
def test_generate_data_quality_report_empty(
    clean_report_inputs,
):
    clean_report_inputs["prepared_result"]["valid_draws"] = []
    clean_report_inputs["expected_dates"] = set()

    report = generate_data_quality_report(
        **clean_report_inputs
    )

    assert report["overall_status"] == "FAIL"
    assert report["parsing_quality"]["total_count"] == 0
    assert report["parsing_quality"]["pass_rate"] == 0.0
    assert report["completeness"]["completeness_rate"] is None
    assert report["duplicates"]["duplicate_count"] == 0


# Report Structure Test
def test_generate_data_quality_report_structure(
    clean_report_inputs,
):
    report = generate_data_quality_report(
        **clean_report_inputs
    )

    assert set(report.keys()) == {
        "overall_status",
        "parsing_quality",
        "duplicates",
        "completeness",
        "corrections",
        "errors",
    }