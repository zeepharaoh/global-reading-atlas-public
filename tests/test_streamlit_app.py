"""Exercise the Streamlit companion against the reviewed local snapshot."""

from io import BytesIO
import json
from pathlib import Path

import pandas as pd
import pytest

streamlit = pytest.importorskip("streamlit")
AppTest = pytest.importorskip("streamlit.testing.v1").AppTest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "streamlit_app.py"
SNAPSHOT = ROOT / "data/processed/dashboard_snapshot.json"


@pytest.fixture(scope="module", autouse=True)
def reviewed_input_stays_unchanged():
    original = SNAPSHOT.read_bytes()
    yield
    assert SNAPSHOT.read_bytes() == original


@pytest.fixture
def app():
    return AppTest.from_file(str(APP), default_timeout=20).run()


def widget(elements, label):
    return next(element for element in elements if element.label == label)


def test_all_evidence_pages_render_reviewed_tables_and_charts(app):
    titles = {
        "Audiobooks": "Audiobook *listening*", "Industry": "Book industry",
        "Reading": "Book participation", "Formats": "Paper books, ebooks and audiobooks",
        "Genres": "Genres", "Coverage": "Evidence coverage",
        "Market segments": "Country research segments",
    }
    for page, expected_title in titles.items():
        app.radio(key="atlas_page").set_value(page).run()
        assert not app.exception
        assert app.title[0].value == expected_title
        assert len(app.dataframe) > 0
        assert len(app.get("vega_lite_chart")) > 0


def test_default_audio_chart_uses_exact_four_sweden_observations(app):
    import pyarrow as pa

    assert not app.exception
    assert app.selectbox(key="audio_country").value == "Sweden"
    rows = app.dataframe[0].value
    assert rows["Observation year"].tolist() == [2022, 2023, 2024, 2025]
    assert rows["Reported percentage"].tolist() == [14.0, 15.0, 15.0, 15.0]
    assert rows["Country code"].eq("SWE").all()
    chart = app.get("vega_lite_chart")[0]
    plotted = pa.ipc.open_stream(chart.proto.datasets[0].data.data).read_all().to_pandas()
    assert plotted["year"].tolist() == rows["Observation year"].tolist()
    assert plotted["participation"].tolist() == rows["Reported percentage"].tolist()
    assert app.metric[0].value == "15%"
    assert app.metric[0].label == "Latest in view"
    assert any("**2025**" in element.value for element in app.markdown)


def test_audio_chart_modes_keep_observations_and_unpublished_years(app):
    import pyarrow as pa

    for view, expected_marks in [("Timeline", ["rule", "circle", "text"]), ("Columns", ["bar", "text"])]:
        app.get("button_group")[0].set_value(view).run()
        assert not app.exception
        graph = app.get("vega_lite_chart")[0]
        spec = json.loads(graph.proto.spec)
        assert [layer["mark"]["type"] for layer in spec["layer"]] == expected_marks
        assert spec["layer"][0]["encoding"]["x"]["scale"]["domain"] == [2022, 2023, 2024, 2025, 2026]
        records = pa.ipc.open_stream(graph.proto.datasets[0].data.data).read_all().to_pandas()
        assert records.year.tolist() == [2022, 2023, 2024, 2025]
        assert records.participation.tolist() == [14.0, 15.0, 15.0, 15.0]


