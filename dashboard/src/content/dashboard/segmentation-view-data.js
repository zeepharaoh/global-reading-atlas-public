export const COUNTRY_SEGMENTS = [
  { segment_id: "audience_money", segment: "Audience and audio revenue" },
  { segment_id: "audience_gap_money", segment: "Audience evidence, revenue gap" },
  { segment_id: "audio_gap_audience", segment: "Audio signals, audience gap" },
  { segment_id: "books_only", segment: "Broader book evidence" },
];

export function countrySegmentCounts(rows) {
  const counts = new Map(COUNTRY_SEGMENTS.map(segment => [segment.segment_id, { ...segment, countries: 0 }]));
  for (const row of rows) {
    const group = counts.get(row.segment_id);
    if (!group) throw new Error(`Unknown country research segment: ${row.segment_id}`);
    group.countries += 1;
  }
  return [...counts.values()];
}

export function countrySegmentOverview(rows, readingContext) {
  const sourceRows = readingContext === "all" ? rows : rows.filter(row => row.reading_context === readingContext);
  return { sourceRows, groups: countrySegmentCounts(sourceRows) };
}

export function alphabeticalCountries(rows) {
  return [...rows].sort((left, right) => left.country.localeCompare(right.country, "en"));
}

function identifiers(value) {
  return new Set((Array.isArray(value) ? value : String(value ?? "").split(";"))
    .map(item => String(item).trim()).filter(Boolean));
}

export function countrySegmentEvidence(queries, country) {
  const selected = row => Boolean(country && row.country_iso3 === country.country_iso3
    && Number.isInteger(row.year) && row.year >= country.observation_start_year
    && row.year <= country.observation_end_year);
  const audienceSources = identifiers(country?.audience_source_ids);
  const activitySources = identifiers(country?.audio_activity_source_ids);
  const revenueSeries = identifiers(country?.audio_revenue_series_ids);
  const genreSources = identifiers(country?.audio_genre_source_ids);
  return {
    audiobook_history: (queries.audiobook_history?.rows ?? []).filter(row => selected(row)
      && (!row.format_label || row.format_label === "Audiobook") && audienceSources.has(row.source_id)),
    audiobook_activity: (queries.audiobook_activity?.rows ?? []).filter(row => selected(row)
      && (!row.format_label || row.format_label === "Audiobook") && activitySources.has(row.source_id)),
    industry_metrics: (queries.industry_metrics?.rows ?? []).filter(row => selected(row)
      && revenueSeries.has(row.series_id)),
    genre_history: (queries.genre_history?.rows ?? []).filter(row => selected(row)
      && row.format_label === "Audiobook" && genreSources.has(row.source_id)),
    storytel_audio_2026: (queries.storytel_audio_2026?.rows ?? []).filter(row => selected(row)
      && row.record_type === "genre" && genreSources.has(row.source_id)),
  };
}

export function countryAudioGenreRows(evidence) {
  return [
    ...evidence.genre_history.map(row => ({ ...row, source_query: "genre_history" })),
    ...evidence.storytel_audio_2026.map(row => ({ ...row, genre: row.item, source_query: "storytel_audio_2026" })),
  ].sort((left, right) => right.year - left.year
    || left.source_id.localeCompare(right.source_id) || left.genre.localeCompare(right.genre));
}
