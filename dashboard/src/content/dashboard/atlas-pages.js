export const atlasPages = {
  audiobooks: {
    title: "Audiobook listening",
    summary: "Follow listening over time within one survey. Explore what listeners choose and when they listen.",
    coverage: "with listening estimates",
    jumps: [["audio-history-heading", "Listening history"], ["audio-study-heading", "Listener survey", "storytel_audio_2026"], ["audio-study-comparison-heading", "Five market comparison", "storytel_audio_2026"], ["audio-genres-heading", "Canadian genres"], ["audio-profile-heading", "Country profiles"], ["audio-freshness-heading", "Source checks"]],
  },
  industry: {
    title: "The book industry",
    summary: "Explore book sales, digital library loans and the companies behind them. Each source keeps its own currency, period and coverage.",
    coverage: "with revenue figures",
    jumps: [["industry-series-heading", "Sales by country"], ["industry-library-heading", "Library loans", "library_lending"], ["industry-companies-heading", "Company directory"]],
  },
  reading: {
    title: "Book readership",
    summary: "Eurostat asked people aged 16 and over in private households whether they had finished a book in the previous 12 months. The 2022 survey includes print, ebooks and audiobooks.",
    coverage: "with reading estimates",
    jumps: [["reading-comparison-heading", "Country comparisons"], ["reading-profile-heading", "Demographics"]],
  },
  formats: {
    title: "Reading by format",
    summary: "Explore how people use print books, ebooks and audiobooks. A reader can use more than one format.",
    coverage: "with format surveys",
    jumps: [["formats-history-heading", "Nordic surveys"], ["formats-us-heading", "US surveys"], ["formats-profile-heading", "Country profiles"]],
  },
  genres: {
    title: "Genre preferences",
    summary: "Explore the genres readers and listeners choose. Each survey keeps its own question, audience and observation year.",
    coverage: "with genre surveys",
    jumps: [["genres-explorer-heading", "Country explorer"], ["genres-listeners-heading", "Listener survey", "storytel_audio_2026"], ["genres-canada-heading", "Canadian formats"], ["genres-singapore-heading", "Singapore genres"]],
  },
  segments: {
    title: "Market segments",
    summary: "Find countries with published book and audiobook evidence and see which questions are still open.",
    jumps: [["segments-overview-heading", "Research groups"], ["segments-explorer-heading", "Country directory"], ["segments-country-heading", "Country profile"], ["segments-audience-heading", "Audience"], ["segments-activity-heading", "Listening or downloads", "audiobook_activity"], ["segments-revenue-heading", "Revenue"], ["segments-genres-heading", "Genres"]],
  },
  coverage: {
    title: "Evidence coverage",
    summary: "See where public sources provide figures, where research is still open, and which publications support each country.",
    jumps: [["coverage-readiness-heading", "World map"], ["coverage-sources-heading", "Source register"]],
  },
};

export function countriesOnPage(tab, queries) {
  const rows = id => queries[id]?.rows ?? [];
  const observed = (items, field = "participation") =>
    items.filter(row => row.year >= 2022 && Number.isFinite(row[field]));
  let evidence;
  switch (tab) {
    case "audiobooks":
      evidence = observed(rows("audiobook_history"));
      break;
    case "industry":
      evidence = observed(rows("industry_metrics"), "value");
      break;
    case "reading":
      evidence = observed(rows("europe"));
      break;
    case "formats":
      evidence = observed([...rows("format_history"), ...rows("us_formats")]);
      break;
    case "genres":
      evidence = observed([...rows("genre_history"), ...rows("storytel_audio_2026").filter(row => row.record_type === "genre")]);
      break;
    default:
      evidence = [];
  }
  return new Set(evidence.map(row => row.country_iso3).filter(Boolean));
}