def test_audio_bar_inspects_exact_source_and_discards_stale_selection(monkeypatch):
    from types import SimpleNamespace

    records = json.loads(SNAPSHOT.read_text())["queries"]["audiobook_history"]["rows"]
    sweden = next(row for row in records if row["country_iso3"] == "SWE" and row["year"] == 2022)
    italy = next(row for row in records if row["country_iso3"] == "ITA")
    fields = ["country_iso3", "comparison_group", "source_id", "year"]
    actual_chart = streamlit.altair_chart

    def select_first_year(chart, **kwargs):
        event = actual_chart(chart, **kwargs)
        if kwargs.get("key") == "audio_history":
            spec = chart.to_dict()
            assert spec["params"][0]["select"]["fields"] == fields
            assert kwargs["selection_mode"] == "observation"
            return SimpleNamespace(selection={"observation": [{field: sweden[field] for field in fields}]})
        return event

    monkeypatch.setattr(streamlit, "altair_chart", select_first_year)
    app = AppTest.from_file(str(APP), default_timeout=20).run()
    assert not app.exception
    assert app.metric[0].label == "Selected observation"
    assert app.metric[0].value == "14%"
    assert any("**2022**" in item.value for item in app.markdown)
    assert app.main.get("link_button")[0].proto.url == sweden["source_url"]
    app.selectbox(key="audio_country").set_value("Italy").run()
    assert not app.exception
    assert app.metric[0].label == "Latest in view"
    assert any("**2024**" in item.value for item in app.markdown)
    assert app.main.get("link_button")[0].proto.url == italy["source_url"]


def test_unpublished_2026_has_no_national_audio_values(app):
    app.slider(key="atlas_years").set_value((2026, 2026)).run()
    assert not app.exception
    assert app.dataframe[0].value.empty
    assert len(app.metric) == 0
    assert any("Unpublished years are not estimated" in element.value for element in app.info)
    assert app.dataframe[1].value["Observation year"].eq(2026).all()
    assert app.dataframe[1].value["Source ID"].eq("storytel_story_report_2026").all()


def test_canadian_genre_missing_value_stays_visible_in_source_rows(app):
    app.radio(key="atlas_page").set_value("Genres").run()
    app.selectbox(key="genres_year").set_value(2024).run()
    assert not app.exception
    assert app.selectbox(key="genres_country").value == "Canada"
    assert app.selectbox(key="genres_format").value == "Audiobook"
    rows = app.dataframe[0].value
    comics = rows.loc[rows["Genre"].eq("Comics or Graphic Novels")]
    assert len(comics) == 1
    assert comics["Reported percentage"].isna().all()
    assert any("Unavailable observations stay missing" in element.value for element in app.caption)
    assert rows["Country code"].eq("CAN").all()
    assert rows["Observation year"].eq(2024).all()


def test_audiobooks_shows_evidence_without_country_decision_panels(app):
    assert not app.exception
    assert "Research route" not in [element.label for element in app.radio]
    assert "Storytel country case studies" not in [element.label for element in app.get("expander")]
    assert app.selectbox(key="listener_country").value == "Sweden"
    assert not any("Decision route" in element.value.columns for element in app.dataframe)
    assert len(app.get("vega_lite_chart")) >= 2


@pytest.mark.parametrize("page,kind,label,changed,default", [
    ("Industry", "selectbox", "Format in company register", "Print", "All"),
    ("Industry", "selectbox", "Country", "Sweden", "United States"),
    ("Reading", "selectbox", "Geography", "EU members", "All surveyed countries"),
    ("Reading", "selectbox", "Demographic group", "Education", "Age"),
    ("Coverage", "selectbox", "Audit status", "Data extracted", "All"),
])
def test_reset_restores_page_filter_defaults(app, page, kind, label, changed, default):
    app.radio(key="atlas_page").set_value(page).run()
    widget(app.get(kind), label).set_value(changed).run()
    widget(app.button, "Reset filters").click().run()
    assert not app.exception
    assert app.radio(key="atlas_page").value == page
    assert widget(app.get(kind), label).value == default


def test_source_panel_and_download_are_exact_selected_rows(monkeypatch):
    captured = {}
    original_download = streamlit.download_button

    def capture_download(*args, **kwargs):
        if kwargs.get("key"):
            captured[kwargs["key"]] = kwargs.get("data", args[1] if len(args) > 1 else None)
        return original_download(*args, **kwargs)

    monkeypatch.setattr(streamlit, "download_button", capture_download)
    app = AppTest.from_file(str(APP), default_timeout=20).run()
    app.selectbox(key="audio_country").set_value("Canada").run()
    assert not app.exception
    snapshot = json.loads(SNAPSHOT.read_text())
    expected = pd.DataFrame([
        row for row in snapshot["queries"]["audiobook_history"]["rows"]
        if row["country_iso3"] == "CAN"
    ])
    downloaded = pd.read_csv(BytesIO(captured["audio_history_download"]))
    pd.testing.assert_frame_equal(downloaded, expected)
    source = json.loads(app.json[0].value)
    assert source["source"] == snapshot["queries"]["audiobook_history"]["source"]
    assert source["methods"] == snapshot["queries"]["audiobook_history"]["methods"]
    displayed = app.dataframe[0].value
    assert displayed["Observation year"].tolist() == expected["year"].tolist()
    assert displayed["Reported percentage"].tolist() == expected["participation"].tolist()
    assert displayed["Original source"].tolist() == expected["source_url"].tolist()
    assert displayed["Survey base"].tolist() == expected["denominator"].tolist()


