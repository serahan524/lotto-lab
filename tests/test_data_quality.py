import pytest

from lotto_lab.analysis.data_quality import (
    calculate_quality_metrics,
    find_duplicate_dates,
    generate_expected_dates,
    compare_draw_dates,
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