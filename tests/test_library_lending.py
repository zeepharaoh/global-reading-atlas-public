import json
from pathlib import Path

import pandas as pd

from src.validation import validate_library_lending


CURATED = Path(__file__).resolve().parents[1] / "data/curated"


def test_december_lending_records_match_published_format_and_vintage():
    frame = pd.read_csv(CURATED / "library_lending.csv")
    validate_library_lending(frame)
    observed = frame.set_index(["source_url", "year", "format_label"])
    reports = json.loads((CURATED / "company_release_review_20261207.json").read_text())
    for report in reports["material_updates_additions"]:
        if report["company_id"] != "overdrive_libby":
            continue
        for metric in report["period_metrics"]:
            key = report["url"], report["observation_year"], metric["metric"].split()[0]
            row = observed.loc[key]
            assert row.loans_millions == metric["value"]
            assert row.reported_loans == f"{metric['value']} million"
            assert row.publication_date == report["publication_date"]
            assert row.report_vintage == report["report_vintage"]
    library = json.loads((CURATED / "library_lending_review_20261207.json").read_text())
    for record in library["rows"]:
        row = observed.loc[record["source_url"], record["year"], record["format"]]
        assert row.loans_millions == record["value"] / 1_000_000
        assert row.reported_loans == record["reported_value"]
        assert row.publication_date == record["publication_date"]
        assert row.evidence_locator == record["evidence_locator"]
    physical = {r["source_url"] for r in library["physical_lending_context"]}
    assert physical.isdisjoint(frame.source_url)
