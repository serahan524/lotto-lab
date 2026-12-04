from pprint import pprint

from lotto_lab.pdf_importer import prepare_pdf_draws
from lotto_lab.corrections import load_corrections
from lotto_lab.analysis.data_quality import (
    generate_expected_dates,
    generate_data_quality_report,
)
from lotto_lab.analysis.report_exporter import (
    export_quality_report,
)

def main():
    pdf_path = "data/raw/WESTERN 649 Since Inception.pdf"
    corrections_path = "config/corrections.json"

    corrections = load_corrections(corrections_path)

    prepared_result = prepare_pdf_draws(
        pdf_path,
        corrections_path,
    )

    expected_dates = generate_expected_dates(
        start_date="1999-02-10",
        end_date="2026-11-04",
        draw_weekdays=(2, 5),
    )

    report = generate_data_quality_report(
        prepared_result,
        corrections,
        expected_dates,
    )

    output_path = export_quality_report(
        report,
        "data/reports/data_quality_report.json",
    )

    print(f"\nReport saved to: {output_path}")


if __name__ == "__main__":
    main()