"""
One training frame from several priced datasets (eu_v6 and later).

Datasets were collected at different times, so time is handled explicitly:

    listing_year   when the listing was online (the market it was priced in)
    car_age        listing_year - year: how old the car was *when it was priced*

A 2019 car is 4 in the 2023 data and 6 in the 2025 data. Measuring age from
today instead would call both 7 and hand the model two prices 20% apart for
"the same" car (reports/dataset_de2023.md). With age at the listing date, the
two snapshots become depreciation information instead of noise.

Each source's model lines are renamed to the catalog's spelling (the form sends
catalog names), and missing engine sizes come from the catalog where power,
fuel and year point to one displacement (src/catalog_link.py).

The original `load_eu_enriched()` is left as it was, so models up to eu_v5
(age counted from the calendar year at training time) still reproduce.
"""
import numpy as np
import pandas as pd

from .catalog_link import link_listings, resolve_lines

# when each source's listings were online
LISTING_YEARS = {"as24": 2025, "de2023": 2023}


def _as24() -> pd.DataFrame:
    from .data_loading_eu import load_eu_enriched
    df = load_eu_enriched()
    df["source"] = "as24"
    df["listing_year"] = LISTING_YEARS["as24"]
    return df


def _de2023() -> pd.DataFrame:
    from .data_loading_de2023 import load_de2023_enriched
    return load_de2023_enriched()


_LOADERS = {"as24": _as24, "de2023": _de2023}


def load_training_frame(sources=("as24", "de2023")) -> pd.DataFrame:
    parts = []
    for s in sources:
        df = _LOADERS[s]()
        if s != "de2023":                      # the adapter already links + resolves
            df = link_listings(resolve_lines(df))
            df["engine_liters"] = df["engine_liters"].fillna(df["cat_liters"])
        parts.append(df)
    df = pd.concat(parts, ignore_index=True)
    df["car_age"] = (df["listing_year"] - df["year"]).clip(lower=0)
    df["km_per_year"] = df["mileage"] / df["car_age"].replace(0, 1)
    return df


def latest_market_year(sources) -> int:
    """The newest market a model trained on these sources has seen (the API prices in it)."""
    return max(LISTING_YEARS[s] for s in sources)
