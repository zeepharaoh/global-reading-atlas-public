import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { atlasPages, countriesOnPage } from "../src/content/dashboard/atlas-pages.js";

test("the header counts countries with observations, including a reported zero", () => {
  const observations = [
    { country_iso3: "A", participation: 0, year: 2022 },
    { country_iso3: "A", participation: 25, year: 2023 },
    { country_iso3: "B", participation: null, year: 2025 },
    { country_iso3: "C", participation: 19, year: 2020 },
  ];
  const queries = {
    audiobook_history: { rows: observations }, audiobook_activity: { rows: [{ country_iso3: "D", participation: 10, year: 2024 }] },
    storytel_audio_2026: { rows: [{ country_iso3: "E", record_type: "moment", participation: 14, year: 2026 }] },
    genre_history: { rows: observations },
  };
  assert.deepEqual([...countriesOnPage("audiobooks", queries)], ["A"]);
  assert.deepEqual([...countriesOnPage("genres", queries)], ["A"]);
});

test("each shortcut points to a chart section on its page", async () => {
  const source = await readFile(new URL("../src/content/dashboard/DashboardContent.jsx", import.meta.url), "utf8");
  const segments = await readFile(new URL("../src/content/dashboard/CountrySegments.jsx", import.meta.url), "utf8");
  for (const [tab, page] of Object.entries(atlasPages)) {
    const view = tab === "segments" ? segments : source.split(`function ${tab[0].toUpperCase() + tab.slice(1)}() {`)[1]?.split("\nfunction ")[0];
    assert.ok(view, tab);
    for (const [id] of page.jumps) assert.ok(view.includes(`id="${id}"`), id);
  }
});
