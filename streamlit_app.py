"""Explore the reviewed Global Reading Atlas snapshot with Streamlit."""

from base64 import b64encode
from datetime import date
import json
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from src.coverage_map import coverage_map_features
from src.streamlit_data import load_snapshot, query_frame, select_rows, source_detail


ROOT = Path(__file__).resolve().parent
SNAPSHOT = ROOT / "data/processed/dashboard_snapshot.json"
PAGES = ["Audiobooks", "Market segments", "Industry", "Reading", "Formats", "Genres", "Coverage", "Reports"]
REPORTS = {
    "Audiobook market analysis": ("outputs/audiobook_notebook.html", "notebooks/02_audiobook_market_check.ipynb"),
    "Reading and listening analysis": ("outputs/notebook.html", "notebooks/01_reading_and_listening_analysis.ipynb"),
}
ASSETS = ROOT / "dashboard/src/content/assets"
STYLE_FILES = (ROOT / "src/streamlit_atlas.css", ASSETS / "fonts/bodoni-moda.woff2",
               ASSETS / "fonts/bodoni-moda-italic.woff2", ASSETS / "fonts/dm-sans.woff2", ASSETS / "reading-sculpture.webp")
PLUM = "#ab8f9f"
FORMAT_COLORS = {"Print": "#819bb1", "Ebook": "#b0a177", "Audiobook": PLUM}
NAV_ICONS = {
    "Audiobooks": "headphones", "Market segments": "travel_explore", "Industry": "monitoring",
    "Reading": "menu_book", "Formats": "layers", "Genres": "category", "Coverage": "public",
    "Reports": "article",
}
COVERAGE_COLORS = {
    "Data extracted": "#ac91a4", "Reviewed, missing result": "#ce9e7a",
    "Public source documented": "#859caf", "Candidate only": "#a7a48a", "Not researched": "#646471",
}
LABELS = {
    "country_iso3": "Country code", "participation": "Reported percentage", "year": "Observation year",
    "source_url": "Original source", "evidence_locator": "Exact table or page",
    "denominator": "Survey base", "population": "Reference population", "period": "Recall period",
    "comparison_group": "Measure family", "format_label": "Format", "source_id": "Source ID",
    "publication_date": "Publication date", "reviewed_at": "Footprint review date",
    "group_presence": "Group presence", "brand_presence": "Brand presence",
    "latest_observation_year": "Latest observation year", "last_checked_at": "Last source check",
    "segment": "Research segment", "next_research_step": "Next research step",
    "audience": "Audiobook audience observed", "audio_revenue": "Separate audio revenue observed",
    "audio_genres": "Audiobook genres observed", "book_evidence": "Broader book evidence observed",
    "audio_activity": "Listening or download activity",
    "audio_activity_latest_year": "Latest listening or download observation",
    "audience_latest_year": "Latest audience observation", "audio_revenue_latest_year": "Latest audio revenue observation",
    "audio_genre_latest_year": "Latest audio genre observation", "reading_participation_pct": "Book participation (%)",
    "reading_observation_year": "Book participation year", "eu_benchmark_pct": "EU27 book participation (%)",
    "reading_context": "Comparable reading context", "reading_reliability": "Reading reliability",
}


@st.cache_data(show_spinner=False)
def read_reviewed_snapshot(path: str, modified: int, size: int) -> dict:
    return load_snapshot(path)


@st.cache_data(show_spinner=False)
def read_map_geometry(path: str, modified: int, size: int) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False, max_entries=1)
def atlas_styles(asset_versions):
    stylesheet, display_font, italic_font, body_font, sculpture = STYLE_FILES
    faces = []
    for name, font, style, weights in [("Atlas Bodoni", display_font, "normal", "400 500"),
                                       ("Atlas Bodoni", italic_font, "italic", "400"),
                                       ("Atlas Sans", body_font, "normal", "400 700")]:
        data = b64encode(font.read_bytes()).decode("ascii")
        faces.append(f"@font-face{{font-family:'{name}';src:url(data:font/woff2;base64,{data}) format('woff2');"
                     f"font-style:{style};font-weight:{weights};font-display:swap}}")
    image = b64encode(sculpture.read_bytes()).decode("ascii")
    return ("<style>" + "".join(faces) + f":root{{--atlas-sculpture:url(data:image/webp;base64,{image})}}"
            + stylesheet.read_text(encoding="utf-8") + "</style>")


def show_chart(chart, **options):
    themed = (chart.configure(background="transparent", font="Atlas Sans")
              .configure_view(stroke=None)
              .configure_axis(gridOpacity=0.3, labelPadding=6, titlePadding=10, tickSize=0))
    return st.altair_chart(themed, **options)


def chapter_heading(title, total, label):
    with st.container(key="atlas_chapter"):
        name, scope = st.columns([2.6, 1], vertical_alignment="center")
        name.title(title)
        scope.metric(label, str(total))


