import React, { useEffect, useState } from "react";
import {
  DataComponent, DataTable, Dropdown, EvidenceChart, Filters, SectionHeader, SegmentedControl,
  SortableItem, SortableRegion, useDataApp, useSectionFilters,
} from "../../data-app-public.jsx";
import {
  alphabeticalCountries, countryAudioGenreRows, countrySegmentOverview, countrySegmentEvidence,
} from "./segmentation-view-data.js";
import "./segments.css";

const percentage = value => Number.isFinite(value) ? `${value.toFixed(1)}%` : "Unavailable";
const evidenceLabel = value => value ? "Extracted" : "Gap";
const scopeFilter = country => country ? [{ field: "country", label: "Country", value: country.country }] : [];

function Note({ children }) {
  return <p className="atlas-note">{children}</p>;
}

function Block({ id, title, kind = "custom", children, ...props }) {
  return <SortableItem {...props} id={id} label={title} kind={kind} span={12}>{children}</SortableItem>;
}

const sourceColumn = {
  field: "source_url", label: "Original source",
  renderCell: value => value ? <a href={value} target="_blank" rel="noreferrer">Open source</a> : "Unavailable",
};
const audienceColumns = [
  { field: "year", label: "Observation year" },
  { field: "participation", label: "Reported percentage", renderCell: percentage },
  { field: "source_id", label: "Source" },
  { field: "comparison_group", label: "Measure" },
  { field: "denominator", label: "Survey base" },
  { field: "population", label: "Population" },
  { field: "period", label: "Recall period" },
  { field: "evidence_locator", label: "Exact table or page" },
  sourceColumn,
];
const activityColumns = audienceColumns.map(column => column.field === "participation"
  ? { ...column, renderCell: (value, row) => row.status_flag === "....." ? "Not asked" : percentage(value) }
  : column);
const moneyColumns = [
  { field: "year", label: "Observation year" },
  { field: "metric", label: "Revenue measure" },
  { field: "value", label: "Published amount" },
  { field: "unit", label: "Source unit" },
  { field: "scope", label: "Reporting scope" },
  { field: "publication_date", label: "Publication date" },
  { field: "evidence_locator", label: "Exact table or page" },
  sourceColumn,
];
const genreColumns = [
  { field: "year", label: "Observation year" },
  { field: "genre", label: "Genre" },
  { field: "participation", label: "Reported percentage", renderCell: percentage },
  { field: "source_id", label: "Source" },
  { field: "genre_scope", label: "Genre question" },
  { field: "denominator", label: "Survey base" },
  { field: "population", label: "Population" },
  { field: "period", label: "Recall period" },
  { field: "evidence_locator", label: "Exact table or page" },
  sourceColumn,
];

const evidenceTypes = [
  ["Audiobook audience", "audience", "audience_latest_year"],
  ["Audiobook revenue", "audio_revenue", "audio_revenue_latest_year"],
  ["Audiobook genres", "audio_genres", "audio_genre_latest_year"],
  ["Listening or downloading", "audio_activity", "audio_activity_latest_year"],
];

