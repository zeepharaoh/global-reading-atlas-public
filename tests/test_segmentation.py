"""Country groups must preserve evidence gaps and incompatible survey bases."""

from copy import deepcopy
import json
from pathlib import Path

import pandas as pd
import pytest

from src.segmentation import AUDIO_REVENUE_SERIES, build_country_segments

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def queries():
    return json.loads((ROOT / "data/processed/dashboard_snapshot.json").read_text())["queries"]


def test_roster_and_evidence_groups_reconcile_without_changing_sources(queries):
    original = deepcopy(queries)
    result = build_country_segments(queries).set_index("country_iso3")
    assert len(result) < len(queries["coverage"]["rows"]) == 249
    assert result.book_evidence.all()
    assert result.index.is_unique
    assert set(result.loc[result.segment_id.eq("audience_money")].index) == {"ESP", "SWE", "GBR", "USA", "DNK", "NOR", "ITA"}
    assert result.loc["CAN", "segment_id"] == "audience_gap_money"
    assert result.loc["ITA", "segment_id"] == "audience_money"
    assert result.loc["DEU", "segment_id"] == "audio_gap_audience"
    assert result.loc["IND", "segment_id"] == "books_only"
    assert "DJI" not in result.index
    assert "unassessed" not in set(result.segment_id)
    assert queries == original


def test_broader_company_and_publisher_figures_never_become_audio_money(queries):
    money = queries["industry_metrics"]["rows"]
    row = deepcopy(next(row for row in money if row["country_iso3"] == "CAN"))
    row.update(metric="All audio media revenue", series_id="all_audio_media")
    money.append(row)
    result = build_country_segments(queries).set_index("country_iso3")
    assert not result.loc["CAN", "audio_revenue"]
    assert set(result.loc[result.audio_revenue, "audio_revenue_series_ids"].str.split("; ").explode()) <= AUDIO_REVENUE_SERIES


def test_unreliable_reading_is_unknown_and_reference_is_official_aggregate(queries):
    germany = next(row for row in queries["europe"]["rows"] if row["country_iso3"] == "DEU")
    germany.update(participation=99.0, status_flag="u")
    result = build_country_segments(queries).set_index("country_iso3")
    assert pd.isna(result.loc["DEU", "reading_participation_pct"])
    assert pd.isna(result.loc["DEU", "reading_observation_year"])
    assert result.loc["DEU", "reading_context"] == "No comparable reading figure"
    assert result.loc["SWE", "reading_context"] == "At or above EU benchmark"
    assert result.loc["ITA", "reading_context"] == "Below EU benchmark"
    assert result.eu_benchmark_pct.eq(52.8).all()
    assert result.reading_observation_year.dropna().eq(2022).all()


def test_nulls_and_pre2022_observations_do_not_create_audience_flags(queries):
    for row in queries["audiobook_history"]["rows"]:
        if row["country_iso3"] == "CAN":
            row["participation"] = None
        if row["country_iso3"] == "BRA":
            row["year"] = 2019
    result = build_country_segments(queries).set_index("country_iso3")
    assert not result.loc["CAN", "audience"]
    assert not result.loc["BRA", "audience"]
    assert pd.isna(result.loc["CAN", "audience_latest_year"])
    assert result.loc["CAN", "audience_source_ids"] == ""


def test_zero_is_an_observation_and_preferences_are_not_population_reach(queries):
    row = deepcopy(queries["audiobook_history"]["rows"][0])
    row.update(country_iso3="DJI", country="Djibouti", participation=0.0, year=2025)
    queries["audiobook_history"]["rows"].append(row)
    result = build_country_segments(queries).set_index("country_iso3")
    assert result.loc["DJI", "audience"]
    assert result.loc["DJI", "segment_id"] == "audience_gap_money"
    assert result.loc["DEU", "audio_genres"]
    assert not result.loc["DEU", "audience"]


def test_prepared_segments_match_recomputed_rules(queries):
    expected = build_country_segments(queries)
    actual = pd.DataFrame(queries["country_segments"]["rows"])
    pd.testing.assert_frame_equal(actual, expected, check_dtype=False)


def test_audio_monetary_series_are_explicitly_accounted_for(queries):
    rows = pd.DataFrame(queries["industry_metrics"]["rows"])
    audio = set(rows.loc[rows.metric.str.contains("audiobook", case=False), "series_id"])
    assert audio == AUDIO_REVENUE_SERIES
    result = build_country_segments(queries)
    registered = set(result.audio_revenue_series_ids.str.split("; ").explode()) - {""}
    assert audio == registered


def test_listening_or_downloading_does_not_set_listening_audience_flag(queries):
    result = build_country_segments(queries).set_index("country_iso3")
    assert result.loc["FIN", "audio_activity"]
    assert not result.loc["FIN", "audience"]
    assert result.loc["FIN", "segment_id"] == "audio_gap_audience"
    assert result.loc["FIN", "audio_activity_latest_year"] == 2024
    activity = queries["audiobook_activity"]["rows"]
    assert [row["participation"] for row in activity] == [25.0, 26.0, 26.0, None, None]
    assert all("download" in row["period"] for row in activity)
    assert all(row["status_flag"] == "....." for row in activity if row["year"] >= 2025)
    assert all(f'timeperiod_y={row["year"]}' in row["evidence_locator"] for row in activity)