def coverage_map_chart(coverage):
    geometry_path = ROOT / "data/raw/world_boundaries.geojson"
    info = geometry_path.stat()
    raw = read_map_geometry(str(geometry_path), info.st_mtime_ns, info.st_size)
    geometry = {
        "type": "FeatureCollection",
        "features": [feature for feature in raw["features"] if feature["properties"].get("ADM0_A3") != "ATA"],
    }
    context = {
        "type": "FeatureCollection",
        "features": [{"type": "Feature", "geometry": feature["geometry"], "properties": {}}
                     for feature in geometry["features"]],
    }
    selected = coverage_map_features(coverage, geometry)
    data_format = alt.DataFormat(property="features", type="json")
    background = alt.Chart(alt.InlineData(values=context, format=data_format)).mark_geoshape(
        fill="#53535e", stroke="#8d8a95", strokeWidth=0.35,
    )
    foreground = alt.Chart(alt.InlineData(values=selected, format=data_format)).mark_geoshape(
        stroke="#45424c", strokeWidth=0.4,
    ).encode(
        color=alt.Color(
            "properties.audit_status:N", title="Source review status",
            scale=alt.Scale(domain=list(COVERAGE_COLORS), range=list(COVERAGE_COLORS.values())),
            legend=alt.Legend(orient="bottom", columns=2, labelLimit=260),
        ),
        tooltip=[
            alt.Tooltip("properties.country:N", title="Country or territory"),
            alt.Tooltip("properties.audit_status:N", title="Source review status"),
            alt.Tooltip("properties.book_participation:N", title="Book participation evidence"),
            alt.Tooltip("properties.audiobook_separate:N", title="Audiobook evidence"),
            alt.Tooltip("properties.genre_detail:N", title="Genre evidence"),
            alt.Tooltip("properties.research_gap:N", title="Remaining research gap"),
        ],
    )
    show_chart(
        (background + foreground).project(type="equalEarth").properties(height=400),
        width="stretch", key="coverage_map",
    )
    st.caption("Colours show source review status. Hover over a coloured country for its evidence details. Neutral outlines provide geographic context outside the selected status.")
    st.caption("Natural Earth boundaries are simplified and small territories may be absent at this scale. The complete country and territory roster remains in the table below.")


def label(column):
    return LABELS.get(column, column.replace("_", " ").capitalize())


def reset_filters():
    for key in list(st.session_state):
        if key != "atlas_page":
            del st.session_state[key]


def within_years(frame, years):
    return frame.loc[frame.year.between(*years)].copy()


def choose(title, values, key, preferred=None):
    options = sorted(pd.Series(values).dropna().unique().tolist())
    if not options:
        return None
    index = options.index(preferred) if preferred in options else 0
    return st.selectbox(title, options, index=index, key=key)


def evidence(snapshot, query_id, rows, key):
    with st.expander("Source data and definitions"):
        st.caption(source_detail(snapshot, query_id).get("label", "Reviewed evidence"))
        shown = rows.rename(columns=label)
        if query_id == "library_lending":
            shown = shown.rename(columns={"Recall period": "Reporting period", "Loans millions": "Loans (millions)"})
        st.dataframe(
            shown, hide_index=True, width="stretch", key=f"{key}_data",
            column_config={"Original source": st.column_config.LinkColumn(display_text="Open source")},
        )
        st.download_button(
            "Download these rows", rows.to_csv(index=False).encode("utf-8-sig"),
            file_name=f"atlas_{query_id}.csv", mime="text/csv", key=f"{key}_download",
        )
        st.json({
            "source": source_detail(snapshot, query_id),
            "methods": snapshot["queries"][query_id]["methods"],
        }, expanded=False)
        if "source_id" in rows:
            checks = select_rows(query_frame(snapshot, "data_freshness"), {
                "source_id": rows.source_id.dropna().unique().tolist(),
            })
            if not checks.empty:
                st.caption("Observation years and source check dates describe different things.")
                st.dataframe(checks.rename(columns=label), hide_index=True, width="stretch")


def observation_status(snapshot, available, years, value_column="participation"):
    observed = available.loc[available[value_column].notna()] if value_column in available else available
    if observed.empty:
        st.caption("No reviewed observation is available for this survey profile.")
        return
    latest = int(observed.year.max())
    parts = [f"Latest available observation: {latest}"]
    if "source_id" in available:
        checks = select_rows(query_frame(snapshot, "data_freshness"), {
            "source_id": available.source_id.dropna().unique().tolist(),
        })
        checked = pd.to_datetime(checks.last_checked_at, format="mixed", errors="coerce", utc=True).max()
        if pd.notna(checked):
            parts.append("Latest source check: " + checked.strftime("%d %B %Y") + " (UTC)")
    st.caption(" · ".join(parts))
    if years[1] not in set(observed.year.astype(int)):
        st.info(f"No reviewed observation for {years[1]} in this selection. Missing years are not estimated.")


def population_note(rows):
    if rows.empty:
        return
    parts = []
    for column in ["denominator", "population", "period"]:
        if column in rows:
            values = rows[column].dropna().unique().tolist()
            parts.append(f"{label(column)}: " + "; ".join(str(value) for value in values))
    st.caption(" · ".join(parts))


def percentages(rows, category, key, group=None, axis_title="Reported percentage"):
    observed = rows.loc[rows.participation.notna()].copy()
    if observed.empty:
        st.info("No verified percentage is available for this selection.")
        return
    encoding = {
        "x": alt.X("participation:Q", title=axis_title, axis=alt.Axis(tickCount=5, labelExpr="datum.value + '%'"), scale=alt.Scale(domain=[0, 100])),
        "y": alt.Y(f"{category}:N", title=None, sort="-x", axis=alt.Axis(labelLimit=175, labelOverlap=False)),
        "tooltip": [alt.Tooltip(f"{category}:N", title=label(category)),
                    alt.Tooltip("participation:Q", title="Percent", format=".1f")],
    }
    if group:
        groups = sorted(observed[group].unique())
        encoding.update({
            "yOffset": alt.YOffset(f"{group}:N"),
            "color": alt.Color(f"{group}:N", title=label(group), scale=alt.Scale(
                domain=groups, range=[FORMAT_COLORS.get(value, PLUM) for value in groups],
            )),
        })
        encoding["tooltip"].append(alt.Tooltip(f"{group}:N", title=label(group)))
    else:
        encoding["color"] = alt.value(PLUM)
    height = max(200, min(1000, 25 * len(observed)))
    base = alt.Chart(observed).encode(**encoding)
    if group:
        highlight = alt.selection_point(fields=[group], bind="legend")
        chart = base.mark_bar(cornerRadiusEnd=3).encode(
            opacity=alt.condition(highlight, alt.value(1), alt.value(0.18)),
        ).add_params(highlight)
    elif key in {"listener_results", "genre_chart"}:
        stems = base.mark_rule(strokeWidth=2.5).encode(x2=alt.X2(datum=0))
        points = base.mark_circle(size=100, stroke="#655567", strokeWidth=1)
        values = base.mark_text(dx=11, align="left", fontSize=11).encode(
            color=alt.value("currentColor"), text=alt.Text("participation:Q", format=".3~g"),
        ).transform_filter("datum.participation < 94")
        chart = stems + points + values
    else:
        bars = base.mark_bar(cornerRadiusEnd=3, height=alt.RelativeBandSize(band=0.64))
        values = base.mark_text(align="right", dx=-5, fontSize=11, fontWeight=600).encode(
            color=alt.value("#19161d"), text=alt.Text("participation:Q", format=".3~g"),
        ).transform_filter("datum.participation >= 12 && width > 350")
        chart = bars + values
    show_chart(chart.properties(height=height), width="stretch", key=key)
    missing = rows.loc[rows.participation.isna()]
    if not missing.empty:
        st.caption("Unavailable observations stay missing: " + "; ".join(missing[category].astype(str).unique()))