def test_genres_country_list_includes_every_reviewed_genre_country(app):
    snapshot = json.loads(SNAPSHOT.read_text())
    app.radio(key="atlas_page").set_value("Genres").run()
    expected = snapshot["queries"]["genre_history"]["rows"] + [
        row for row in snapshot["queries"]["storytel_audio_2026"]["rows"]
        if row["record_type"] == "genre"
    ]
    expected_countries = sorted({row["country"] for row in expected})
    assert len(expected_countries) == 16
    assert app.selectbox(key="genres_country").options == expected_countries
    for country in expected_countries:
        app.selectbox(key="genres_country").set_value(country).run()
        assert not app.exception
        rows = app.dataframe[0].value
        assert not rows.empty
        assert rows["Country"].eq(country).all()
        assert rows["Source ID"].nunique() == 1
        assert rows["Observation year"].nunique() == 1
        if "Record type" in rows:
            assert rows["Record type"].eq("genre").all()
        source = json.loads(app.json[0].value)
        selected_source = app.selectbox(key="genres_source").value
        query_id = "storytel_audio_2026" if selected_source == "storytel_story_report_2026" else "genre_history"
        assert source["source"] == snapshot["queries"][query_id]["source"]
        assert len(app.get("vega_lite_chart")) == 1


def test_france_genre_sources_keep_reader_and_listener_bases_separate(app):
    app.radio(key="atlas_page").set_value("Genres").run()
    app.selectbox(key="genres_country").set_value("France").run()
    assert len(app.selectbox(key="genres_source").options) == 2
    for source_id, expected_count, expected_format in [
        ("cnl_fr", 19, "Paper or digital"),
        ("audible_compass_2025", 5, "Audiobook"),
    ]:
        app.selectbox(key="genres_source").set_value(source_id).run()
        assert not app.exception
        rows = app.dataframe[0].value
        assert rows["Source ID"].eq(source_id).all()
        assert rows["Format"].eq(expected_format).all()
        assert len(rows) == expected_count


def test_sweden_genres_retain_listener_study_definitions(app):
    app.radio(key="atlas_page").set_value("Genres").run()
    app.selectbox(key="genres_country").set_value("Sweden").run()
    assert not app.exception
    rows = app.dataframe[0].value
    assert rows["Country code"].eq("SWE").all()
    assert rows["Observation year"].eq(2026).all()
    assert rows["Record type"].eq("genre").all()
    assert rows["Source ID"].eq("storytel_story_report_2026").all()
    assert len(rows) == 5
    assert any("Latest available observation: 2026" in item.value for item in app.caption)
    assert any("not national reach or Storytel customers" in item.value for item in app.caption)


def test_genres_2026_filter_explains_missing_reader_year_and_keeps_listener_data(app):
    app.radio(key="atlas_page").set_value("Genres").run()
    assert any("Latest available observation: 2025" in item.value for item in app.caption)
    app.slider(key="atlas_years").set_value((2026, 2026)).run()
    assert not app.exception
    assert app.dataframe[0].value.empty
    assert len(app.get("vega_lite_chart")) == 0
    assert any("No reviewed observation for 2026" in item.value for item in app.info)
    assert any("Latest available observation: 2025" in item.value for item in app.caption)
    app.selectbox(key="genres_country").set_value("Sweden").run()
    assert not app.exception
    assert app.dataframe[0].value["Observation year"].eq(2026).all()
    assert len(app.dataframe[0].value) == 5
    assert not any("No reviewed observation for 2026" in item.value for item in app.info)


