import pytest
import json

import lotto_lab.pdf_importer as pdf_importer

from lotto_lab.pdf_importer import (
    reconcile_draws,
    parse_draw_line,
    parse_pdf_text
)
from lotto_lab.storage.sqlite_storage import (
    initialize_database,
    get_all_draws,
)


@pytest.fixture
def sample_pdf_draws():
    return [
        {
            "draw_date": "2025-07-02",
            "numbers": [9, 14, 17, 20, 21, 43],
            "bonus": 5
        }
    ]

@pytest.fixture
def sample_db_draws():
    return [
        {
            "draw_date": "2025-07-02",
            "n1": 9,
            "n2": 14,
            "n3": 17,
            "n4": 20,
            "n5": 21,
            "n6": 43,
            "bonus": 5
        }
    ]


def test_reconcile_draws_matching_data(sample_pdf_draws, sample_db_draws):
    assert sample_db_draws[0]["n6"] == 43

    result = reconcile_draws(sample_pdf_draws, sample_db_draws)

    assert result == []   


def test_reconcile_draws_number_mismatch(sample_pdf_draws, sample_db_draws):

    sample_db_draws[0]["n6"] = 44

    result = reconcile_draws(sample_pdf_draws, sample_db_draws)

    assert len(result) == 1
    assert result[0]["reason"] == "number_mismatch"


def test_reconcile_draws_missing_in_db(sample_pdf_draws):
    db_draws = []

    result = reconcile_draws(sample_pdf_draws, db_draws)

    assert len(result) == 1
    assert result[0]["reason"] == "missing_in_db"
    assert result[0]["draw_date"] == "2025-07-02"


def test_parse_draw_line_valid():
    line = "July 2, 2025 14 17 20 21 9 43 5 1234567 EXTRA"

    result = parse_draw_line(line)

    assert result["draw_date"] == "2025-07-02"
    assert result["numbers"] == [9, 14, 17, 20, 21, 43]
    assert result["bonus"] == 5


"""
def test_parse_draw_line_invalid_number():
    line = "September 9, 2026 2 10 17 34 369 48 4 6728858 EXTRA"

    with pytest.raises(ValueError, match="Main number out of range"):
        parse_draw_line(line)


def test_parse_draw_line_duplicate_numbers():
    line = "July 2, 2025 9 14 17 20 21 21 5 1234567 EXTRA"

    with pytest.raises(ValueError, match="Duplicate main numbers"):
        parse_draw_line(line)


def test_parse_draw_line_missing_numbers():
    line = "July 2, 2025 9 14 17"

    with pytest.raises(ValueError, match="Invalid number count"):
        parse_draw_line(line)

"""


def test_parse_pdf_text_mixed_data():
    text = """
        July 2, 2025 14 17 20 21 9 43 5
        September 9, 2026 2 10 17 34 369 48 4
        July 5, 2025 1 8 12 25 33 49 7
        """

    result = parse_pdf_text(text)

    assert len(result["valid_draws"]) == 2
    assert len(result["errors"]) == 1
    
    assert "369" in result["errors"][0]["line"]
    assert result["errors"][0]["error"] == "Main number out of range"
    
    assert result["valid_draws"][0]["draw_date"] == "2025-07-02"
    assert result["valid_draws"][0]["numbers"] == [9, 14, 17, 20, 21, 43]

    assert result["valid_draws"][1]["draw_date"] == "2025-07-05"


@pytest.mark.parametrize(
    "line, expected_error",
    [
        (
            "July 2, 2025 9 14 17 20 21 21 5",
            "Duplicate main numbers"
        ),
        (
            "September 9, 2026 2 10 17 34 369 48 4",
            "Main number out of range"
        ),
        (
            "July 2, 2025 9 14 17",
            "Invalid number count"
        ),
    ]
)


def test_parse_draw_line_invalid_inputs(line, expected_error):
    with pytest.raises(ValueError, match=expected_error):
        parse_draw_line(line)



def test_parse_pdf_text_invalid_month():
    text = "Julu 2, 2025 9 14 17 20 21 43 5"

    result = parse_pdf_text(text)

    assert len(result["valid_draws"]) == 0
    assert len(result["errors"]) == 1


def test_parse_pdf_text_ignores_headers():
    text = """
    WESTERN 649 Since Inception
    Page 1 of 65
    July 2, 2025 14 17 20 21 9 43 5
    """

    result = parse_pdf_text(text)

    assert len(result["valid_draws"]) == 1
    assert len(result["errors"]) == 0
    assert result["valid_draws"][0]["draw_date"] == "2025-07-02"


@pytest.fixture
def sample_pdf_text():
    return (
        "January 2, 2025 7 14 22 38 47 49 3\n"
        "January 4, 2025 2 8 19 24 42 48 9\n"
        "January 8, 2025 2 10 17 34 369 48 4"
    )
@pytest.fixture
def sample_correction():
    return {
        "id": "TEST-001",
        "game": "Western 649",
        "field": "draw_date",
        "original_value": "2025-01-02",
        "proposed_value": "2025-01-01",
        "reason": "Test correction",
        "source": "WCLC PDF",
        "evidence": "Synthetic test evidence",
        "status": "verified",
    }