def format_history_chart(rows, years):
    observed = rows.loc[rows.participation.notna()]
    if observed.empty:
        st.info("No verified observations in the selected years. Unpublished years are not estimated.")
        return
    formats = sorted(observed.format_label.unique())
    highlight = alt.selection_point(fields=["format_label"], bind="legend")
    chart = alt.Chart(observed).mark_bar(cornerRadiusEnd=3).encode(
        x=alt.X("year:O", title=None, axis=alt.Axis(labelAngle=0),
                scale=alt.Scale(domain=list(range(years[0], years[1] + 1)), padding=0.25)),
        xOffset=alt.XOffset("format_label:N", sort=formats),
        y=alt.Y("participation:Q", title="Reported percentage", scale=alt.Scale(domain=[0, 100]),
                axis=alt.Axis(tickCount=5, labelExpr="datum.value + '%'")),
        color=alt.Color("format_label:N", title=None,
                        scale=alt.Scale(domain=formats, range=[FORMAT_COLORS[value] for value in formats]),
                        legend=alt.Legend(orient="bottom")),
        opacity=alt.condition(highlight, alt.value(1), alt.value(0.18)),
        tooltip=[alt.Tooltip("year:O", title="Observation year"), alt.Tooltip("format_label:N", title="Format"),
                 alt.Tooltip("participation:Q", title="Percent", format=".3~g"),
                 alt.Tooltip("denominator:N", title="Survey base"), alt.Tooltip("period:N", title="Recall period")],
    ).add_params(highlight)
    show_chart(chart.properties(height=270), width="stretch", key="format_history")
    st.caption("Select a format in the legend to highlight it. Blank positions have no published observation.")


def audiobook_observation_chart(observed, years, view):
    fields = ["country_iso3", "comparison_group", "source_id", "year"]
    selection = alt.selection_point(name="observation", fields=fields, toggle=False, clear="dblclick")
    chart = alt.Chart(observed).encode(
        x=alt.X("year:O", title=None, axis=alt.Axis(labelAngle=0),
                scale=alt.Scale(domain=list(range(years[0], years[1] + 1)), padding=0.32)),
        y=alt.Y("participation:Q", title="Reported percentage", scale=alt.Scale(zero=True),
                axis=alt.Axis(tickCount=5, labelExpr="datum.value + '%'")),
        tooltip=[alt.Tooltip("year:O", title="Observation year"),
                 alt.Tooltip("participation:Q", title="Percent", format=".3~g"),
                 alt.Tooltip("population:N", title="Survey population"),
                 alt.Tooltip("period:N", title="Recall period")],
    )
    hover = alt.selection_point(name="hover_year", fields=["year"], on="pointerover", clear="pointerout", empty=False)
    selected_opacity = alt.condition(selection, alt.value(1), alt.value(0.38))
    if view == "Timeline":
        stems = chart.mark_rule(color=PLUM, strokeWidth=1.6).encode(y2=alt.Y2(datum=0), opacity=selected_opacity)
        points = chart.mark_circle(cursor="pointer", color=PLUM, stroke="#725d70", strokeWidth=1.25).encode(
            size=alt.condition(hover, alt.value(430), alt.value(220)), opacity=selected_opacity,
        ).add_params(selection, hover)
        marks = stems + points
    else:
        marks = chart.mark_bar(cursor="pointer", cornerRadiusEnd=3).encode(
            color=alt.condition(hover, alt.value("#a8998d"), alt.value(PLUM)), opacity=selected_opacity,
        ).add_params(selection, hover)
    values = chart.mark_text(dy=-16, fontWeight=600, color="currentColor").encode(text=alt.Text("participation:Q", format=".3~g"))
    event = show_chart((marks + values).properties(height=220, padding={"top": 21}),
                       width="stretch", key="audio_history", on_select="rerun", selection_mode="observation")
    picked = event.selection.get("observation", [])
    if picked:
        # Resolve clicks against the current filters before displaying any source or value.
        selected = select_rows(observed, {field: picked[0].get(field) for field in fields})
        if not selected.empty:
            return selected.iloc[0], "Selected observation"
    return observed.sort_values("year").iloc[-1], "Latest in view"