def test_listener_study_does_not_backfill_selected_2025(app):
    app.radio(key="atlas_page").set_value("Genres").run()
    app.selectbox(key="genres_country").set_value("Sweden").run()
    app.slider(key="atlas_years").set_value((2025, 2025)).run()
    assert not app.exception
    assert app.dataframe[0].value.empty
    assert len(app.get("vega_lite_chart")) == 0
    assert any("Latest available observation: 2026" in item.value for item in app.caption)
    assert any("No reviewed observation for 2025" in item.value for item in app.info)


def test_genre_listener_download_excludes_listening_moments(monkeypatch):
    captured = {}
    original_download = streamlit.download_button

    def capture_download(*args, **kwargs):
        if kwargs.get("key"):
            captured[kwargs["key"]] = kwargs.get("data", args[1] if len(args) > 1 else None)
        return original_download(*args, **kwargs)

    monkeypatch.setattr(streamlit, "download_button", capture_download)
    app = AppTest.from_file(str(APP), default_timeout=20).run()
    app.radio(key="atlas_page").set_value("Genres").run()
    app.selectbox(key="genres_country").set_value("Sweden").run()
    app.selectbox(key="genres_country").set_value("Bulgaria").run()
    assert not app.exception
    snapshot = json.loads(SNAPSHOT.read_text())
    expected = pd.DataFrame([
        row for row in snapshot["queries"]["storytel_audio_2026"]["rows"]
        if row["country_iso3"] == "BGR" and row["record_type"] == "genre"
    ])
    downloaded = pd.read_csv(BytesIO(captured["genres_download"]))
    pd.testing.assert_frame_equal(
        downloaded.astype(object).where(downloaded.notna(), None), expected.astype(object),
    )
    assert app.dataframe[0].value["Record type"].eq("genre").all()


def test_industry_country_and_revenue_controls_show_all_reviewed_series(app):
    snapshot = json.loads(SNAPSHOT.read_text())
    expected = pd.DataFrame(snapshot["queries"]["industry_metrics"]["rows"])
    app.radio(key="atlas_page").set_value("Industry").run()
    assert app.selectbox(key="industry_country").options == sorted(expected.country.unique())
    assert expected.country.nunique() > 2
    assert app.selectbox(key="industry_series").value == "us_apa_audiobook_revenue"
    for country in sorted(expected.country.unique()):
        app.selectbox(key="industry_country").set_value(country).run()
        available = expected.loc[expected.country.eq(country)]
        assert set(app.selectbox(key="industry_series").options) == set(available.metric)
        for series in available.series_id.unique():
            app.selectbox(key="industry_series").set_value(series).run()
            assert not app.exception
            rows = app.dataframe[0].value
            selected = expected.loc[expected.series_id.eq(series)]
            assert rows["Country"].eq(country).all()
            assert rows["Series id"].eq(series).all()
            assert rows["Value"].tolist() == selected.value.tolist()
            assert rows["Unit"].tolist() == selected.unit.tolist()
            assert rows["Original source"].tolist() == selected.source_url.tolist()
            assert rows["Publication date"].tolist() == selected.publication_date.tolist()
            assert any("Published book industry money figures" in item.value for item in app.caption)


def test_industry_unpublished_2026_revenue_is_not_estimated(app):
    app.radio(key="atlas_page").set_value("Industry").run()
    app.selectbox(key="industry_country").set_value("United Kingdom").run()
    app.slider(key="atlas_years").set_value((2026, 2026)).run()
    assert not app.exception
    assert app.dataframe[0].value.empty
    assert len(app.get("vega_lite_chart")) == 0
    assert any("No reviewed observation for 2026" in item.value for item in app.info)
    assert any("Latest available observation: 2025" in item.value for item in app.caption)


