import json
from pathlib import Path

import pandas as pd

from src.updates import history

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "dst_dk_fiction_formats"


def test_danish_formats_match_statbank_cells_and_keep_the_fiction_scope():
    review = json.loads((ROOT / "data/curated/dk_fiction_formats_review_20261207.json").read_text())
    rows = pd.read_csv(ROOT / "data/processed/format_history.csv")
    fiction = rows.loc[rows.source_id.eq(SOURCE)]
    labels = {"Physical books": "Print", "E-books": "Ebook", "Audio books": "Audiobook"}
    expected = {
        (labels[cell["format"]], year): cell[str(year)]
        for cell in review["data_cells"]
        for year in review["observation_years"]
    }
    assert fiction.set_index(["format_label", "year"]).participation.to_dict() == expected
    assert fiction.book_scope.eq("Fiction").all()
    assert fiction.publication_date.eq("2026-03-04").all()
    assert fiction.period.str.contains("no separate format recall window").all()
    audio = history(rows)
    assert SOURCE not in set(audio.source_id)
    assert "mofibo_megafon_dk_2026" in set(audio.loc[audio.country_iso3.eq("DNK"), "source_id"])
