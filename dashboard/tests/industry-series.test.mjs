import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { fileURLToPath } from "node:url";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { createServer } from "vite";

const root = fileURLToPath(new URL("..", import.meta.url));
const queries = JSON.parse(readFileSync(new URL("../src/data.json", import.meta.url), "utf8")).queries;

test("industry focus preserves currency, reporting precision, observation gaps and vintage limits", async () => {
  const server = await createServer({ root, configFile: false, logLevel: "error", appType: "custom",
    server: { middlewareMode: true, ws: false, hmr: false, watch: null },
    optimizeDeps: { noDiscovery: true, include: [] } });
  try {
    const { IndustrySeries } = await server.ssrLoadModule("/src/content/dashboard/IndustrySeries.jsx");
    const render = rows => renderToStaticMarkup(createElement(IndustrySeries, {
      observations: rows, series: rows[0], scope: {}, sourceChecks: queries.data_freshness.rows,
      formatCheckedDate: value => value ?? "Check record pending",
    }));
    const rows = queries.industry_metrics.rows.filter(row => row.series_id === "us_aap_total_revenue_as_published"
      && [2022, 2025].includes(row.year));
    const html = render(rows);
    assert.match(html, />33\.4<\/strong>/u);
    assert.match(html, />billion USD<\/b>/u);
    assert.match(html, /33,400 USD million/u);
    assert.match(html, /Revisions between releases/u);
    assert.match(html, /Inspect 2022 revenue/u);
    assert.match(html, /Inspect 2025 revenue/u);
    assert.match(html, /No reviewed figure for 2023, 2024/u);
    assert.doesNotMatch(html, /Inspect 2023 revenue/u);
    assert.ok(html.includes(rows.at(-1).source_url));
    const norway = queries.industry_metrics.rows.filter(row => row.series_id === "no_npa_member_audiobook_revenue_2026_vintage" && row.year === 2025);
    assert.match(render(norway), />410\.016<\/strong>/u);
    assert.match(render(norway), /410\.016 NOK million/u);
    assert.doesNotMatch(render(norway), /Inspect revenue year|Revisions between releases/u);
    const missing = render([{ ...norway[0], value: null }]);
    assert.match(missing, /no reviewed amount/u);
    assert.doesNotMatch(missing, />0<\/strong>/u);
    const { LibraryLending } = await server.ssrLoadModule("/src/content/dashboard/LibraryLending.jsx");
    const loan = { network: "Example library", year: 2025, format_label: "Audiobook", period: "Calendar year 2025",
      loans_millions: 1.5, reported_loans: "Over 1.5 million", source_url: "https://example.org/library",
      publication_date: "2026-03-01", evidence_locator: "Lending, table 2", population: "Participating libraries" };
    const lending = renderToStaticMarkup(createElement(LibraryLending, { observations: [loan], endYear: 2026, scope: {} }));
    assert.match(lending, /Over 1.5 million/u);
    assert.match(lending, /No reviewed figure for 2022, 2023, 2024, 2026/u);
    assert.ok(lending.includes(loan.source_url));
    assert.ok(lending.includes(loan.evidence_locator));
  } finally { await server.close(); }
});