def test_coverage_map_uses_local_geometry_and_exact_filtered_evidence(app):
    snapshot = json.loads(SNAPSHOT.read_text())
    expected = pd.DataFrame(snapshot["queries"]["coverage"]["rows"])
    app.radio(key="atlas_page").set_value("Coverage").run()
    assert not app.exception
    assert len(app.dataframe[0].value) == len(expected)
    assert "SGP" in set(app.dataframe[0].value["Country code"])
    context_before = None
    for status in ["All", "Data extracted", "Not researched", "All"]:
        app.selectbox(key="coverage_status_filter").set_value(status).run()
        assert not app.exception
        spec = json.loads(app.get("vega_lite_chart")[0].proto.spec)
        assert all(layer["mark"]["type"] == "geoshape" for layer in spec["layer"])
        assert not any("url" in layer["data"] for layer in spec["layer"])
        context = spec["datasets"][spec["layer"][0]["data"]["name"]]
        selected = spec["datasets"][spec["layer"][1]["data"]["name"]]
        if context_before is None:
            context_before = context
        assert context == context_before
        source_rows = expected if status == "All" else expected.loc[expected.audit_status.eq(status)]
        assert len(app.dataframe[0].value) == len(source_rows)
        assert set(app.dataframe[0].value["Country code"]) == set(source_rows.country_iso3)
        keyed = source_rows.set_index("country_iso3").to_dict(orient="index")
        assert selected["features"]
        for feature in selected["features"]:
            properties = feature["properties"]
            code = properties["country_iso3"]
            assert properties == {"country_iso3": code, **keyed[code]}
            if status != "All":
                assert properties["audit_status"] == status


@pytest.mark.parametrize("selection,report_name,notebook_name", [
    ("Audiobook market analysis", "audiobook_notebook.html", "02_audiobook_market_check.ipynb"),
    ("Reading and listening analysis", "notebook.html", "01_reading_and_listening_analysis.ipynb"),
])
def test_reports_render_inside_streamlit_with_exact_downloads(monkeypatch, selection, report_name, notebook_name):
    captured = {}
    original_download = streamlit.download_button

    def capture_download(*args, **kwargs):
        if kwargs.get("key"):
            captured[kwargs["key"]] = kwargs.get("data", args[1] if len(args) > 1 else None)
        return original_download(*args, **kwargs)

    monkeypatch.setattr(streamlit, "download_button", capture_download)
    app = AppTest.from_file(str(APP), default_timeout=20).run()
    app.radio(key="atlas_page").set_value("Reports").run()
    app.selectbox(key="report_choice").set_value(selection).run()
    assert not app.exception
    assert len(app.slider) == 0
    frames = app.get("iframe")
    assert len(frames) == 1
    report = (ROOT / "outputs" / report_name).read_bytes()
    assert frames[0].proto.src == ""
    assert frames[0].proto.srcdoc == report.decode("utf-8")
    assert frames[0].proto.alt == f"{selection} report"
    assert "script-src 'none'" in frames[0].proto.srcdoc
    assert captured["report_html_download"] == report
    assert captured["report_notebook_download"] == (ROOT / "notebooks" / notebook_name).read_bytes()
    assert not any("github.io" in element.proto.url for element in app.sidebar.get("link_button"))


