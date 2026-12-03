import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import {
  alphabeticalCountries, countryAudioGenreRows, countrySegmentCounts, countrySegmentOverview, countrySegmentEvidence,
} from "../src/content/dashboard/segmentation-view-data.js";

const snapshot = JSON.parse(readFileSync(new URL("../src/data.json", import.meta.url), "utf8"));

test("research group counts include only countries with extracted observations", () => {
  const rows = snapshot.queries.country_segments.rows;
  const before = JSON.stringify(rows);
  const counts = countrySegmentCounts(rows);
  assert.ok(rows.length > 0 && rows.length < snapshot.queries.coverage.rows.length);
  assert.ok(rows.every(row => row.book_evidence && row.segment_id !== "unassessed"));
  assert.equal(new Set(rows.map(row => row.country_iso3)).size, rows.length);
  assert.equal(counts.reduce((sum, group) => sum + group.countries, 0), rows.length);
  assert.equal(counts.length, 4);
  assert.equal(JSON.stringify(rows), before);
  assert.throws(() => countrySegmentCounts([{ segment_id: "unknown" }]), /Unknown country research segment/u);
});

test("chart groups reconcile to the directory and its source rows for every reading context", () => {
  const rows = snapshot.queries.country_segments.rows;
  for (const context of new Set(["all", ...rows.map(row => row.reading_context), "unavailable context"])) {
    const overview = countrySegmentOverview(rows, context);
    const expected = rows.filter(row => context === "all" || row.reading_context === context);
    assert.deepEqual(overview.sourceRows, expected);
    assert.ok(overview.sourceRows.every(row => rows.includes(row)));
    assert.equal(overview.groups.reduce((sum, group) => sum + group.countries, 0), expected.length);
    for (const group of overview.groups) {
      assert.equal(group.countries, expected.filter(row => row.segment_id === group.segment_id).length);
    }
  }
});

test("country evidence selectors never leak another country, book format or unlisted revenue series", () => {
  const country = {
    country_iso3: "SWE", observation_start_year: 2022, observation_end_year: 2026,
    audience_source_ids: "survey_a; survey_b", audio_revenue_series_ids: "audio_sales",
    audio_genre_source_ids: "genres_a; genres_b",
  };
  const observation = { country_iso3: "SWE", year: 2025, format_label: "Audiobook", source_id: "survey_a", participation: 15 };
  const queries = {
    audiobook_history: { rows: [observation,
      { ...observation, country_iso3: "NOR" }, { ...observation, format_label: "Print" },
      { ...observation, year: 2021 }, { ...observation, year: 2027 },
      { ...observation, source_id: "broad_audio_media" },
    ] },
    industry_metrics: { rows: [
      { country_iso3: "SWE", year: 2025, series_id: "audio_sales", value: 100 },
      { country_iso3: "SWE", year: 2025, series_id: "all_books", value: 1000 },
      { country_iso3: "NOR", year: 2025, series_id: "audio_sales", value: 200 },
    ] },
    genre_history: { rows: [
      { country_iso3: "SWE", year: 2025, format_label: "Audiobook", source_id: "genres_a", genre: "Crime", participation: null },
      { country_iso3: "SWE", year: 2025, format_label: "Print", source_id: "genres_a", genre: "Crime", participation: 50 },
    ] },
    storytel_audio_2026: { rows: [
      { country_iso3: "SWE", year: 2026, source_id: "genres_b", record_type: "genre", item: "Fiction", participation: 36 },
      { country_iso3: "SWE", year: 2026, source_id: "genres_b", record_type: "moment", item: "Commuting", participation: 30 },
    ] },
  };
  const evidence = countrySegmentEvidence(queries, country);
  assert.deepEqual(evidence.audiobook_history, [observation]);
  assert.equal(evidence.industry_metrics.length, 1);
  assert.equal(evidence.industry_metrics[0].series_id, "audio_sales");
  const genres = countryAudioGenreRows(evidence);
  assert.deepEqual(genres.map(row => row.genre), ["Fiction", "Crime"]);
  assert.equal(genres[1].participation, null);
  assert.equal(queries.genre_history.rows[0].participation, null);
  assert.equal(evidence.genre_history[0], queries.genre_history.rows[0]);
  assert.deepEqual(countrySegmentEvidence(queries, undefined), {
    audiobook_history: [], audiobook_activity: [], industry_metrics: [], genre_history: [], storytel_audio_2026: [],
  });
});

