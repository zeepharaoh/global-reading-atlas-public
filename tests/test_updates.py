"""A check failure must not make old evidence look newly collected."""

from io import BytesIO
from zipfile import ZipFile

import pytest

from src.updates import STATCAN_BOOK_PUBLISHERS_CSV_URL, checked_source


def test_failed_check_preserves_receipt_and_pending_review():
    previous = {"sha256": "old", "last_success_at": "2026-01-01", "review_pending": True}
    source = {
        "source_id": "pdf",
        "title": "Survey",
        "survey_year": 2024,
        "check_url": "https://example.org/report",
    }

    def fail(_):
        raise OSError("offline")

    row = checked_source(source, previous, fail)
    assert row["sha256"] == "old"
    assert row["last_success_at"] == "2026-01-01"
    assert row["latest_observation_year"] == 2024
    assert row["review_pending"] is True
    assert row["status"] == "Check failed; last reviewed data retained"


def test_changed_pdf_is_not_promoted_to_a_new_observation():
    source = {
        "source_id": "pdf",
        "title": "Survey",
        "survey_year": 2024,
        "check_url": "https://example.org/report",
    }
    row = checked_source(source, {"sha256": "old"}, lambda _: b"new report body")
    assert row["review_pending"] is True
    assert row["latest_observation_year"] == 2024
    assert row["status"] == "Changed source; extraction review needed"


def test_statcan_successful_http_error_page_preserves_validated_receipt():
    previous = {"sha256": "validated-table", "last_success_at": "2026-11-20", "review_pending": True}
    source = {
        "source_id": "statcan_ca_book_publishers",
        "title": "Canadian book publishers",
        "survey_year": 2024,
        "check_url": "https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=2110020001",
    }
    row = checked_source(source, previous, lambda _: b"<html>We're sorry! The website is currently unavailable.</html>")
    assert row["sha256"] == "validated-table"
    assert row["last_success_at"] == "2026-11-20"
    assert row["latest_observation_year"] == 2024
    assert row["review_pending"] is True
    assert row["status"] == "Check failed; last reviewed data retained"
    assert "instead of table data" in row["notes"]


def test_pending_review_survives_an_unchanged_subsequent_check():
    source = {
        "source_id": "pdf",
        "title": "Survey",
        "survey_year": 2024,
        "check_url": "https://example.org/report",
    }
    first = checked_source(source, {"sha256": "old"}, lambda _: b"new")
    second = checked_source(source, first, lambda _: b"new")
    assert second["review_pending"] is True
    assert second["status"] == "Changed source; extraction review needed"


def statcan_download(scalar="millions"):
    body = (
        'REF_DATE,GEO,North American Industry Classification System (NAICS),Summary statistics,UOM,SCALAR_FACTOR,VECTOR,VALUE\n'
        f'2022,Canada,Book publishers [513130],Operating revenue,Dollars,{scalar},v107640002,1649.1\n'
        f'2024,Canada,Book publishers [513130],Operating revenue,Dollars,{scalar},v107640002,1700.7\n'
    )
    buffer = BytesIO()
    with ZipFile(buffer, "w") as archive:
        archive.writestr("21100200.csv", body)
    return buffer.getvalue()


def test_statcan_csv_receipt_requires_manual_review_without_replacing_observations():
    source = {
        "source_id": "statcan_ca_book_publishers", "title": "Canadian book publishers",
        "survey_year": 2024, "check_url": STATCAN_BOOK_PUBLISHERS_CSV_URL,
    }
    row = checked_source(source, {"sha256": "previous-page"}, lambda _: statcan_download())
    assert row["latest_observation_year"] == 2024
    assert row["check_url"] == STATCAN_BOOK_PUBLISHERS_CSV_URL
    assert row["review_pending"] is True
    assert row["status"] == "Changed source; extraction review needed"
    assert "error" not in row


@pytest.mark.parametrize("body", [b"<html>Access denied</html>", statcan_download("thousands")])
def test_invalid_statcan_csv_preserves_previous_success(body):
    previous = {"sha256": "validated-table", "last_success_at": "2026-11-20", "review_pending": True}
    source = {
        "source_id": "statcan_ca_book_publishers", "title": "Canadian book publishers",
        "survey_year": 2024, "check_url": STATCAN_BOOK_PUBLISHERS_CSV_URL,
    }
    row = checked_source(source, previous, lambda _: body)
    assert row["sha256"] == previous["sha256"]
    assert row["last_success_at"] == previous["last_success_at"]
    assert row["latest_observation_year"] == 2024
    assert row["status"] == "Check failed; last reviewed data retained"