function SegmentChart({ overview, readingContext, selectedGroup, onSelect, startYear, endYear }) {
  const [view, setView] = useState("squares");
  const count = overview.sourceRows.length;
  const contextFilters = readingContext === "all" ? [] : [
    { field: "reading_context", label: "Reading context", value: readingContext },
  ];
  const toggleGroup = id => onSelect(selectedGroup === id ? "all" : id);
  return <EvidenceChart variant="card" id="country-segment-counts" queryId="country_segments"
    title="Country evidence coverage" className="segment-chart"
    rows={overview.groups} sourceRows={overview.sourceRows} scopeFilters={contextFilters}
    spec={{ type: "horizontalBar", x: "segment", y: "countries", yLabel: "Countries and territories",
      valueDecimals: 0, startAtZero: true, stackable: false, showXAxisLabel: false,
      showYAxisLabel: true, colors: { countries: "var(--chart-1)" } }} height={240}
    chartOptions={{ getMarkActions: ({ row }) => row?.segment_id ? [{
      label: selectedGroup === row.segment_id ? "Show all groups" : "Show countries in this group",
      onSelect: () => toggleGroup(row.segment_id),
    }] : [] }}
    headerControls={<SegmentedControl options={[{ value: "squares", label: "Squares" }, { value: "bars", label: "Bars" }]}
      value={view} onChange={setView} ariaLabel="Chart display" />}
    renderPlot={plot => <div className="segment-chart-layout">
      <div className="segment-chart-total">
        <strong>{count}</strong>
        <span>{count === 1 ? "country or territory" : "countries and territories"} with evidence</span>
        <small>{startYear} to {endYear}</small>
        {readingContext !== "all" && <p>{readingContext}</p>}
      </div>
      {view === "bars" ? plot : <div className="segment-chart-groups" role="group" aria-label="Filter the country list by research group">
        {overview.groups.map(group => <button key={group.segment_id} type="button" className="segment-chart-choice"
          data-segment={group.segment_id} aria-pressed={selectedGroup === group.segment_id}
          aria-controls="segment-country-roster" disabled={group.countries === 0 && selectedGroup !== group.segment_id}
          aria-label={`${group.segment}, ${group.countries} ${group.countries === 1 ? "country" : "countries"}`}
          onClick={() => toggleGroup(group.segment_id)}>
          <span className="segment-chart-name">{group.segment}</span>
          <span className="segment-chart-count">{group.countries}</span>
          <span className="segment-chart-track" aria-hidden="true">
            {Array.from({ length: group.countries }, (_, index) => <i key={index} />)}
          </span>
        </button>)}
      </div>}
    </div>}>
    <Note>{view === "squares"
      ? "Each square represents one country or territory. Select a group to filter the list. Select it again to show all groups."
      : "Select a bar to explore the countries in its research group."}</Note>
  </EvidenceChart>;
}