def test_market_segments_groups_all_countries_without_an_audience_league_table(app):
    import pyarrow as pa

    app.radio(key="atlas_page").set_value("Market segments").run()
    assert not app.exception
    assert len(app.slider) == 0
    assert app.selectbox(key="market_profile_country").value == "Sweden"
    shown = app.dataframe[0].value
    segment_rows = json.loads(SNAPSHOT.read_text())["queries"]["country_segments"]["rows"]
    assert len(shown) == len(segment_rows)
    assert "No extracted evidence" not in set(shown["Research segment"])
    with_money = shown.loc[shown["Research segment"].eq("Audience and audio revenue")]
    assert set(with_money.Country) == {
        row["country"] for row in segment_rows if row["audience"] and row["audio_revenue"]
    }
    assert with_money["Audiobook audience observed"].all()
    assert with_money["Separate audio revenue observed"].all()
    chart = app.get("vega_lite_chart")[0]
    plotted = pa.ipc.open_stream(chart.proto.datasets[0].data.data).read_all().to_pandas()
    assert set(plotted.columns) == {"segment", "countries"}
    assert plotted.countries.sum() == len(shown)
    assert len(app.get("vega_lite_chart")) == 2
    grid = app.get("vega_lite_chart")[1]
    cells = pa.ipc.open_stream(grid.proto.datasets[0].data.data).read_all().to_pandas()
    roster = pd.DataFrame(segment_rows).set_index("country")
    assert cells.country.nunique() == 12
    assert set(cells.country) == set(sorted(roster.index)[:12])
    fields = {"Audience": "audience_latest_year", "Revenue": "audio_revenue_latest_year",
              "Genres": "audio_genre_latest_year", "Activity": "audio_activity_latest_year"}
    for cell in cells.itertuples():
        year = roster.loc[cell.country, fields[cell.measure]]
        assert cell.record == (str(int(year)) if pd.notna(year) else "")
    assert any("not rank profitability, market size or current demand" in item.value for item in app.caption)
    assert any("the grouping is not a 2026 survey" in item.value for item in app.caption)
    assert any("Eurostat 2022, age 16 and over" in item.value for item in app.caption)


def test_market_segment_filters_and_export_keep_exact_selected_rows(monkeypatch):
    captured = {}
    original_download = streamlit.download_button

    def capture_download(*args, **kwargs):
        if kwargs.get("key"):
            captured[kwargs["key"]] = kwargs.get("data", args[1] if len(args) > 1 else None)
        return original_download(*args, **kwargs)

    monkeypatch.setattr(streamlit, "download_button", capture_download)
    app = AppTest.from_file(str(APP), default_timeout=20).run()
    app.radio(key="atlas_page").set_value("Market segments").run()
    app.selectbox(key="market_segment_filter").set_value("Audience evidence, revenue gap").run()
    app.selectbox(key="market_reading_filter").set_value("At or above EU benchmark").run()
    captured.clear()
    app.text_input(key="market_country_search").set_value("fran").run()
    assert not app.exception
    assert app.dataframe[0].value.Country.tolist() == ["France"]
    assert app.selectbox(key="market_profile_country").options == ["France"]
    snapshot = json.loads(SNAPSHOT.read_text())
    expected = pd.DataFrame([
        row for row in snapshot["queries"]["country_segments"]["rows"] if row["country"] == "France"
    ])
    downloaded = pd.read_csv(BytesIO(captured["market_segments_download"]))
    assert captured["market_segments_download"] == expected.to_csv(index=False).encode("utf-8-sig")
    assert downloaded.country.tolist() == ["France"]
    source = json.loads(app.json[0].value)
    assert source["source"] == snapshot["queries"]["country_segments"]["source"]
    assert source["methods"] == snapshot["queries"]["country_segments"]["methods"]
    expected_audience = pd.DataFrame([
        row for row in snapshot["queries"]["audiobook_history"]["rows"] if row["country"] == "France"
    ])
    audience = pd.read_csv(BytesIO(captured["market_audience_download"]))
    pd.testing.assert_frame_equal(
        audience.astype(object).where(audience.notna(), None), expected_audience.astype(object),
        check_dtype=False,
    )
    assert audience.denominator.tolist() == expected_audience.denominator.tolist()
    assert audience.period.tolist() == expected_audience.period.tolist()
    assert audience.evidence_locator.tolist() == expected_audience.evidence_locator.tolist()
    assert "market_audio_money_download" not in captured


def test_market_segments_reset_restores_search_and_profile(app):
    app.radio(key="atlas_page").set_value("Market segments").run()
    app.selectbox(key="market_segment_filter").set_value("Broader book evidence").run()
    app.selectbox(key="market_reading_filter").set_value("Below EU benchmark").run()
    app.text_input(key="market_country_search").set_value("Greece").run()
    assert app.dataframe[0].value.Country.tolist() == ["Greece"]
    widget(app.button, "Reset filters").click().run()
    assert not app.exception
    assert app.radio(key="atlas_page").value == "Market segments"
    assert app.selectbox(key="market_segment_filter").value == "All"
    assert app.selectbox(key="market_reading_filter").value == "All"
    assert app.text_input(key="market_country_search").value == ""
    assert app.selectbox(key="market_profile_country").value == "Sweden"
    assert len(app.dataframe[0].value) == len(json.loads(SNAPSHOT.read_text())["queries"]["country_segments"]["rows"])


