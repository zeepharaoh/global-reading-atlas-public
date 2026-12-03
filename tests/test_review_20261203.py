"""Reconcile the December extracts with their exact source definitions and receipts."""

import hashlib
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def test_finnish_activity_uses_exact_total_population_cells_and_keeps_not_asked():
    raw_path = ROOT / "data/raw/statfin_audio_activity_20261127.json"
    raw = json.loads(raw_path.read_text())
    review = json.loads((ROOT / "data/curated/finland_audio_activity_review_20261203.json").read_text())
    assert hashlib.sha256(raw_path.read_bytes()).hexdigest() == review["response_sha256"]
    assert raw["dimension"]["contentscode"]["category"]["index"] == {"iutbook": 0}
    for key in ["sukupuoli_9_20180101", "ika_10v_15_20221116"]:
        assert raw["dimension"][key]["category"]["index"] == {"SSS": 0}
    assert "listened or downloaded" in raw["dimension"]["contentscode"]["category"]["label"]["iutbook"]
    rows = pd.read_csv(ROOT / "data/curated/audiobook_activity.csv")
    assert rows.year.tolist() == [2022, 2023, 2024, 2025, 2026]
    assert rows.participation.iloc[:3].tolist() == raw["value"][:3] == [25, 26, 26]
    assert rows.participation.iloc[3:].isna().all()
    assert raw["status"] == {"3": ".....", "4": "....."}
    assert rows.loc[rows.year.ge(2025), "status_flag"].eq(".....").all()
    assert all(f'timeperiod_y={year}' in locator for year, locator in zip(rows.year, rows.evidence_locator))
    assert rows.loc[rows.year.lt(2024), "sample_size"].isna().all()
    assert rows.loc[rows.year.eq(2024), "sample_size"].tolist() == [3524]
    assert rows.loc[rows.year.gt(2024), "sample_size"].isna().all()


def test_italian_listening_preserves_partial_book_question_and_published_method_limits():
    rows = pd.read_csv(ROOT / "data/curated/audiobook_history_extra.csv")
    italy = rows.loc[rows.source_id.eq("aie_it_audio_listening_2024")]
    assert italy.year.tolist() == [2024]
    assert italy.participation.tolist() == [14]
    assert italy.period.str.contains("Past 12 months").all()
    assert italy.period.str.contains("part of an audiobook").all()
    assert italy.denominator.str.contains("item-valid n not separately published").all()
    assert italy.notes.str.contains("weighting procedure").all()
    assert italy.evidence_locator.str.contains("p.4").all()


def test_nordic_audio_money_keeps_units_panels_and_vintage():
    rows = pd.read_csv(ROOT / "data/curated/industry_metrics.csv")
    denmark = rows.loc[rows.series_id.eq("dk_df_audiobook_publisher_revenue_2026_vintage")]
    assert denmark.year.tolist() == [2024, 2025]
    assert denmark.value.tolist() == [249.1, 249.5]
    assert denmark.unit.eq("DKK million").all()
    assert denmark.notes.str.contains("224.4", regex=False).all()
    norway = rows.loc[rows.series_id.eq("no_npa_member_audiobook_revenue_2026_vintage")]
    assert norway.year.tolist() == [2022, 2023, 2024, 2025]
    assert norway.value.mul(1000).round().astype(int).tolist() == [319965, 328305, 381121, 410016]
    assert norway.unit.eq("NOK million").all()
    assert norway.publication_date.eq("2026").all()
    assert norway.scope.str.contains("member publishers only").all()
    assert norway.notes.str.contains("membership changes").all()


def test_eurostat_completed_book_definition_is_visible_without_changing_values():
    snapshot = json.loads((ROOT / "data/processed/dashboard_snapshot.json").read_text())
    source = snapshot["queries"]["europe"]["source"]
    definition = source["metricDefinitions"][0]["definition"]
    assert "completed books" in definition
    assert "private households" in definition
    benchmark = snapshot["queries"]["eu_benchmark"]["rows"]
    assert benchmark[0]["participation"] == 52.8
    germany = next(row for row in snapshot["queries"]["europe"]["rows"] if row["country_iso3"] == "DEU")
    assert germany["participation"] is None