def test_prepare_pdf_draws_verified(
    monkeypatch,
    tmp_path,
    sample_pdf_text,
    sample_correction,
):
    monkeypatch.setattr(
        pdf_importer,
        "extract_pdf_text",
        lambda pdf_path: sample_pdf_text,
    )

    corrections_path = tmp_path / "corrections.json"

    corrections_path.write_text(
        json.dumps([sample_correction]),
        encoding="utf-8",
    )

    result = pdf_importer.prepare_pdf_draws(
        "fake.pdf",
        corrections_path,
    )

    assert len(result["valid_draws"]) == 2
    assert len(result["errors"]) == 1

    assert (
        result["valid_draws"][0]["draw_date"]
        == "2025-01-01"
    )

    assert result["applied_corrections"] == ["TEST-001"]
    assert result["unmatched_corrections"] == []
    assert len(result["audit_trail"]) == 1


def test_prepare_pdf_draws_suspected(
    monkeypatch,
    tmp_path,
    sample_pdf_text,
    sample_correction,
):
    monkeypatch.setattr(
        pdf_importer,
        "extract_pdf_text",
        lambda pdf_path: sample_pdf_text,
    )

    sample_correction["status"] = "suspected"

    corrections_path = tmp_path / "corrections.json"

    corrections_path.write_text(
        json.dumps([sample_correction]),
        encoding="utf-8",
    )

    result = pdf_importer.prepare_pdf_draws(
        "fake.pdf",
        corrections_path,
    )

    assert len(result["valid_draws"]) == 2
    assert len(result["errors"]) == 1

    assert (
        result["valid_draws"][0]["draw_date"]
        == "2025-01-02"
    )

    assert result["applied_corrections"] == []
    assert result["audit_trail"] == []


def test_prepare_pdf_draws_invalid_config(
    monkeypatch,
    tmp_path,
    sample_pdf_text,
    sample_correction,
):
    monkeypatch.setattr(
        pdf_importer,
        "extract_pdf_text",
        lambda pdf_path: sample_pdf_text,
    )

    sample_correction["status"] = "invalid"

    corrections_path = tmp_path / "corrections.json"

    corrections_path.write_text(
        json.dumps([sample_correction]),
        encoding="utf-8",
    )

    with pytest.raises(
        ValueError, match="Invalid status"
    ):
        pdf_importer.prepare_pdf_draws(
            "fake.pdf",
            corrections_path,
        )


# Common fixture 
@pytest.fixture
def pdf_import_environment(
    monkeypatch,
    tmp_path,
    sample_pdf_text,
    sample_correction,
):
    monkeypatch.setattr(
        pdf_importer,
        "extract_pdf_text",
        lambda pdf_path: sample_pdf_text,
    )

    corrections_path = tmp_path / "corrections.json"

    corrections_path.write_text(
        json.dumps([sample_correction]),
        encoding="utf-8",
    )

    db_path = tmp_path / "test.db"

    initialize_database(db_path)

    return {
        "pdf_path": "fake.pdf",
        "corrections_path": corrections_path,
        "db_path": db_path,
    }


# Successful Database Import
def test_import_pdf_draws_success(
    pdf_import_environment,
):
    result = pdf_importer.import_pdf_draws(
        **pdf_import_environment
    )

    assert result["valid_count"] == 2
    assert result["error_count"] == 1

    assert result["storage_result"] == {
        "inserted": 2,
        "skipped": 0,
        "conflict": 0,
    }

    assert result["applied_corrections"] == ["TEST-001"]
    assert result["unmatched_corrections"] == []
    assert len(result["audit_trail"]) == 1


# Corrected Data Actually Stored 
def test_import_pdf_draws_corrected_storage(
    pdf_import_environment,
):
    pdf_importer.import_pdf_draws(
        **pdf_import_environment
    )

    draws = get_all_draws(
        pdf_import_environment["db_path"]
    )

    dates = {draw["draw_date"] for draw in draws}

    assert len(draws) == 2

    assert dates == {
        "2025-01-01",
        "2025-01-04",
    }

    assert "2025-01-02" not in dates


# Databse Idempotency
def test_import_pdf_draws_idempotency(
    pdf_import_environment,
):
    first_result = pdf_importer.import_pdf_draws(
        **pdf_import_environment
    )

    second_result = pdf_importer.import_pdf_draws(
        **pdf_import_environment
    )

    assert first_result["storage_result"] == {
        "inserted": 2,
        "skipped": 0,
        "conflict": 0,
    }

    assert second_result["storage_result"] == {
        "inserted": 0,
        "skipped": 2,
        "conflict": 0,
    }

    draws = get_all_draws(
        pdf_import_environment["db_path"]
    )

    assert len(draws) == 2


#Invalid Configuration Prevents Storage
def test_import_pdf_draws_invalid_config(
    pdf_import_environment,
    sample_correction,
):
    sample_correction["status"] = "invalid"

    corrections_path = (
        pdf_import_environment["corrections_path"]
    )

    corrections_path.write_text(
        json.dumps([sample_correction]),
        encoding="utf-8",
    )

    with pytest.raises(
        ValueError, match="Invalid status"
    ):
        pdf_importer.import_pdf_draws(
            **pdf_import_environment
        )

    draws = get_all_draws(
        pdf_import_environment["db_path"]
    )

    assert draws == []