def audiobook_page(snapshot, years):
    history = query_frame(snapshot, "audiobook_history")
    reviewed = history.loc[history.participation.notna()]
    with st.container(key="audio_hero"):
        st.title("Audiobook *listening*")
        st.caption(f"Audience surveys in {reviewed.country_iso3.nunique()} countries · "
                   f"{int(reviewed.year.min())} to {int(reviewed.year.max())}")
        st.markdown("[Listening history](#listening-history) [Listener genres](#listener-genres)")
    left, right, chart_control = st.columns([1.2, 1.65, 1])
    with left:
        country = choose("Country", history.country, "audio_country", "Sweden")
    country_rows = select_rows(history, {"country": country})
    with right:
        measure = choose("Measure family", country_rows.comparison_group, "audio_measure")
    with chart_control:
        view = st.segmented_control("Chart view", ["Timeline", "Columns"], default="Timeline", required=True,
                                    key="audio_chart_view")
    available = select_rows(country_rows, {"comparison_group": measure})
    rows = within_years(available, years)
    observed = rows.loc[rows.participation.notna()]
    with st.container(border=True, key="audio_panel"):
        st.subheader(f"Audiobook listening in {country}", anchor="listening-history")
        if observed.empty:
            st.info("No verified observations in the selected years. Unpublished years are not estimated.")
        else:
            plot, detail = st.columns([2.2, 1], gap="medium")
            with plot:
                current, metric_label = audiobook_observation_chart(observed, years, view)
                st.caption("Select an observation to inspect its survey. Blank years have no published result.")
            with detail.container(key="observation_detail"):
                st.metric(metric_label, f"{current.participation:g}%")
                st.markdown(f"**{int(current.year)}** · {current.period}")
                st.caption(current.population)
                st.link_button("Open survey source", current.source_url, icon=":material/open_in_new:")
    population_note(available)
    observation_status(snapshot, available, years)
    st.caption("National participation, daily reach and reader subsets have different bases. No country ranking is made.")
    evidence(snapshot, "audiobook_history", rows, "audio_history")

    st.subheader("Genres and listening moments among listeners", anchor="listener-genres")
    st.caption("Separate 2026 survey commissioned by Storytel. These results describe audiobook listeners, not national reach or Storytel customers.")
    listener = query_frame(snapshot, "storytel_audio_2026")
    left, right = st.columns(2)
    with left:
        listener_country = choose("Listener study country", listener.country, "listener_country", "Sweden")
    with right:
        kind = st.selectbox("Listener question", ["Genres", "Listening moments"], key="listener_kind")
    available = select_rows(listener, {
        "country": listener_country, "record_type": "genre" if kind == "Genres" else "moment",
    })
    selected = within_years(available, years)
    observation_status(snapshot, available, years)
    population_note(available)
    st.caption("A listener can appear in several categories, so these percentages overlap and do not add up to 100%. Only five published options are shown; unlisted options are unreported.")
    percentages(selected, "item", "listener_results", axis_title="Listeners selecting each option (%)")
    evidence(snapshot, "storytel_audio_2026", selected, "listener_results")


def library_lending(snapshot, years):
    if not snapshot["queries"].get("library_lending", {}).get("rows"):
        return
    all_loans = query_frame(snapshot, "library_lending")
    st.subheader("Digital library loans", anchor="library-loans")
    left, right = st.columns(2)
    with left:
        network = choose("Library network", all_loans.network, "library_network", "OverDrive worldwide")
    network_loans = select_rows(all_loans, {"network": network})
    with right:
        book_format = choose("Loan format", network_loans.format_label, "library_format", "Audiobook")
    available = select_rows(network_loans, {"format_label": book_format})
    rows = within_years(available, years).dropna(subset=["loans_millions"]).sort_values("year")
    st.caption("One reader can borrow several books. Network coverage can change each year. "
               "The figures use each source’s precision and reporting period.")
    if rows.empty:
        st.info("No reviewed library loan figures for this network and format in the selected years.")
    else:
        latest = rows.iloc[-1]
        st.markdown(f"**{latest.reported_loans}** · {book_format} loans in {int(latest.year)}")
        st.caption(latest.population)
        plot = alt.Chart(rows).mark_bar(color=PLUM, cornerRadiusEnd=4).encode(
            x=alt.X("year:O", title="Observation year", axis=alt.Axis(labelAngle=0),
                    scale=alt.Scale(domain=list(range(years[0], years[1] + 1)), padding=0.28)),
            y=alt.Y("loans_millions:Q", title="Loans (millions)", scale=alt.Scale(zero=True)),
            tooltip=[alt.Tooltip("year:O", title="Observation year"), alt.Tooltip("reported_loans:N", title="Reported loans"),
                     alt.Tooltip("period:N", title="Reporting period"), alt.Tooltip("publication_date:N", title="Published")],
        )
        show_chart(plot.properties(height=230), width="stretch", key="library_loan_history")
        missing = sorted(set(range(years[0], years[1] + 1)) - set(rows.year))
        if missing:
            st.caption("No reviewed figure for " + ", ".join(map(str, missing)) + ".")
    evidence(snapshot, "library_lending", rows, "library_lending")


