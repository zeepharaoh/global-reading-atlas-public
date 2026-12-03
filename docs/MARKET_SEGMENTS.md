# Country market research segments

Market segments organises countries with extracted observations around what can be studied next. Countries with no qualifying numeric observations are excluded. It uses the same reviewed observations as the dashboard and the audiobook notebook. Coverage retains the full research roster for source auditing.

| Group | Evidence available | Next question |
| --- | --- | --- |
| Audience and audio revenue | Standalone listening observations and a separate audiobook monetary series | Do local rights, prices, competition and unit economics support an opportunity? |
| Audience evidence, revenue gap | Listening observations without a separate monetary series | What is the paid demand and willingness to pay? |
| Audio signals, audience gap | Audiobook genres, monetary evidence or listening/download activity without a population or reader subset listening observation | How many people listen within a defined population and recall period? |
| Broader book evidence | Numeric reading, format, genre or book industry observations without the audio evidence above | Is standalone audiobook evidence available? |

These are deterministic research groups. They are not statistical clusters, commercial maturity labels or investment rankings. The presence of evidence does not establish its representativeness or the attractiveness of a market. The group names describe gaps in this project's reviewed inventory, not proof that no data exists elsewhere.

## Rules

Every included country or territory has exactly one row. Only numeric observations from 2022 onward count. Missing or unreliable values do not become zero. An actual published zero still counts as an observation.

Audience evidence comes from `audiobook_history`. Daily reach, weekly or monthly use, annual participation, lifetime experience and reader subsets remain separate in the country details. No rates are averaged or compared across incompatible bases. Listener genre preferences alone never establish national listening reach.

Separate monetary evidence uses an explicit list in [src/segmentation.py](../src/segmentation.py): US APA audiobook publisher revenue, UK PA consumer digital audiobook revenue, Spanish FGEE audiobook billings, Swedish streamed audiobook retail revenue, Italian AIE audiobook subscription spending, Danish reporting publisher audiobook revenue and Norwegian member publisher audiobook revenue. Combined digital formats, all-book revenue, company totals and broader audio media do not fill the audiobook monetary gap. Values retain their original scope, currency, publication date and report vintage. Norway's changing member panel does not support a clean growth inference; Denmark's revised historical value must not be mixed with an older report.

Listening or downloading activity remains in `audiobook_activity`. Finland's three-month question combines those actions and does not establish pure listening reach, so it does not set the audience flag. Explicitly not-asked years remain null. Country details show these rows separately.

Audiobook genres come from `genre_history` where the format is Audiobook and the genre records in `storytel_audio_2026`. Multiple responses can overlap. Unreported genres remain unreported.

Broader book evidence uses actual numeric rows from the reading, formats, genres, industry and listener tables. Source register labels and company launch announcements do not establish audience demand or a monetary observation.

## Reading context

The optional filter compares the Eurostat 2022 baseline for people aged 16 and over in private households with the published EU27 estimate of 52.8%. It counts completed books in all formats, including audiobooks, during the previous 12 months, and excludes podcasts, schoolbooks, work manuals, magazines and journals. It does not isolate audiobook use or describe current demand. Germany's unreliable baseline remains missing. The threshold is the published aggregate, not a mean of the selected countries or a confidence bound.

## Filters and sources

Market segments uses the full reviewed observation window from 2022 onward. In the browser dashboard, each square represents a country or territory. Select a group to filter the country list. Select it again to see all groups. The reading context filter also updates the counts in the chart. In Streamlit, the overview counts all included countries. The filters update the country list, evidence grid and download. Select a country in either dashboard to inspect the observations, survey bases and original sources.

The Python preparation pipeline writes `data/processed/country_segments.csv` and the `country_segments` snapshot query. Both dashboards consume that query. The audiobook notebook reconciles it with the CSV and reproduces the group counts. The rules are recalculated when evidence is prepared, without fetching or inventing new observations.

For an entry decision, verify current service footprint, languages, catalogue rights, competition, pricing and launch costs. Assess growth within existing markets separately, using acquisition, retention and contribution margin evidence. These commercial inputs are outside the country grouping.