test("listening or download activity keeps its own source scope and cannot become listening audience", () => {
  const country = {
    country_iso3: "FIN", observation_start_year: 2022, observation_end_year: 2026,
    audience_source_ids: "", audio_activity_source_ids: "official_activity",
    audio_revenue_series_ids: "", audio_genre_source_ids: "",
  };
  const activity = {
    country_iso3: "FIN", year: 2024, source_id: "official_activity", format_label: "Audiobook",
    participation: 26, population: "Source population", period: "Source recall period",
    comparison_group: "Listened to or downloaded an audiobook",
  };
  const queries = {
    audiobook_activity: { rows: [activity,
      { ...activity, country_iso3: "SWE" }, { ...activity, source_id: "broad_audio_media" },
      { ...activity, year: 2021 }, { ...activity, year: 2027 }, { ...activity, format_label: "Print" },
    ] },
    audiobook_history: { rows: [activity] },
  };
  const evidence = countrySegmentEvidence(queries, country);
  assert.deepEqual(evidence.audiobook_activity, [activity]);
  assert.deepEqual(evidence.audiobook_history, []);
  assert.equal(evidence.audiobook_activity[0], activity);
  assert.equal(evidence.audiobook_activity[0].period, "Source recall period");
  assert.equal(evidence.audiobook_activity[0].comparison_group, "Listened to or downloaded an audiobook");
});

test("each displayed evidence flag is supported by original rows for that country", () => {
  for (const country of snapshot.queries.country_segments.rows) {
    const evidence = countrySegmentEvidence(snapshot.queries, country);
    const numericAudience = evidence.audiobook_history.filter(row => Number.isFinite(row.participation));
    const numericActivity = evidence.audiobook_activity.filter(row => Number.isFinite(row.participation));
    const numericRevenue = evidence.industry_metrics.filter(row => Number.isFinite(row.value));
    const numericGenres = countryAudioGenreRows(evidence).filter(row => Number.isFinite(row.participation));
    assert.equal(numericAudience.length > 0, country.audience, `Audience flag differs: ${country.country}`);
    assert.equal(numericActivity.length > 0, Boolean(country.audio_activity), `Activity flag differs: ${country.country}`);
    assert.equal(numericRevenue.length > 0, country.audio_revenue, `Revenue flag differs: ${country.country}`);
    assert.equal(numericGenres.length > 0, country.audio_genres, `Genre flag differs: ${country.country}`);
    for (const rows of Object.values(evidence)) {
      assert.ok(rows.every(row => row.country_iso3 === country.country_iso3));
    }
  }
});

test("country rosters start alphabetically and exclude countries without extracted evidence", () => {
  const rows = snapshot.queries.country_segments.rows;
  const sorted = alphabeticalCountries(rows);
  assert.notEqual(sorted, rows);
  assert.equal(sorted.length, rows.length);
  assert.ok(sorted.every(row => row.segment_id !== "unassessed"));
  for (let index = 1; index < sorted.length; index += 1) {
    assert.ok(sorted[index - 1].country.localeCompare(sorted[index].country, "en") <= 0);
  }
});

test("Finnish activity retains not asked years without creating listening audience observations", () => {
  const country = snapshot.queries.country_segments.rows.find(row => row.country_iso3 === "FIN");
  const evidence = countrySegmentEvidence(snapshot.queries, country);
  assert.equal(country.audience, false);
  assert.equal(country.audio_activity, true);
  assert.equal(country.audio_activity_latest_year, 2024);
  assert.deepEqual(evidence.audiobook_history, []);
  assert.deepEqual(evidence.audiobook_activity.map(row => [row.year, row.participation]), [
    [2022, 25], [2023, 26], [2024, 26], [2025, null], [2026, null],
  ]);
  assert.ok(evidence.audiobook_activity.filter(row => row.year >= 2025)
    .every(row => row.status_flag === "....." && row.participation === null));
  assert.ok(evidence.audiobook_activity.every(row => snapshot.queries.audiobook_activity.rows.includes(row)));
});