def industry_page(snapshot, years):
    industry = query_frame(snapshot, "industry_metrics")
    countries = sorted(industry.country.unique())
    chapter_heading("Book industry", len(countries), "Countries with monetary evidence")
    st.caption("Published book industry money figures include publisher revenue, retail turnover and other reported sales values. Audience measures are in Audiobooks and Reading.")

    left, right = st.columns(2)
    with left:
        country = choose("Country", countries, "industry_country", "United States")
    names = select_rows(industry, {"country": country}).drop_duplicates("series_id").set_index("series_id")
    series_options = names.index.tolist()
    preferred = next((value for value in series_options if "audio" in names.loc[value, "metric"].lower()), series_options[0])
    if st.session_state.get("industry_series") not in series_options:
        st.session_state["industry_series"] = preferred
    with right:
        series = st.selectbox("Revenue measure", series_options, index=series_options.index(preferred),
                              key="industry_series", format_func=lambda value: names.loc[value, "metric"])
    st.subheader(f"{country}: {names.loc[series, 'metric']}")
    available = select_rows(industry, {"series_id": series})
    rows = within_years(available, years)
    observation_status(snapshot, available, years, "value")
    st.caption(names.loc[series, "scope"])
    if rows.empty:
        st.info("No published observations in the selected years.")
    else:
        unit = names.loc[series, "unit"]
        billions = unit.endswith(" million") and available.value.abs().max() >= 1000
        divisor = 1000 if billions else 1
        display_unit = unit
        if unit.endswith(" million"):
            display_unit = f"{'billion' if billions else 'million'} {unit.removesuffix(' million')}"
        chart_rows = rows.assign(amount=rows.value / divisor)
        chart_rows["amount_label"] = chart_rows.amount.map(
            lambda value: f"{value:,.2f}".rstrip("0").rstrip(".") + f" {display_unit}"
        )
        chart = alt.Chart(chart_rows).encode(
            x=alt.X("year:O", title="Year", axis=alt.Axis(labelAngle=0),
                    scale=alt.Scale(domain=list(range(years[0], years[1] + 1)), padding=0.28)),
            y=alt.Y("amount:Q", title=display_unit, axis=alt.Axis(format=".2~f"), scale=alt.Scale(zero=True)),
            tooltip=[alt.Tooltip("year:O", title="Year"), alt.Tooltip("amount_label:N", title="Amount")],
        )
        show_chart((
            chart.mark_bar(color=PLUM, cornerRadiusEnd=5)
            + chart.mark_text(dy=-8, fontWeight=600, color="currentColor").encode(
                text=alt.condition("width >= 430", alt.Text("amount_label:N"), alt.value("")),
            )
        ).properties(height=340), width="stretch", key="industry_history")
    st.caption("Each chart keeps one source definition and currency. Publisher receipts, retail turnover and operating revenue measure different parts of the market. These values cannot form a country ranking. Report vintages and unpublished years remain visible.")
    evidence(snapshot, "industry_metrics", rows, "industry")

    library_lending(snapshot, years)

    st.subheader("Company and service register")
    companies = query_frame(snapshot, "companies")
    company_count = len(companies)
    book_format = st.selectbox("Format in company register", ["All", "Print", "Ebook", "Audiobook"],
                               key="company_format")
    if book_format != "All":
        companies = companies.loc[companies.formats.str.contains(book_format, regex=False, na=False)].copy()
    st.caption(f"The register covers {company_count} reviewed companies and services. Parent and brand entries overlap. Company totals may include other book formats and services.")
    st.dataframe(companies.rename(columns=label), hide_index=True, width="stretch",
                 column_config={"Original source": st.column_config.LinkColumn(display_text="Open source")})
    evidence(snapshot, "companies", companies, "companies")


def market_evidence_grid(countries):
    page_size = 12
    if len(countries) > page_size:
        starts = list(range(0, len(countries), page_size))
        start = st.selectbox(
            "Countries in grid", starts, key="market_grid_page",
            format_func=lambda offset: f"{countries.iloc[offset].country} to "
                                       f"{countries.iloc[min(offset + page_size, len(countries)) - 1].country}",
        )
        countries = countries.iloc[start:start + page_size]
    measures = {
        "Audience": "audience_latest_year", "Revenue": "audio_revenue_latest_year",
        "Genres": "audio_genre_latest_year", "Activity": "audio_activity_latest_year",
    }
    cells = countries[["country", *measures.values()]].rename(columns={v: k for k, v in measures.items()}).melt(
        id_vars="country", var_name="measure", value_name="latest_year",
    )
    cells["record"] = cells.latest_year.map(lambda year: str(int(year)) if pd.notna(year) else "")
    cells["status"] = cells.record.replace("", "No reviewed figure")
    grid = alt.Chart(cells).encode(
        x=alt.X("measure:N", sort=list(measures), title=None,
                axis=alt.Axis(orient="top", labelAngle=0, labelLimit=72, labelPadding=6)),
        y=alt.Y("country:N", title=None, sort=countries.country.tolist(), axis=alt.Axis(labelLimit=140)),
        tooltip=[alt.Tooltip("country:N", title="Country"), alt.Tooltip("measure:N", title="Audiobook evidence"),
                 alt.Tooltip("status:N", title="Latest observation")],
    )
    blocks = grid.mark_rect(cornerRadius=4, stroke="#373642", strokeWidth=1.25).encode(
        color=alt.condition("datum.record !== ''", alt.value(PLUM), alt.value("#535561")),
    )
    labels = grid.mark_text(color="#17131b", fontWeight=600, fontSize=11).encode(text="record:N")
    show_chart((blocks + labels).properties(height=25 * len(countries)), width="stretch", key="market_grid")
    st.caption("Cells show the latest reviewed year for each audiobook measure. Activity combines listening or downloading. Blank cells have no extracted figure for that measure. Countries with four blanks have evidence about books more broadly.")