def test_market_segments_preserve_unknown_reading_and_unmatched_search(app):
    app.radio(key="atlas_page").set_value("Market segments").run()
    app.text_input(key="market_country_search").set_value("Germany").run()
    assert not app.exception
    germany = app.dataframe[0].value.iloc[0]
    assert germany.Country == "Germany"
    assert germany["Research segment"] == "Audio signals, audience gap"
    assert germany["Comparable reading context"] == "No comparable reading figure"
    assert not germany["Audiobook audience observed"]
    assert any("Missing or unreliable Eurostat results stay missing" in item.value for item in app.caption)
    assert not any("Eurostat 2026" in item.value for item in app.caption)
    app.text_input(key="market_country_search").set_value("[unmatched]").run()
    assert not app.exception
    assert app.dataframe[0].value.empty
    assert any("No countries match these filters" in item.value for item in app.info)
    assert len(app.get("vega_lite_chart")) == 1


def test_market_segments_exclude_countries_without_extracted_data(app):
    app.radio(key="atlas_page").set_value("Market segments").run()
    assert "No extracted evidence" not in app.selectbox(key="market_segment_filter").options
    assert "Afghanistan" not in app.selectbox(key="market_profile_country").options
    app.text_input(key="market_country_search").set_value("Afghanistan").run()
    assert not app.exception
    assert app.dataframe[0].value.empty
    assert any("No countries match these filters" in item.value for item in app.info)


def test_market_country_profiles_join_codes_and_keep_reviewed_window_and_missing_genres(monkeypatch):
    snapshot = json.loads(SNAPSHOT.read_text())
    queries = snapshot["queries"]
    captured = {}
    original_download = streamlit.download_button

    def capture_download(*args, **kwargs):
        if kwargs.get("key"):
            captured[kwargs["key"]] = kwargs.get("data", args[1] if len(args) > 1 else None)
        return original_download(*args, **kwargs)

    monkeypatch.setattr(streamlit, "download_button", capture_download)
    queries["country_segments"]["rows"] = [
        row for row in queries["country_segments"]["rows"] if row["country_iso3"] == "SWE"
    ]
    queries["country_segments"]["rows"][0]["country"] = "Sweden profile alias"
    for query_id in ["audiobook_history", "industry_metrics", "storytel_audio_2026"]:
        rows = [row for row in queries[query_id]["rows"] if row["country_iso3"] == "SWE"]
        queries[query_id]["rows"] = [*rows, {**rows[0], "year": 2021}]
    listener_rows = queries["storytel_audio_2026"]["rows"]
    listener_rows.extend([
        {**listener_rows[0], "format_label": "Print", "genre": "Wrong format"},
        {**listener_rows[0], "genre": "Unpublished genre value", "participation": None},
    ])
    payload = {"queries": {name: queries[name] for name in [
        "country_segments", "audiobook_history", "audiobook_activity", "industry_metrics", "genre_history",
        "storytel_audio_2026", "data_freshness",
    ]}}
    script = (
        "import json\nfrom streamlit_app import market_segments_page\n"
        f"market_segments_page(json.loads({json.dumps(payload)!r}), (2022, 2026))\n"
    )
    app = AppTest.from_string(script, default_timeout=20).run()
    assert not app.exception
    assert app.selectbox(key="market_profile_country").value == "Sweden profile alias"
    audience = pd.read_csv(BytesIO(captured["market_audience_download"]))
    assert audience.country.eq("Sweden").all()
    assert audience.year.tolist() == [2022, 2023, 2024, 2025]
    money = pd.read_csv(BytesIO(captured["market_audio_money_download"]))
    assert money.year.between(2022, 2026).all()
    genres = pd.read_csv(BytesIO(captured["market_storytel_audio_2026_download"]))
    assert genres.format_label.eq("Audiobook").all()
    assert genres.year.eq(2026).all()
    assert genres.record_type.eq("genre").all()
    assert len(genres) == 6
    assert genres.loc[genres.genre.eq("Unpublished genre value"), "participation"].isna().all()


