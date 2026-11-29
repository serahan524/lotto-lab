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