def market_segments_page(snapshot, years):
    countries = query_frame(snapshot, "country_segments")
    chapter_heading("Country research segments", len(countries), "Countries with extracted data")
    start = int(countries.observation_start_year.min())
    end = int(countries.observation_end_year.max())
    st.caption("Groups describe the public evidence available for researching market opportunities. They do not rank profitability, market size or current demand. No extracted evidence does not mean no readers or listeners.")
    st.caption(f"This view uses reviewed observations from {start} to {end}. Source dates, survey populations and recall periods remain attached to each country's evidence; the grouping is not a {end} survey.")
    segment_order = [
        "Audience and audio revenue", "Audience evidence, revenue gap", "Audio signals, audience gap",
        "Broader book evidence",
    ]
    counts = countries.groupby("segment", as_index=False).size().rename(columns={"size": "countries"})
    st.subheader("Available evidence across the country roster")
    show_chart(alt.Chart(counts).mark_bar(color=PLUM).encode(
        x=alt.X("countries:Q", title="Countries and territories", axis=alt.Axis(format="d", tickCount=6, tickMinStep=1)),
        y=alt.Y("segment:N", title=None, sort=segment_order, axis=alt.Axis(labelLimit=280)),
        tooltip=[alt.Tooltip("segment:N", title="Research segment"),
                 alt.Tooltip("countries:Q", title="Countries and territories", format="d")],
    ).properties(height=240), width="stretch", key="market_segment_counts")
    st.caption("The bars count countries and territories with extracted numeric observations. Countries without data are excluded. The counts do not measure audiences, revenue or opportunity size, and remain unchanged by the filters below.")
    left, middle, right = st.columns(3)
    with left:
        segment = st.selectbox("Research segment", ["All", *segment_order], key="market_segment_filter")
    with middle:
        context = st.selectbox("Comparable reading context", [
            "All", "At or above EU benchmark", "Below EU benchmark", "No comparable reading figure",
        ], key="market_reading_filter")
    with right:
        search = st.text_input("Search countries", key="market_country_search").strip()
    selected = countries.copy()
    if segment != "All":
        selected = select_rows(selected, {"segment": segment})
    if context != "All":
        selected = select_rows(selected, {"reading_context": context})
    if search:
        selected = selected.loc[selected.country.str.contains(search, case=False, regex=False, na=False)].copy()
    selected = selected.sort_values("country")
    st.caption(f"{len(selected)} of {len(countries)} countries and territories match these filters.")
    columns = [
        "country", "segment", "audience", "audio_activity", "audio_revenue", "audio_genres", "reading_context",
        "audience_latest_year", "audio_revenue_latest_year", "audio_genre_latest_year", "next_research_step",
    ]
    if not selected.empty:
        st.subheader("Audiobook evidence by country")
        market_evidence_grid(selected)
    with st.expander("Country table"):
        st.dataframe(selected[columns].rename(columns=label), hide_index=True, width="stretch",
                     key="market_segment_table")
    evidence(snapshot, "country_segments", selected, "market_segments")
    if selected.empty:
        st.info("No countries match these filters. Change a filter or use Reset filters.")
        return

    st.subheader("Country evidence and next research step")
    country = choose("Country research profile", selected.country, "market_profile_country", "Sweden")
    profile = selected.loc[selected.country.eq(country)].iloc[0]
    st.write(f"Research segment: {profile.segment}")
    st.write(profile.next_research_step)
    if pd.notna(profile.reading_participation_pct):
        st.caption(
            f"Comparable reading context: Eurostat {int(profile.reading_observation_year)}, age 16 and over. "
            f"Book participation: {profile.reading_participation_pct:.1f}%; published EU27 aggregate: "
            f"{profile.eu_benchmark_pct:.1f}%. This includes paper books, ebooks and audiobooks. "
            "It is not a separate audiobook measure or a current demand estimate."
        )
    else:
        st.caption("No comparable reading figure is available for this country. Missing or unreliable Eurostat results stay missing.")

    st.subheader("Audiobook audience observations")
    st.caption("Each survey retains its own population and period. Annual participation, daily or weekly reach, lifetime experience and reader subsets are different measures; the percentages are not pooled or ranked.")
    country_filter = {"country_iso3": profile.country_iso3}
    audience = within_years(select_rows(query_frame(snapshot, "audiobook_history"), country_filter), (start, end))
    if audience.empty:
        st.caption("No reviewed standalone audiobook audience observation is available for this country.")
    else:
        shown = audience[["year", "participation", "denominator", "period", "source_id"]]
        st.dataframe(shown.rename(columns=label), hide_index=True, width="stretch", key="market_audience_table")
        evidence(snapshot, "audiobook_history", audience, "market_audience")

    activity = within_years(select_rows(query_frame(snapshot, "audiobook_activity"), {
        **country_filter, "format_label": "Audiobook",
    }), (start, end))
    if not activity.empty:
        st.subheader("Listening or download activity")
        st.caption("These questions combine listening to or downloading audiobooks. They do not measure pure listening reach or annual participation. The population and recall period stay attached to every row; these figures remain separate from the audience observations above.")
        if "status_flag" in activity:
            not_asked = sorted(activity.loc[activity.status_flag.eq("....."), "year"].dropna().astype(int).unique())
            if not_asked:
                st.caption("Question not asked in " + ", ".join(map(str, not_asked)) + ". These percentages remain missing; no values are estimated.")
        shown = activity[["year", "participation", "denominator", "period", "source_id"]]
        st.dataframe(shown.rename(columns=label), hide_index=True, width="stretch", key="market_audio_activity_table")
        evidence(snapshot, "audiobook_activity", activity, "market_audio_activity")

    st.subheader("Separate audiobook monetary evidence")
    series = str(profile.audio_revenue_series_ids or "").split("; ")
    money = within_years(select_rows(query_frame(snapshot, "industry_metrics"), {
        **country_filter, "series_id": series,
    }), (start, end))
    if money.empty:
        st.caption("No reviewed separate audiobook monetary series is available for this country. Company totals and combined digital revenue do not fill this gap.")
    else:
        shown = money[["year", "metric", "value", "unit", "scope", "publication_date"]]
        st.dataframe(shown.rename(columns=label), hide_index=True, width="stretch", key="market_audio_money_table")
        st.caption("Publisher receipts, retail turnover and subscription spending keep their source currencies and scopes. They do not form a comparable country revenue ranking.")
        evidence(snapshot, "industry_metrics", money, "market_audio_money")

    st.subheader("Audiobook genre evidence")
    genres = within_years(select_rows(query_frame(snapshot, "genre_history"), {
        **country_filter, "format_label": "Audiobook",
    }), (start, end))
    listener_genres = within_years(select_rows(query_frame(snapshot, "storytel_audio_2026"), {
        **country_filter, "record_type": "genre", "format_label": "Audiobook",
    }), (start, end))
    if genres.empty and listener_genres.empty:
        st.caption("No reviewed audiobook genre observations are available for this country. General book genres do not establish audiobook preferences.")
    else:
        st.caption("Genre percentages describe each source's reader or listener base. Multiple responses can overlap, and unreported genres stay unreported.")
        for query_id, rows in [("genre_history", genres), ("storytel_audio_2026", listener_genres)]:
            if rows.empty:
                continue
            shown = rows[["year", "genre", "participation", "denominator", "period", "source_id"]]
            st.dataframe(shown.rename(columns=label), hide_index=True, width="stretch", key=f"market_{query_id}_table")
            evidence(snapshot, query_id, rows, f"market_{query_id}")


