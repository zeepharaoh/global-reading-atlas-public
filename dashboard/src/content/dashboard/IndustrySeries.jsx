import React, { useState } from "react";
import { ChartTooltip, EvidenceChart, SegmentedControl } from "../../data-app-public.jsx";
import "./industry-series.css";

const compactAmount = new Intl.NumberFormat("en-GB", { maximumFractionDigits: 3 });
const sourceAmount = new Intl.NumberFormat("en-GB", { maximumFractionDigits: 12 });

function MoneyTooltip({ active, payload = [] }) {
  const row = payload[0]?.payload;
  if (!Number.isFinite(row?.value)) return null;
  return <ChartTooltip active={active} label={`${row.country} · ${row.year}`}
    details={[{ label: "Reviewed series amount", value: `${sourceAmount.format(row.value)} ${row.unit}` },
      { label: "Publication", value: row.publication_date || "Date unavailable" }]} />;
}

export function IndustrySeries({ observations, series, scope, sourceChecks, formatCheckedDate }) {
  const [selectedYear, setSelectedYear] = useState(null);
  const reported = observations.filter(row => Number.isFinite(row.value));
  const selected = reported.find(row => row.year === selectedYear) ?? reported.at(-1);
  const unit = series?.unit ?? "source unit";
  const billions = unit.endsWith(" million") && reported.some(row => Math.abs(row.value) >= 1000);
  const divisor = billions ? 1000 : 1;
  const displayUnit = unit.endsWith(" million") ? `${billions ? "billion" : "million"} ${unit.slice(0, -8)}` : unit;
  const valueField = `Amount (${displayUnit})`;
  const chartRows = observations.map(row => ({ ...row, "Observation year": String(row.year),
    [valueField]: Number.isFinite(row.value) ? row.value / divisor : null }));
  const checkDate = sourceChecks.find(row => row.source_id === selected?.source_id)?.last_checked_at;
  const years = reported.map(row => row.year);
  const checkedYear = Number(String(checkDate ?? "").slice(0, 4));
  const endYear = Math.max(2022, checkedYear || 0, ...years);
  const missingYears = Array.from({ length: endYear - 2022 + 1 }, (_, index) => 2022 + index).filter(year => !years.includes(year));
  const vintageBreak = series?.series_id.includes("as_published");
  const title = series ? `${series.country} · ${series.metric}` : "Sales and revenue by year";

  return <EvidenceChart variant="card" id="industry-market-series" queryId="industry_metrics" title={title}
    {...scope} rows={chartRows} sourceRows={observations} height={224}
    spec={{ type: "bar", x: "Observation year", y: valueField, showLegend: false,
      startAtZero: true, stackable: false, valueDecimals: 3, markRadius: 4, markStartRadius: 0,
      showXAxisLabel: false, showYAxisLabel: false,
      colors: Object.fromEntries(reported.map(row => [String(row.year), row.year === selected?.year ? "var(--chart-1)" : "var(--chart-3)"])) }}
    chartOptions={{ tooltipContent: <MoneyTooltip />, getMarkActions: ({ row }) => Number.isFinite(row?.value)
      ? [{ label: `Inspect ${row.year} observation`, onSelect: () => setSelectedYear(row.year) }] : [] }}
    renderPlot={plot => selected ? <div className="atlas-revenue-main">
      <div className="atlas-revenue-number" aria-live="polite" aria-atomic="true" data-reviewed-rows>
        <span>{selected.country} · {selected.year}</span>
        <strong key={selected.year}>{compactAmount.format(selected.value / divisor)}</strong>
        <b>{displayUnit}</b>
        <p>{selected.scope}</p>
      </div>
      <div className="atlas-revenue-history">
        <p className="atlas-revenue-axis">Amount in {displayUnit}</p>
        {plot}
        {years.length > 1 && <div className="atlas-revenue-controls">
          <span>Inspect year</span>
          <SegmentedControl options={years.map(year => ({ value: year, label: String(year), ariaLabel: `Inspect ${year} revenue` }))}
            value={selected.year} onChange={setSelectedYear} ariaLabel="Inspect revenue year" />
        </div>}
      </div>
    </div> : <p className="atlas-note">{series ? "This series has no reviewed amount for the selected period."
      : "Choose a country and revenue measure to see its published figures."}</p>}>
    {selected && <>
      {vintageBreak && <p className="atlas-note" data-tone="caution">Each year uses its original release. Revisions between releases prevent a consistent annual growth comparison.</p>}
      {missingYears.length > 0 && <p className="atlas-revenue-gap">No reviewed figure for {missingYears.join(", ")}.</p>}
      <details className="atlas-source-detail atlas-revenue-source">
        <summary>Source and measurement notes for {selected.year}</summary>
        <dl>
          <div><dt>Reviewed series amount</dt><dd>{sourceAmount.format(selected.value)} {selected.unit}</dd></div>
          <div><dt>Publication date</dt><dd>{selected.publication_date || "Date unavailable"}</dd></div>
          <div><dt>Last source check (UTC)</dt><dd>{formatCheckedDate(checkDate)}</dd></div>
        </dl>
        <p><a href={selected.source_url} target="_blank" rel="noreferrer">Original publication</a> · {selected.evidence_locator}</p>
        {selected.notes && <p>{selected.notes}</p>}
      </details>
    </>}
  </EvidenceChart>;
}
