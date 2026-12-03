import React, { useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { ChartTooltip, EvidenceChart, SegmentedControl } from "../../data-app-public.jsx";
import "./audiobook-explorer.css";

const percentage = new Intl.NumberFormat("en-GB", { maximumFractionDigits: 2 });
const rateField = "Listening participation (%)";
const surveyKey = row => JSON.stringify([row.country, row.comparison_group, row.year, row.source_id]);
export const formatListeningRate = value => Number.isFinite(value) ? `${percentage.format(value)}%` : "Unavailable";
const chart = {
  type: "bar", x: "Survey year", y: rateField, startAtZero: true, stackable: false,
  showXAxisLabel: false, showYAxisLabel: false, showLegend: false, valueDecimals: 1,
  markRadius: 6, markStartRadius: 0, colors: { [rateField]: "var(--chart-1)" },
};

function SurveyTooltip({ active, payload = [], compact = false }) {
  const row = payload[0]?.payload;
  if (!row) return null;
  const details = [{ label: "Listening participation", value: formatListeningRate(row.participation) }];
  if (!compact) details.push({ label: "Survey period", value: row.period });
  return <ChartTooltip active={active} label={`${row.country} · ${row.year}`}
    details={details} />;
}

export function surveyTimeline(rows, endYear) {
  return Array.from({ length: endYear - 2022 + 1 }, (_, index) => 2022 + index)
    .flatMap(year => {
      const observed = rows.filter(row => row.year === year);
      return observed.length ? observed : [{ year, participation: null }];
    });
}

function SurveyDot({ x, y, width, height, payload, selected, onSelect }) {
  if (!Number.isFinite(payload?.participation)) return null;
  const key = surveyKey(payload);
  const center = x + width / 2;
  return <g className="atlas-survey-mark" data-selected={selected === key} role="button" tabIndex={0}
    aria-pressed={selected === key} aria-label={`Select ${payload.year}, ${formatListeningRate(payload.participation)}`}
    onClick={() => onSelect(key)} onKeyDown={event => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        onSelect(key);
      }
    }}>
    <rect className="atlas-mark-hit" x={x} y={y - 19} width={width} height={height + 25} />
    <line className="atlas-mark-stem" x1={center} x2={center} y1={y} y2={y + height} />
    <circle className="atlas-mark-halo" cx={center} cy={y} r={10} />
    <circle className="atlas-mark-dot" cx={center} cy={y} r={5} />
    <text className="atlas-mark-value" x={center} y={y - 16} textAnchor="middle">{formatListeningRate(payload.participation)}</text>
  </g>;
}

function SurveyTimelinePlot({ timeline, current, onSelect }) {
  const maximum = Math.max(...timeline.map(row => row.participation ?? 0));
  const ceiling = [5, 10, 20, 40, 60, 80, 100].find(bound => bound >= maximum) ?? maximum;
  return <div className="atlas-survey-timeline" aria-label="Listening survey observations by year">
    <ResponsiveContainer width="100%" height={210} minWidth={0}>
      <BarChart data={timeline} margin={{ top: 24, right: 12, bottom: 0, left: 0 }} accessibilityLayer={false}>
        <CartesianGrid vertical={false} stroke="var(--atlas-survey-rule)" strokeDasharray="2 5" />
        <XAxis dataKey="year" type="category" interval={0} axisLine={{ stroke: "var(--atlas-survey-rule)" }}
          tickLine={false} tickMargin={8} tick={{ fontSize: 12, fill: "var(--secondary)" }} height={32} />
        <YAxis domain={[0, ceiling]} ticks={[0, ceiling / 2, ceiling]} width={43} allowDecimals
          tickFormatter={formatListeningRate} axisLine={false} tickLine={false} tickMargin={8}
          tick={{ fontSize: 11, fill: "var(--secondary)" }} />
        <Tooltip cursor={false} isAnimationActive={false} content={<SurveyTooltip compact />} />
        <Bar dataKey="participation" name="Listening participation" maxBarSize={62} isAnimationActive={false}
          activeBar={false} shape={<SurveyDot selected={surveyKey(current)} onSelect={onSelect} />} />
      </BarChart>
    </ResponsiveContainer>
  </div>;
}