def reading_page(snapshot, years):
    baseline = query_frame(snapshot, "europe")
    surveyed = baseline.loc[baseline.participation.notna()]
    chapter_heading("Book participation", surveyed.country.nunique(), "Countries with a 2022 figure")
    st.caption("Comparable Eurostat 2022 observations among people aged 16 and over in private households. The measure counts completed paper books, ebooks and audiobooks, and excludes podcasts.")
    left, right = st.columns(2)
    with left:
        scope = st.selectbox("Geography", ["All surveyed countries", "EU members", "Other surveyed countries"],
                             key="reading_geography")
    if scope != "All surveyed countries":
        baseline = baseline.loc[baseline.scope.eq("EU member") if scope == "EU members" else ~baseline.scope.eq("EU member")]
    with right:
        countries = st.multiselect("Countries (empty means all)", sorted(baseline.country.unique()), key="reading_countries")
    if countries:
        baseline = select_rows(baseline, {"country": countries})
    rows = within_years(baseline, years)
    observation_status(snapshot, baseline, years)
    percentages(rows, "country", "reading_countries_chart")
    if years[0] <= 2022 <= years[1]:
        benchmark = query_frame(snapshot, "eu_benchmark").iloc[0]
        st.caption(f"Published EU27 aggregate: {benchmark.participation:.1f}%. This is the official aggregate, not a mean of the selected countries.")
    evidence(snapshot, "europe", rows, "reading")

    st.subheader("Within country demographic profiles")
    demographics = query_frame(snapshot, "demographics")
    country = choose("Demographic country", demographics.country, "demographic_country", "Sweden")
    dimension = st.selectbox("Demographic group", ["Age", "Sex", "Education"], key="demographic_dimension")
    selected = within_years(select_rows(demographics, {"country": country}), years)
    if dimension == "Age":
        selected = selected.loc[selected.sex.eq("T") & selected.isced11.eq("TOTAL") & ~selected.age.eq("Y_GE16")]
        category = "age_label"
    elif dimension == "Sex":
        selected = selected.loc[selected.age.eq("Y_GE16") & selected.isced11.eq("TOTAL") & ~selected.sex.eq("T")]
        category = "sex_label"
    else:
        selected = selected.loc[selected.sex.eq("T") & selected.age.eq("Y_GE16") & ~selected.isced11.eq("TOTAL")]
        category = "education_label"
    percentages(selected, category, "demographic_chart")
    st.caption("Each group uses its own population base. Differences describe associations; unavailable or unreliable values remain missing.")
    evidence(snapshot, "demographics", selected, "demographics")


def formats_page(snapshot, years):
    history = query_frame(snapshot, "format_history")
    chapter_heading("Paper books, ebooks and audiobooks", history.country.nunique(), "Countries in the format surveys")
    country = choose("Country", history.country, "formats_country", "Sweden")
    country_rows = select_rows(history, {"country": country})
    rows = within_years(country_rows, years)
    st.subheader("Observed format use by year")
    observation_status(snapshot, country_rows, years)
    population_note(country_rows)
    format_history_chart(rows, years)
    st.caption("Formats can overlap. Each profile shows its survey population, reading frequency and recall period.")
    evidence(snapshot, "format_history", rows, "format_history")
    year = choose("Profile year", rows.year if not rows.empty else [], "format_profile_year",
                  int(rows.year.max()) if not rows.empty else None)
    if year is not None:
        profile = select_rows(rows, {"year": year})
        st.subheader("Selected survey profile")
        percentages(profile, "format_label", "format_profile")
        evidence(snapshot, "format_history", profile, "format_profile")


def genres_page(snapshot, years):
    studies = {
        "genre_history": query_frame(snapshot, "genre_history"),
        "storytel_audio_2026": select_rows(
            query_frame(snapshot, "storytel_audio_2026"), {"record_type": "genre"},
        ),
    }
    country_sources = pd.concat([
        frame[["country", "source_id"]].assign(query_id=query_id)
        for query_id, frame in studies.items()
    ], ignore_index=True).drop_duplicates()
    chapter_heading("Genres", country_sources.country.nunique(), "Countries in the genre studies")
    st.caption("Choose a country, then its source, question, format and observation year. Survey populations and questions remain separate.")
    country_column, source_column = st.columns(2)
    with country_column:
        country = choose("Country", country_sources.country, "genres_country", "Canada")
    country_studies = select_rows(country_sources, {"country": country})
    registered = query_frame(snapshot, "sources")
    source_names = registered.set_index("source_id").title.to_dict()
    with source_column:
        source = st.selectbox(
            "Survey source", sorted(country_studies.source_id.unique()),
            format_func=lambda value: source_names.get(value, value), key="genres_source",
        )
    selected_studies = select_rows(country_studies, {"source_id": source})
    query_id = selected_studies.query_id.iloc[0]
    country_rows = select_rows(studies[query_id], {"country": country, "source_id": source})
    question_column, format_column = st.columns(2)
    with question_column:
        genre_scope = choose("Genre question", country_rows.genre_scope, "genres_scope", "Book fiction genres")
    available = select_rows(country_rows, {"genre_scope": genre_scope})
    choices = ["All formats", *sorted(available.format_label.unique())]
    preferred = choices.index("Audiobook") if "Audiobook" in choices else 0
    with format_column:
        book_format = st.selectbox("Format", choices, index=preferred, key="genres_format")
    if book_format != "All formats":
        available = select_rows(available, {"format_label": book_format})
    if query_id == "storytel_audio_2026":
        st.caption("Commissioned by Storytel and conducted by Trackit Insight in April 2026. Results describe audiobook listeners, not national reach or Storytel customers.")
        st.caption("A listener can appear in several genres, so these percentages overlap and do not add up to 100%. Only five published genres are shown; unlisted genres are unreported, not zero.")
    observation_status(snapshot, available, years)
    rows = within_years(available, years)
    if rows.empty:
        population_note(available)
        evidence(snapshot, query_id, rows, "genres")
        return
    year = choose("Chart observation year", rows.year, "genres_year", int(rows.year.max()))
    rows = select_rows(rows, {"year": year})
    population_note(rows)
    st.caption("Genre questions can allow multiple answers, so percentages are not market shares and do not sum to 100%. Each format can have a different reader base.")
    if country == "Singapore":
        st.info("Singapore's question includes websites, social media and magazines. It is a mixed material reading question, not an audiobook genre measure.")
    percentages(rows, "genre", "genre_chart", "format_label" if book_format == "All formats" else None)
    evidence(snapshot, query_id, rows, "genres")


