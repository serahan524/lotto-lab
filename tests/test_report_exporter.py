import json
from pathlib import Path

import pytest

from lotto_lab.analysis.report_exporter import (
    export_quality_report,
)


@pytest.fixture
def sample_report():
    return {
        "overall_status": "NEEDS_REVIEW",
        "parsing_quality": {
            "total_count": 100,
            "valid_count": 99,
            "error_count": 1,
            "pass_rate": 99.0,
        },
        "errors": [
            {"error": "Invalid number"}
        ],
    }


# File Creation 
def test_export_quality_report_creates_file(
    tmp_path,
    sample_report,
):
    output_path = tmp_path / "report.json"

    result = export_quality_report(
        sample_report,
        output_path,
    )

    assert output_path.exists()
    assert output_path.is_file()
    assert result == output_path
    assert isinstance(result, Path)


# Nested Directory Creation
def test_export_creates_parent_directories(
    tmp_path,
    sample_report,
):
    output_path = (
        tmp_path
        / "data"
        / "reports"
        / "report.json"
    )

    assert not output_path.parent.exists()

    export_quality_report(
        sample_report,
        output_path,
    )

    assert output_path.parent.is_dir()
    assert output_path.is_file()


# JSON Round-trip
def test_export_quality_report_content(
    tmp_path,
    sample_report,
):
    output_path = tmp_path / "report.json"

    export_quality_report(
        sample_report,
        output_path,
    )

    with output_path.open(
        "r",
        encoding="utf-8",
    ) as file:
        saved_report = json.load(file)

    assert saved_report == sample_report


# Overwrite Behavior 
def test_export_overwrites_existing_report(
    tmp_path,
):
    output_path = tmp_path / "report.json"

    first_report = {
        "overall_status": "PASS"
    }

    second_report = {
        "overall_status": "NEEDS_REVIEW"
    }

    export_quality_report(
        first_report,
        output_path,
    )

    export_quality_report(
        second_report,
        output_path,
    )

    with output_path.open(
        "r",
        encoding="utf-8",
    ) as file:
        saved_report = json.load(file)

    assert saved_report == second_report


# Unicode Support
def test_export_preserves_unicode(tmp_path):
    report = {
        "message": "데이터 검증 완료",
    }

    output_path = tmp_path / "report.json"

    export_quality_report(
        report,
        output_path,
    )

    raw_content = output_path.read_text(
        encoding="utf-8"
    )

    assert "데이터 검증 완료" in raw_content
    assert json.loads(raw_content) == report


# Serialization Failure 
def test_export_rejects_non_serializable_data(
    tmp_path,
):
    report = {
        "numbers": {1, 2, 3}
    }

    output_path = tmp_path / "report.json"

    with pytest.raises(TypeError):
        export_quality_report(
            report,
            output_path,
        )

        