export function AudiobookHistory({ rows, endYear, queryId, scope, sourceNames, checkedAt }) {
  const [selected, setSelected] = useState(null);
  const [view, setView] = useState("dots");
  const observations = rows.filter(row => Number.isFinite(row.participation));
  const timeline = surveyTimeline(rows, endYear);
  const observedYears = new Set(observations.map(row => row.year));
  const missingYears = Array.from({ length: endYear - 2022 + 1 }, (_, index) => 2022 + index)
    .filter(year => !observedYears.has(year));
  const current = observations.find(row => surveyKey(row) === selected) ?? observations.at(-1);
  const plotRows = rows.map(row => ({ ...row, "Survey year": String(row.year), [rateField]: row.participation }));
  const options = observations.map(row => ({
    value: surveyKey(row), label: String(row.year), ariaLabel: `Inspect ${row.country}, ${row.year}, ${row.comparison_group}`,
  }));

  return <EvidenceChart variant="card" id="audiobook-history" queryId={queryId}
    title="Listening participation by survey year" {...scope} rows={plotRows} sourceRows={rows}
    spec={chart} height={210} className="atlas-listening-card"
    headerControls={current && <SegmentedControl options={[{ value: "dots", label: "Dots" }, { value: "bars", label: "Bars" }]}
      value={view} onChange={setView} ariaLabel="Listening chart display" />}
    chartOptions={{ tooltipContent: <SurveyTooltip />, getMarkActions: ({ row }) => Number.isFinite(row?.participation)
      ? [{ label: `Inspect ${row.year} observation`, onSelect: () => setSelected(surveyKey(row)) }] : [] }}
    renderPlot={plot => current ? <div className="atlas-listening-explorer">
      <div className="atlas-listening-stat" aria-live="polite" aria-atomic="true" data-reviewed-rows>
        <strong className="atlas-listening-rate">{formatListeningRate(current.participation)}</strong>
        <div className="atlas-listening-survey">
          <span className="atlas-listening-country">{current.country} · {current.year}</span>
          <span className="atlas-listening-period">{current.period}</span>
        </div>
        <div className="atlas-listening-base">
          <span>Survey base</span>
          <strong>{current.denominator}</strong>
        </div>
      </div>
      <div className="atlas-listening-plot">
        {view === "dots" ? <SurveyTimelinePlot timeline={timeline} current={current} onSelect={setSelected} /> : plot}
        {options.length > 1 && <div className="atlas-listening-years">
          <span>Inspect year</span>
          <SegmentedControl options={options} value={surveyKey(current)} onChange={setSelected} ariaLabel="Inspect survey year" />
        </div>}
      </div>
    </div> : <p className="atlas-note">{rows.length ? "This survey has no published listening percentage for the selected period."
      : "Choose a country and a survey measure to see the available observations."}</p>}>
    {current && <>
      {missingYears.length > 0 && <p className="atlas-listening-gap">No reviewed figure for {missingYears.join(", ")}.</p>}
      <details className="atlas-survey-detail">
        <summary>Survey details for {current.year}</summary>
        <dl>
          <div><dt>Population</dt><dd>{current.population}</dd></div>
          <div><dt>Survey measure</dt><dd>{current.comparison_group}</dd></div>
          <div><dt>Source</dt><dd><a href={current.source_url} target="_blank" rel="noreferrer">{sourceNames.get(current.source_id) ?? current.source_id}</a></dd></div>
          <div><dt>Last source check (UTC)</dt><dd>{checkedAt(current.source_id)}</dd></div>
        </dl>
        <p>{current.evidence_locator}</p>
        {current.notes && <p>{current.notes}</p>}
      </details>
    </>}
  </EvidenceChart>;
}