export function CountrySegments() {
  const { queries } = useDataApp();
  const allCountries = alphabeticalCountries(queries.country_segments?.rows ?? []);
  const scope = useSectionFilters([
    { id: "segment_id", label: "Research group", field: "segment_id", defaultValue: "all",
      queryIds: ["country_segments"], choiceLabels: Object.fromEntries(allCountries.map(row => [row.segment_id, row.segment])) },
    { id: "reading_context", label: "Reading context", field: "reading_context", defaultValue: "all", queryIds: ["country_segments"] },
  ], {}, { rowId: "atlas:segments:explorer", componentIds: ["country-segment-roster"], label: "Country research group filters" });
  const rosterProps = scope.componentProps("country_segments", ["country_iso3"]);
  const countries = alphabeticalCountries(rosterProps.sourceRows);
  const initialCountry = allCountries.find(row => row.country === "Sweden")?.country ?? allCountries[0]?.country ?? "all";
  const countryScope = useSectionFilters([
    { id: "country", label: "Country detail", field: "country", defaultValue: initialCountry, queryIds: ["country_segments"] },
  ], {}, { rowId: "atlas:segments:country", componentIds: ["country-segment-detail"], label: "Selected country evidence" });
  const selected = countries.find(row => row.country === countryScope.values.country);
  useEffect(() => {
    if (countries.length && !selected) countryScope.setFilter("country", countries[0].country);
  }, [scope.values.segment_id, scope.values.reading_context, countryScope.values.country, countries[0]?.country]);
  const evidence = countrySegmentEvidence(queries, selected);
  const genres = countryAudioGenreRows(evidence);
  const genreQueryIds = ["genre_history", "storytel_audio_2026"].filter(id => queries[id]);
  const genreSources = Object.fromEntries(genreQueryIds.map(id => [id, evidence[id]]));
  const genreQueryId = genreQueryIds[0];
  const overview = countrySegmentOverview(allCountries, scope.values.reading_context);
  const startYear = allCountries[0]?.observation_start_year;
  const endYear = allCountries[0]?.observation_end_year;
  const countryControls = <Filters {...countryScope.filterProps} filters={[]}>
    <Dropdown label="Country detail" showLabel value={selected?.country ?? "all"}
      choices={countries.map(row => row.country)} allLabel="Choose one country"
      onChange={value => countryScope.setFilter("country", value)} />
  </Filters>;
  const rosterColumns = [
    { field: "country", label: "Country / territory", presentation: "identity", secondaryField: "country_iso3" },
    { field: "segment", label: "Research group" },
    { field: "audience", label: "Audio audience", renderCell: evidenceLabel },
    { field: "audio_activity", label: "Listening or download activity", renderCell: evidenceLabel },
    { field: "audio_revenue", label: "Audio revenue", renderCell: evidenceLabel },
    { field: "audio_genres", label: "Audio genres", renderCell: evidenceLabel },
    { field: "reading_context", label: "Reading context" },
    { field: "next_research_step", label: "Next research step" },
  ];

  if (!queries.country_segments) return <Note>Country research groups are being prepared from the reviewed evidence.</Note>;

  return <>
    <SortableRegion id="atlas:segments:canvas" variant="canvas" spacing="standard" columns={12} rows={[
      { id: "atlas:segments:overview", items: ["country-segment-counts"], header: <SectionHeader id="segments-overview-heading" title="Market research groups" /> },
      { id: "atlas:segments:explorer", items: ["country-segment-roster"], header: <SectionHeader id="segments-explorer-heading" title="Country directory" filters={<Filters {...scope.filterProps} />} /> },
      { id: "atlas:segments:country", items: ["country-segment-detail"], header: <SectionHeader id="segments-country-heading" title="Selected country" filters={countryControls} /> },
      { id: "atlas:segments:audience", items: ["country-segment-audience"], header: <SectionHeader id="segments-audience-heading" title="Audiobook audience observations" /> },
      ...(queries.audiobook_activity ? [{ id: "atlas:segments:activity", items: ["country-segment-activity"], header: <SectionHeader id="segments-activity-heading" title="Listening or download activity" /> }] : []),
      { id: "atlas:segments:revenue", items: ["country-segment-revenue"], header: <SectionHeader id="segments-revenue-heading" title="Audiobook revenue observations" /> },
      { id: "atlas:segments:genres", items: ["country-segment-genres"], header: <SectionHeader id="segments-genres-heading" title="Audiobook genre observations" /> },
    ]}>
      <Block id="country-segment-counts" title="Countries in each research group" kind="chart">
        <SegmentChart overview={overview} selectedGroup={scope.values.segment_id} readingContext={scope.values.reading_context}
          onSelect={value => scope.setFilter("segment_id", value)} startYear={startYear} endYear={endYear} />
      </Block>
      <Block id="country-segment-roster" title="Countries matching the filters" kind="table">
        <DataComponent variant="card" id="country-segment-roster" queryId="country_segments"
          title={`${countries.length} countries and territories match the filters`} kind="table"
          {...rosterProps} displayRows={countries} sourceRows={countries}>
          <div id="segment-country-roster"><DataTable rows={countries} columns={rosterColumns} rowKey="country_iso3" selectedRowKey={selected?.country_iso3}
            onRowSelect={row => countryScope.setFilter("country", row.country)} rowActionLabel={row => `Inspect evidence for ${row.country}`}
            label="Countries grouped by available audiobook evidence" pageSize={8} /></div>
          {!countries.length && <Note>No countries match both filters. Choose All in either filter to widen the research set.</Note>}
          <Note>Select a country to inspect its sources. Reading context compares book participation among people aged 16 and over in Eurostat’s 2022 survey with the EU benchmark.</Note>
        </DataComponent>
      </Block>
      <Block id="country-segment-detail" title="Country research profile">
        <DataComponent variant="card" id="country-segment-detail" queryId="country_segments" kind="custom"
          title={selected ? `${selected.country}: research profile` : "Country research profile"}
          displayRows={selected ? [selected] : []} sourceRows={selected ? [selected] : []}
          scopeFilters={scopeFilter(selected)} sectionFilters={countryScope.filterProps}>
          {selected ? <div className="segment-profile" data-reviewed-rows>
            <div className="segment-profile-summary"><strong>{selected.segment}</strong><p>{selected.next_research_step}</p></div>
            <dl className="segment-evidence-list">
              {evidenceTypes.map(([label, flag, year]) => <div key={flag} data-available={Boolean(selected[flag])}>
                <dt>{label}</dt>
                <dd>{selected[flag] ? `Latest observation · ${selected[year]}` : "Evidence gap"}</dd>
              </div>)}
            </dl>
            <dl className="segment-reading-context">
              <div><dt>Comparable book participation</dt><dd>{percentage(selected.reading_participation_pct)}{selected.reading_observation_year ? ` in ${selected.reading_observation_year}` : ""} · {selected.reading_reliability || "Unavailable"}</dd></div>
              <div><dt>Reading context</dt><dd>{selected.reading_context} · EU benchmark {percentage(selected.eu_benchmark_pct)}</dd></div>
            </dl>
          </div> : <Note>Select a country within the current research group.</Note>}
          <Note>Commercial decisions still require local catalogue rights, competition, pricing, acquisition cost, retention and margins. No current service footprint or expansion score is inferred.</Note>
        </DataComponent>
      </Block>
      <Block id="country-segment-audience" title="Selected country audiobook audience" kind="table">
        <DataComponent variant="card" id="country-segment-audience" queryId="audiobook_history" kind="table"
          title={selected ? `${selected.country}: audiobook audience` : "Audiobook audience"}
          displayRows={evidence.audiobook_history} sourceRows={evidence.audiobook_history} scopeFilters={scopeFilter(selected)}>
          {evidence.audiobook_history.length ? <DataTable rows={evidence.audiobook_history} columns={audienceColumns}
            label="Selected country audiobook audience observations with survey definitions" pageSize={5} compactNumbers={false} />
            : <Note>No separate audiobook audience extract is available for this country in the reviewed window. This is a research gap, not zero listening.</Note>}
          <Note>Annual participation, daily reach, lifetime experience and reader subsets answer different questions. Keep each row's population and recall period together; do not compare these percentages as one series.</Note>
        </DataComponent>
      </Block>
      {queries.audiobook_activity && <Block id="country-segment-activity" title="Selected country listening or download activity" kind="table">
        <DataComponent variant="card" id="country-segment-activity" queryId="audiobook_activity" kind="table"
          title={selected ? `${selected.country}: listening or download activity` : "Listening or download activity"}
          displayRows={evidence.audiobook_activity} sourceRows={evidence.audiobook_activity} scopeFilters={scopeFilter(selected)}>
          {evidence.audiobook_activity.length ? <DataTable rows={evidence.audiobook_activity} columns={activityColumns}
            label="Selected country combined audiobook listening or downloading observations" pageSize={5} compactNumbers={false} />
            : <Note>No combined listening or download activity extract is available for this country in the reviewed window.</Note>}
          <Note>The source asks whether people listened to OR downloaded an audiobook. This combined activity measure does not isolate listening or establish annual listening reach. Its population and recall period stay attached to each row, and it remains separate from the audiobook audience figures above. Not asked cells remain missing, not zero.</Note>
        </DataComponent>
      </Block>}
      <Block id="country-segment-revenue" title="Selected country audiobook revenue" kind="table">
        <DataComponent variant="card" id="country-segment-revenue" queryId="industry_metrics" kind="table"
          title={selected ? `${selected.country}: audiobook revenue` : "Audiobook revenue"}
          displayRows={evidence.industry_metrics} sourceRows={evidence.industry_metrics} scopeFilters={scopeFilter(selected)}>
          {evidence.industry_metrics.length ? <DataTable rows={evidence.industry_metrics} columns={moneyColumns}
            label="Selected country audio revenue observations with published units and scope" pageSize={5} compactNumbers={false} />
            : <Note>No audiobook revenue extract is available for this country in the reviewed window. Broader publishing totals are kept separate.</Note>}
          <Note>Published currency, units, scope and report vintage remain unchanged. These observations do not establish comparable market sizes or a valid growth rate across different vintages.</Note>
        </DataComponent>
      </Block>
      <Block id="country-segment-genres" title="Selected country audiobook genres" kind="table">
        {genreQueryId && <DataComponent variant="card" id="country-segment-genres" queryId={genreQueryId}
          queryIds={genreQueryIds} sourceRowsByQuery={genreSources} kind="table"
          title={selected ? `${selected.country}: audiobook genres` : "Audiobook genres"}
          displayRows={genres} sourceRows={evidence[genreQueryId]} scopeFilters={scopeFilter(selected)}>
          {genres.length ? <DataTable rows={genres} columns={genreColumns}
            label="Selected country audiobook genres with original survey bases" pageSize={5} compactNumbers={false} />
            : <Note>No audiobook genre extract is available for this country in the reviewed window.</Note>}
          <Note>Listener genre preferences do not measure national audiobook reach. Multiple answers can overlap, and unreported options remain missing.</Note>
        </DataComponent>}
      </Block>
    </SortableRegion>
  </>;
}
