import React from "react";
import { ChartTooltip, DataTable, EvidenceChart } from "../../data-app-public.jsx";

const chart = { type: "bar", x: "Observation year", startAtZero: true,
  stackable: false, showLegend: false, showXAxisLabel: false, showYAxisLabel: true,
  markRadius: 4, markStartRadius: 0 };

function LoanTooltip({ active, payload = [] }) {
  const row = payload[0]?.payload;
  if (!Number.isFinite(row?.loans_millions)) return null;
  return <ChartTooltip active={active} label={String(row.year)} details={[
    { label: row.format_label + " loans", value: row.reported_loans },
    { label: "Network", value: row.network },
  ]} />;
}

const columns = [
  { field: "year", label: "Observation year" },
  { field: "reported_loans", label: "Reported loans" },
  { field: "source_url", label: "Source", renderCell: url =>
    <a href={url} target="_blank" rel="noreferrer">Open release ↗</a> },
  { field: "publication_date", label: "Published" },
  { field: "period", label: "Reporting period" },
  { field: "evidence_locator", label: "Source location" },
];

export function LibraryLending({ observations, endYear, scope }) {
  const ordered = observations.filter(row => Number.isFinite(row.loans_millions)).sort((a, b) => a.year - b.year);
  const latest = ordered.at(-1);
  const inThousands = ordered.length > 0 && ordered.every(row => row.loans_millions < 1);
  const volume = inThousands ? "Loans (thousands)" : "Loans (millions)";
  const byYear = new Map(ordered.map(row => [row.year, row]));
  const years = Array.from({ length: endYear - 2022 + 1 }, (_, index) => 2022 + index);
  const timeline = years.map(year => {
    const row = byYear.get(year);
    return { ...row, "Observation year": String(year), [volume]: row ? row.loans_millions * (inThousands ? 1_000 : 1) : null };
  });
  const missing = years.filter(year => !byYear.has(year));
  return <EvidenceChart variant="card" id="industry-library-lending" queryId="library_lending"
    title={latest ? `${latest.network} · ${latest.format_label.toLowerCase()} loans` : "Digital library loans"}
    {...scope} rows={latest ? timeline : []} sourceRows={ordered} spec={{ ...chart, y: volume, colors: { [volume]: "var(--chart-1)" } }} height={225}
    chartOptions={{ tooltipContent: <LoanTooltip /> }}
    renderPlot={plot => latest ? <div className="atlas-revenue-main">
      <div className="atlas-revenue-number atlas-library-number" data-reviewed-rows>
        <span>{latest.year} · {latest.format_label} loans</span>
        <strong>{latest.reported_loans}</strong>
        <p>{latest.population}</p>
      </div>
      <div className="atlas-revenue-history">{plot}</div>
    </div> : <p className="atlas-note">Choose one library network and format to see its reported loans.</p>}>
    {latest && <>
      <p className="atlas-note">One reader can borrow several books. Network coverage can change each year.
        The figures use each source’s precision and reporting period.</p>
      {missing.length > 0 && <p className="atlas-revenue-gap">No reviewed figure for {missing.join(", ")}.</p>}
      <details className="atlas-source-detail atlas-library-sources">
        <summary>Reported loans and sources by year</summary>
        <DataTable rows={ordered} columns={columns} rowKey="year" searchable={false}
          label="Digital library loans and source releases for the selected network and format" />
      </details>
    </>}
  </EvidenceChart>;
}
