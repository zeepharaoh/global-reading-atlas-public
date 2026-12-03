"""Country research groups derived from reviewed evidence, without attractiveness scores."""

from __future__ import annotations

import pandas as pd


AUDIO_REVENUE_SERIES = frozenset({
    "us_apa_audiobook_revenue",
    "uk_pa_consumer_audio_revenue_as_published",
    "es_fgee_domestic_audiobook_billings_2026_vintage",
    "se_bfs_streamed_audio_retail_revenue",
    "it_aie_trade_audiobook_subscription_spend_2026_january",
    "dk_df_audiobook_publisher_revenue_2026_vintage",
    "no_npa_member_audiobook_revenue_2026_vintage",
})
SEGMENTS = {
    "audience_money": (
        "Audience and audio revenue",
        "Check local rights, prices, competition and unit economics; audience and money measures remain separate.",
    ),
    "audience_gap_money": (
        "Audience evidence, revenue gap",
        "Validate paid demand, audiobook revenue coverage and willingness to pay before sizing an opportunity.",
    ),
    "audio_gap_audience": (
        "Audio signals, audience gap",
        "Find population listening evidence; genre preferences and sales do not establish national adoption.",
    ),
    "books_only": (
        "Broader book evidence",
        "Research standalone audiobook use and paid demand before using broader reading or book sales as context.",
    ),
    "unassessed": (
        "No extracted evidence",
        "Review official local sources and extract usable measures; missing evidence does not mean no demand.",
    ),
}


def observed_rows(queries: dict, query_id: str, value_column: str = "participation") -> pd.DataFrame:
    frame = pd.DataFrame(queries.get(query_id, {}).get("rows", []))
    if frame.empty or not {"country_iso3", "year", value_column}.issubset(frame):
        return pd.DataFrame(columns=["country_iso3", "year", "participation", "value", "source_id",
                                     "series_id", "format_label", "record_type"])
    values = pd.to_numeric(frame[value_column], errors="coerce")
    years = pd.to_numeric(frame.year, errors="coerce")
    return frame.loc[values.notna() & values.abs().ne(float("inf")) & years.ge(2022)].copy()


def build_country_segments(queries: dict) -> pd.DataFrame:
    roster = pd.DataFrame(queries["coverage"]["rows"])[["country_iso3", "country"]].copy()
    if roster.country_iso3.isna().any() or roster.country_iso3.duplicated().any():
        raise ValueError("Country segmentation requires one roster row per ISO country")
    audience = observed_rows(queries, "audiobook_history")
    activity = observed_rows(queries, "audiobook_activity")
    money = observed_rows(queries, "industry_metrics", "value")
    money = money.loc[money.series_id.isin(AUDIO_REVENUE_SERIES)]
    genres = observed_rows(queries, "genre_history")
    genres = genres.loc[genres.format_label.eq("Audiobook")]
    listener_genres = observed_rows(queries, "storytel_audio_2026")
    listener_genres = listener_genres.loc[
        listener_genres.record_type.eq("genre") & listener_genres.format_label.eq("Audiobook")
    ]
    genres = pd.concat([genres, listener_genres], ignore_index=True)
    broader = [
        observed_rows(queries, query_id, "value" if query_id == "industry_metrics" else "participation")
        for query_id in ["europe", "format_history", "genre_history", "industry_metrics",
                         "audiobook_history", "audiobook_activity", "storytel_audio_2026"]
    ]
    all_observed = pd.concat(broader, ignore_index=True)
    end_year = int(all_observed.year.max()) if not all_observed.empty else 2022

    def attach(frame, prefix, id_column):
        groups = frame.groupby("country_iso3")
        latest = groups.year.max()
        identifiers = groups[id_column].agg(
            lambda values: "; ".join(sorted(set(values.dropna().astype(str))))
        )
        roster[prefix] = roster.country_iso3.isin(latest.index)
        roster[prefix + "_latest_year"] = roster.country_iso3.map(latest)
        field = "audio_revenue_series_ids" if prefix == "audio_revenue" else prefix + "_source_ids"
        roster[field] = roster.country_iso3.map(identifiers).fillna("")

    attach(audience, "audience", "source_id")
    attach(activity, "audio_activity", "source_id")
    attach(money, "audio_revenue", "series_id")
    attach(genres, "audio_genre", "source_id")
    roster = roster.rename(columns={"audio_genre": "audio_genres"})
    roster["book_evidence"] = roster.country_iso3.isin(all_observed.country_iso3)
    roster["segment_id"] = "unassessed"
    roster.loc[roster.book_evidence, "segment_id"] = "books_only"
    roster.loc[roster.audio_revenue | roster.audio_genres | roster.audio_activity, "segment_id"] = "audio_gap_audience"
    roster.loc[roster.audience, "segment_id"] = "audience_gap_money"
    roster.loc[roster.audience & roster.audio_revenue, "segment_id"] = "audience_money"
    roster["segment"] = roster.segment_id.map(lambda key: SEGMENTS[key][0])
    roster["next_research_step"] = roster.segment_id.map(lambda key: SEGMENTS[key][1])

    reading = pd.DataFrame(queries["europe"]["rows"])
    reading = reading.loc[reading.year.eq(2022)].copy()
    reading.loc[reading.status_flag.fillna("").str.contains("u"), "participation"] = float("nan")
    if reading.country_iso3.duplicated().any():
        raise ValueError("Reading context requires one baseline per country")
    reference = pd.DataFrame(queries["eu_benchmark"]["rows"])
    reference = reference.loc[reference.year.eq(2022) & reference.participation.notna()]
    if len(reference) != 1:
        raise ValueError("Reading context requires the single published 2022 EU aggregate")
    threshold = float(reference.participation.iloc[0])
    indexed = reading.set_index("country_iso3")
    roster["reading_participation_pct"] = roster.country_iso3.map(indexed.participation)
    roster["reading_observation_year"] = roster.country_iso3.map(indexed.year).where(
        roster.reading_participation_pct.notna()
    )
    roster["reading_reliability"] = roster.country_iso3.map(indexed.reliability).fillna("Unavailable")
    roster["eu_benchmark_pct"] = threshold
    roster["reading_context"] = "No comparable reading figure"
    roster.loc[roster.reading_participation_pct.ge(threshold), "reading_context"] = "At or above EU benchmark"
    roster.loc[roster.reading_participation_pct.lt(threshold), "reading_context"] = "Below EU benchmark"
    roster["observation_start_year"] = 2022
    roster["observation_end_year"] = end_year
    return roster.loc[roster.book_evidence].sort_values("country", kind="stable").reset_index(drop=True)
