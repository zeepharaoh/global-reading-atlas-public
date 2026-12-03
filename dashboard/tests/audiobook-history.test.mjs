import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { fileURLToPath } from "node:url";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { createServer } from "vite";

const root = fileURLToPath(new URL("..", import.meta.url));
const history = JSON.parse(readFileSync(new URL("../src/data.json", import.meta.url), "utf8"))
  .queries.audiobook_history.rows;

test("the listening explorer shows the exact survey selection and offers only observed years", async () => {
  const server = await createServer({ root, configFile: false, logLevel: "error", appType: "custom",
    server: { middlewareMode: true, ws: false, hmr: false, watch: null },
    optimizeDeps: { noDiscovery: true, include: [] } });
  try {
    const { AudiobookHistory, surveyTimeline } = await server.ssrLoadModule("/src/content/dashboard/AudiobookHistory.jsx");
    const render = rows => renderToStaticMarkup(createElement(AudiobookHistory, {
      rows, endYear: 2026, queryId: "audiobook_history", scope: {},
      sourceNames: new Map(), checkedAt: () => "3 Dec 2026",
    }));
    const rows = history.filter(row => row.country === "Australia" && [2022, 2025].includes(row.year)).sort((a, b) => a.year - b.year);
    const html = render(rows);
    assert.match(html, /Australia · 2025/u);
    assert.match(html, />37%<\/strong>/u);
    assert.match(html, /Inspect Australia, 2022/u);
    assert.match(html, /Inspect Australia, 2025/u);
    assert.doesNotMatch(html, /Inspect Australia, 202[346]/u);
    assert.match(html, /No reviewed figure for 2023, 2024, 2026/u);
    assert.match(html, /Survey details for 2025/u);
    assert.ok(html.includes(rows.at(-1).source_url));
    assert.match(html, /Listening chart display/u);
    assert.match(html, /Listening survey observations by year/u);
    const publishedZero = { ...rows[0], participation: 0 };
    const secondSource = { ...rows[0], source_id: "another_source", participation: 2 };
    const nullWave = { ...rows[1], participation: null };
    const timeline = surveyTimeline([publishedZero, secondSource, nullWave], 2026);
    assert.deepEqual(timeline.map(row => [row.year, row.participation]), [
      [2022, 0], [2022, 2], [2023, null], [2024, null], [2025, null], [2026, null],
    ]);
    assert.equal(timeline[0], publishedZero);
    assert.equal(timeline[1], secondSource);
    assert.equal(timeline[4], nullWave);
    const empty = render([]);
    assert.match(empty, /Choose a country and a survey measure/u);
    assert.doesNotMatch(empty, /atlas-listening-rate|Inspect survey year/u);
    const nullResult = render([{ ...rows.at(-1), participation: null }]);
    assert.match(nullResult, /no published listening percentage/u);
    assert.doesNotMatch(nullResult, />0%<|atlas-listening-rate/u);
  } finally {
    await server.close();
  }
});