def coverage_page(snapshot, years):
    coverage = query_frame(snapshot, "coverage")
    chapter_heading("Evidence coverage", len(coverage), "Countries and territories in the roster")
    st.caption("Map colours show the source review status for each country or territory.")
    status = st.selectbox("Audit status", ["All", *sorted(coverage.audit_status.unique())], key="coverage_status_filter")
    if status != "All":
        coverage = select_rows(coverage, {"audit_status": status})
    st.subheader("World map of evidence coverage")
    coverage_map_chart(coverage)
    counts = coverage.groupby("audit_status", as_index=False).size().rename(columns={"size": "countries"})
    show_chart(alt.Chart(counts).mark_bar(color=PLUM).encode(
        x=alt.X("countries:Q", title="Countries and territories"),
        y=alt.Y("audit_status:N", title=None, axis=alt.Axis(labelLimit=250)),
        tooltip=["audit_status:N", "countries:Q"],
    ).properties(height=220), width="stretch", key="coverage_status")
    st.dataframe(coverage.rename(columns=label), hide_index=True, width="stretch")
    evidence(snapshot, "coverage", coverage, "coverage")
    st.subheader("Source checks and observation years")
    freshness = query_frame(snapshot, "data_freshness")
    st.dataframe(freshness.rename(columns=label), hide_index=True, width="stretch")
    st.caption("A recent source check does not create a new survey observation. Retrieval failures preserve the last validated data.")
    st.subheader("Source register")
    sources = query_frame(snapshot, "sources")
    st.dataframe(sources.rename(columns=label), hide_index=True, width="stretch",
                 column_config={"Original source": st.column_config.LinkColumn(display_text="Open source")})
    evidence(snapshot, "sources", sources, "sources")


def reports_page(snapshot, years):
    chapter_heading("Analysis reports", len(REPORTS), "Downloadable research notebooks")
    selected = st.selectbox("Report", list(REPORTS), key="report_choice")
    st.caption("These saved analyses use the full reviewed dataset. Dashboard filters do not change their results.")
    report_name, notebook_name = REPORTS[selected]
    report_path = ROOT / report_name
    notebook_path = ROOT / notebook_name
    try:
        report_html = report_path.read_text(encoding="utf-8")
    except OSError:
        st.error("This report is unavailable. Choose another report from the list above.")
        return
    report_column, notebook_column = st.columns(2)
    with report_column:
        st.download_button(
            "Download report", report_html.encode("utf-8"), file_name=report_path.name,
            mime="text/html", key="report_html_download",
        )
    with notebook_column:
        if notebook_path.is_file():
            st.download_button(
                "Download notebook (.ipynb)", notebook_path.read_bytes(), file_name=notebook_path.name,
                mime="application/x-ipynb+json", key="report_notebook_download",
            )
        else:
            st.caption("The notebook download is unavailable.")
    st.iframe(report_html, height=900, tab_index=0, alt=f"{selected} report")


def main():
    st.set_page_config(page_title="Global Reading Atlas", page_icon="📚", layout="wide")
    try:
        info = SNAPSHOT.stat()
        snapshot = read_reviewed_snapshot(str(SNAPSHOT), info.st_mtime_ns, info.st_size)
    except (OSError, ValueError, KeyError):
        st.error("The reviewed snapshot is missing or invalid. Prepare and validate the project data before starting the app.")
        st.stop()
    st.html(atlas_styles(tuple(path.stat().st_mtime_ns for path in STYLE_FILES)))
    st.sidebar.title("Global Reading Atlas")
    page = st.sidebar.radio("Explore", PAGES, key="atlas_page",
                            format_func=lambda value: f":material/{NAV_ICONS[value]}:  {value}")
    years = (2022, max(2026, date.today().year))
    if page not in {"Coverage", "Reports", "Market segments"}:
        years = st.sidebar.slider("Observation years", 2022, years[1], years, key="atlas_years")
    st.sidebar.button("Reset filters", on_click=reset_filters)
    checked = pd.to_datetime(query_frame(snapshot, "data_freshness").last_checked_at,
                             format="mixed", errors="coerce", utc=True).max()
    if pd.notna(checked):
        st.sidebar.caption("Latest recorded source check: " + checked.strftime("%d %B %Y") + " (UTC)")
    st.sidebar.link_button("Source code on GitHub", "https://github.com/zeepharaoh/global-reading-atlas-public")
    {
        "Audiobooks": audiobook_page, "Market segments": market_segments_page,
        "Industry": industry_page, "Reading": reading_page,
        "Formats": formats_page, "Genres": genres_page, "Coverage": coverage_page, "Reports": reports_page,
    }[page](snapshot, years)


if __name__ == "__main__":
    main()