def test_market_segments_keep_finnish_listening_or_downloading_separate(monkeypatch):
    captured = {}
    original_download = streamlit.download_button

    def capture_download(*args, **kwargs):
        if kwargs.get("key"):
            captured[kwargs["key"]] = kwargs.get("data", args[1] if len(args) > 1 else None)
        return original_download(*args, **kwargs)

    monkeypatch.setattr(streamlit, "download_button", capture_download)
    app = AppTest.from_file(str(APP), default_timeout=20).run()
    app.radio(key="atlas_page").set_value("Market segments").run()
    captured.clear()
    app.text_input(key="market_country_search").set_value("Finland").run()
    assert not app.exception
    shown = app.dataframe[0].value.iloc[0]
    assert shown.Country == "Finland"
    assert shown["Research segment"] == "Audio signals, audience gap"
    assert not shown["Audiobook audience observed"]
    assert shown["Listening or download activity"]
    assert "market_audience_download" not in captured
    assert any("not measure pure listening reach or annual participation" in item.value for item in app.caption)
    snapshot = json.loads(SNAPSHOT.read_text())
    expected = pd.DataFrame([
        row for row in snapshot["queries"]["audiobook_activity"]["rows"] if row["country_iso3"] == "FIN"
    ])
    assert captured["market_audio_activity_download"] == expected.to_csv(index=False).encode("utf-8-sig")
    activity = pd.read_csv(BytesIO(captured["market_audio_activity_download"]))
    assert activity.year.tolist() == [2022, 2023, 2024, 2025, 2026]
    assert activity.loc[activity.year.le(2024), "participation"].tolist() == [25.0, 26.0, 26.0]
    assert activity.loc[activity.year.ge(2025), "participation"].isna().all()
    assert activity.loc[activity.year.ge(2025), "status_flag"].eq(".....").all()
    assert any("Question not asked in 2025, 2026" in item.value for item in app.caption)
    assert activity.format_label.eq("Audiobook").all()
    assert activity.period.eq(expected.period.iloc[0]).all()
    assert activity.denominator.eq(expected.denominator.iloc[0]).all()
    assert activity.evidence_locator.tolist() == expected.evidence_locator.tolist()
    for row in activity.itertuples():
        assert f"timeperiod_y={row.year}" in row.evidence_locator


def test_library_chart_keeps_one_network_format_and_published_precision(app):
    snapshot = json.loads(SNAPSHOT.read_text())
    source = pd.DataFrame(snapshot["queries"]["library_lending"]["rows"])
    app.radio(key="atlas_page").set_value("Industry").run()
    assert app.selectbox(key="library_network").value == "OverDrive worldwide"
    assert app.selectbox(key="library_format").value == "Audiobook"
    for network in sorted(source.network.unique()):
        app.selectbox(key="library_network").set_value(network).run()
        available = source.loc[source.network.eq(network)]
        for book_format in sorted(available.format_label.unique()):
            app.selectbox(key="library_format").set_value(book_format).run()
            assert not app.exception
            shown = next(table.value for table in app.dataframe if "Reported loans" in table.value)
            expected = available.loc[available.format_label.eq(book_format)].sort_values("year")
            assert shown["Observation year"].tolist() == expected.year.tolist()
            assert shown["Reported loans"].tolist() == expected.reported_loans.tolist()
            assert shown["Original source"].tolist() == expected.source_url.tolist()
            assert shown["Loans (millions)"].tolist() == expected.loans_millions.tolist()
    app.slider(key="atlas_years").set_value((2026, 2026)).run()
    assert not app.exception
    shown = next(table.value for table in app.dataframe if "Reported loans" in table.value)
    expected = expected.loc[expected.year.eq(2026)]
    assert shown["Reported loans"].tolist() == expected.reported_loans.tolist()
