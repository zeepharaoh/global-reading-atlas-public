# Global Reading Atlas

A Python project for exploring how people read and listen to books, which genres they choose, and what public data tells us about different markets.

It covers paper books, ebooks and audiobooks, alongside publishers, retailers, subscription services and libraries.

**[Open the Streamlit dashboard](https://globalreadingatlas.streamlit.app/)**

[Browser dashboard and notebook reports](https://zeepharaoh.github.io/global-reading-atlas-public/)

No installation or account is needed for the browser version. This is an independent project using public sources, not an official Storytel publication. It contains no internal Storytel data.

![Worldwide evidence coverage](outputs/coverage_map.png)

## What's included

- An interactive dashboard with Industry, Audiobooks, Market segments, Reading, Formats, Genres and Coverage views.
- Two real Python notebooks with saved results and charts.
- Reviewed source data, links, table/page references and measurement notes.
- A company register and published industry revenue series.
- Checks for missing values, source definitions and changes to the evidence.

The country roster covers 249 countries and territories. That is a research roster, not complete data coverage. The reviewed company register currently contains 29 companies and services, with parent and brand overlap kept visible.

Industry includes 29 country profiles, 48 monetary series and 112 published observations. Choose Country, then Revenue measure. Each source keeps its scope, reported currency and observation years. The [October industry review](docs/INDUSTRY_REVIEW_20261025.md) lists the initial sources and gaps. The [Italy review](data/curated/industry_italy_review_20261109.json) adds 2024 and 2025 spending on print books, ebooks and audiobook subscriptions.

Market segments groups countries with extracted observations by available audiobook audience, separate monetary and genre evidence. Countries with no numeric observations are excluded. Filter the groups, inspect a country and download its reviewed rows. These are research groups, not a market attractiveness score. Missing evidence does not mean no demand. The optional reading context uses the comparable Eurostat 2022 baseline. [Segmentation rules](docs/MARKET_SEGMENTS.md)

The [25 October 2026 research update](docs/RESEARCH_UPDATE_20261025.md) adds more country and genre evidence. The Genres country list includes all 16 countries with reviewed genre evidence, with each source, question, format and observation year kept separate. The [November source expansion](data/curated/expansion_review_20261116.json) adds Brazilian lifetime audiobook experience, Danish monthly listening and genre questions, independent Polish book genres and UK use of print, ebooks and audiobooks at least four times weekly. Observation years, age groups and frequency definitions stay with each figure.

Mexico’s 2026 book types and the latest company releases are included in the 20 November review. [Survey review](data/curated/source_release_review_20261120.json) · [Company review](data/curated/company_release_review_20261120.json)

The 23 November review adds Kobo’s announced subscription launches and ebook library integration. It also records source access limits and the retained Canadian publisher figures. [Survey review](data/curated/source_release_review_20261123.json) · [Company review](data/curated/company_release_review_20261123.json)

The 30 November review extends Kobo’s dated 2026 launch timeline and records AAP’s September and January to September 2026 Trade format revenues as period-specific context. These amounts do not extend the annual charts. Canadian publisher checks now use the official CSV download; the reviewed 2022 and 2024 values are unchanged. [Survey review](data/curated/source_release_review_20261130.json) · [Company review](data/curated/company_release_review_20261130.json)

The [3 December review](data/curated/source_release_review_20261203.json) adds Italian 2024 listening and separate Danish and Norwegian audiobook monetary observations. Finland's listening or download activity stays separate from listening reach; its 2025 and 2026 questions were not asked. The review also clarifies Eurostat's completed-book definition and private-household population. Unresolved Finnish revenue and New Zealand survey bases remain excluded.

In **Industry**, choose a library network and format to see annual digital loans. **Formats** includes the usual fiction formats reported by Danish residents aged 16 and over in 2024 and 2025. The December review also records KVB’s August 2026 catalogue counts for Libris.nl. [7 December source review](data/curated/source_release_review_20261207.json)


## Run the dashboard locally

Requires Python 3.12 or newer. No Python packages or JavaScript tools are needed to view the committed dashboard.

```bash
git clone https://github.com/zeepharaoh/global-reading-atlas-public.git
cd global-reading-atlas-public
python3 main.py serve --open-browser
```

On Windows, use `py -3 main.py serve --open-browser` for the last command.

The local address is `http://localhost:4173/`. Keep the terminal open while using it and press Ctrl+C to stop. If the port is busy, add `--port 4174`.

That local address works on your own computer. Share the public browser link with other people.

You can also choose **Code → Download ZIP** on GitHub, extract the full folder, then run the last command from the folder containing `main.py`. Keep the whole project together, including `dashboard/dist/` and its JSON file.

Use any editor you prefer. [The setup and sharing guide](docs/SHARING.md) covers the browser, terminal, JupyterLab and VS Code.

## Run the Streamlit app

The [hosted Streamlit app](https://globalreadingatlas.streamlit.app/) opens in a browser with no installation needed. It uses the same reviewed data and source notes, with seven evidence views and a Reports view. Reports opens both notebook analyses inside Streamlit and provides HTML and notebook downloads. The app opens on Audiobooks.

To run your own local copy:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run streamlit_app.py
```

Open `http://localhost:8501`. See the [Streamlit guide](docs/STREAMLIT.md) for Windows commands, hosting and app tests. The existing browser dashboard and reports remain available through the link above.

## Work with the notebooks

- [Audiobook market analysis](notebooks/02_audiobook_market_check.ipynb)
- [Reading and listening analysis](notebooks/01_reading_and_listening_analysis.ipynb)

Both notebooks use the same reviewed evidence as the dashboard. Read their saved results in Streamlit Reports, download the notebook files there, or preview them on GitHub. The reports are also available in the browser edition.

To run or edit them, create a Python environment. The commands below also install [JupyterLab](https://jupyter.org/install), which opens the notebooks in your browser.

macOS / Linux:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install ".[analysis]" jupyterlab
.venv/bin/python -m jupyterlab
```

Windows:

```powershell
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install ".[analysis]" jupyterlab
.venv\Scripts\python.exe -m jupyterlab
```

In JupyterLab, open either `.ipynb` file from `notebooks/`, use the Python kernel from this environment, then run all cells. The notebooks work from cached data and do not need Storytel access.

For **VS Code**, open the project folder, install the Microsoft Python and Jupyter extensions, then open a notebook and use **Select Kernel** to choose the project `.venv`. See the [official notebook guide](https://code.visualstudio.com/docs/datascience/jupyter-notebooks).

**PyCharm is optional:** open the same folder, select the project `.venv` interpreter and notebook kernel, and run the notebook. Saved dashboard and analysis run configurations are included in `.run/`.

## Data and limitations

Main sources include Eurostat, Pew Research Center, YouGov, Creative Australia, INEGI, Instituto Pró-Livro, the National Library of Poland, Mofibo / MEGAFON, The Reading Agency, Centre national du livre, Audible / Verian, KVB Boekwerk, FGEE, BookNet Canada, Singapore's National Library Board, Nordic media surveys, the Audio Publishers Association, the Association of American Publishers, the UK Publishers Association and official company releases. Links and definitions are in [the source register](data/source_register.json).

The main observation window starts in 2022. Older US observations are retained as historical context. A source-check date is separate from the year a survey describes. New observations are added only when published evidence can be checked; missing years are not estimated.

A few rules matter when reading the charts:

- Annual participation, daily reach and preferences among existing readers or listeners measure different things.
- Print, ebook and audiobook audiences overlap. Their percentages cannot be added together.
- Genre questions can allow multiple answers; these percentages are not shares of books sold or listened to.
- Survey populations and methods differ across countries and years. A country ranking is not valid unless the bases are comparable.
- Company-wide revenue, audiobook revenue, subscribers and publisher sales stay separate. Parent and brand records can overlap.
- Planned launches and announced acquisitions are distinguished from completed operations.

The Canadian 2024 and 2025 waves remain separate. The 2025 report was published in May 2026 and covers an unweighted English-speaking adult reader panel, not the whole Canadian population. US 2025 participation is shown separately from the earlier telephone-survey series because the survey method changed.

The dashboard presents public evidence for readers to assess. Country entry and growth conclusions belong in separate analysis. Public survey evidence alone does not establish the best country to enter. Pricing, catalogue rights, competition, acquisition cost, retention and margins also matter.

## Update or extend the project

To get the latest version, download a fresh ZIP or clone the repository into a new folder. Keep a separate copy of any notebooks or changes you want to save. The public repository is shared as one release snapshot, so an older clone may need to be replaced rather than updated with Git pull.

To suggest a source, include its official URL, observation year, table/page, metric, unit, geography, population and recall period. Open a GitHub issue or submit a pull request.

[Maintainer instructions](docs/MAINTAINING.md) cover validation, notebook reports, evidence refreshes, dashboard source builds and browser deployment. Viewing the dashboard uses the committed build; running the notebooks uses the Python environment above.

## Source rights

Original reports and microdata retain their publishers' rights. Survey PDFs are not redistributed. Natural Earth geometry is [public domain](https://www.naturalearthdata.com/about/terms-of-use/). Keep the [third-party dependency notices](THIRD_PARTY_NOTICES.txt) with redistributed application files. This repository does not grant a blanket license over third-party material.
