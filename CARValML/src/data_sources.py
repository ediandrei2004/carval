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

`load_frame(cfg)` is what training, the model comparison and the lookup builder
call: the stacked frame plus the config's data preparation (badge-rule version,
power repair, split, unused stock, row cleaning), with the split column set.
With eu_v7's config it returns exactly the frame eu_v7 was trained on.
"""
from pathlib import Path

import numpy as np
import pandas as pd

from .catalog_link import link_listings, resolve_lines

# when each source's listings were online
LISTING_YEARS = {"as24": 2025, "de2023": 2023}
PROCESSED_DIR = Path(__file__).resolve().parents[1] / "data" / "processed"


def _as24(rules: int = 1) -> pd.DataFrame:
    from .data_loading_eu import load_eu_enriched
    df = load_eu_enriched(rules=rules)
    df["source"] = "as24"
    df["listing_year"] = LISTING_YEARS["as24"]
    return df


def _de2023(rules: int = 1) -> pd.DataFrame:
    from .data_loading_de2023 import load_de2023_enriched
    return load_de2023_enriched(rules=rules)


_LOADERS = {"as24": _as24, "de2023": _de2023}


def load_training_frame(sources=("as24", "de2023"), rules: int = 1) -> pd.DataFrame:
    parts = []
    for s in sources:
        df = _LOADERS[s](rules)
        if s != "de2023":                      # the adapter already links + resolves
            df = link_listings(resolve_lines(df))
            df["engine_liters"] = df["engine_liters"].fillna(df["cat_liters"])
        parts.append(df)
    df = pd.concat(parts, ignore_index=True)
    df["car_age"] = (df["listing_year"] - df["year"]).clip(lower=0)
    df["km_per_year"] = df["mileage"] / df["car_age"].replace(0, 1)
    return df


def load_frame(cfg, log_dir: Path | None = PROCESSED_DIR) -> pd.DataFrame:
    """The frame a config trains on, with its `split`. Steps, in order:
        1. stack the sources with the config's badge rules (`taxonomy_rules`)
        2. rules 2+: the power check behind the badges (src/taxonomy.demote_implausible_tiers)
        3. `clean_rows`: hp of 1-5 → unknown
        4. the split, on EVERY row: a row's split never depends on what is dropped later,
           so eu_v7's and eu_v8's splits agree on every car that both keep
        5. `drop_unused_stock`: brand-new ads → <log_dir>/new_prices.csv, out of the frame
        6. `country_index`: NL / AT / FR prices to German level (src/country_index.py)
        7. `clean_rows`: the plausibility rules → <log_dir>/<version>_dropped_rows.csv
    `df.attrs["prep"]` records the counts; `log_dir=None` writes no CSVs."""
    from .cleaning import clean_frame, repair_power, split_unused_stock
    from .data_loading_eu import load_eu_enriched
    from .evaluation import split_frame
    from .taxonomy import demote_implausible_tiers

    rules = cfg.taxonomy_rules
    df = load_training_frame(cfg.sources, rules=rules) if cfg.sources else load_eu_enriched(rules=rules)
    prep = {"rows_loaded": int(len(df))}
    if cfg.model_fixes:
        from .model_fixes import apply as apply_model_fixes
        df = apply_model_fixes(df, rules)
        prep["model_fixes"] = df.attrs["model_fixes"]
    # the audit of 2026-12-28 (src/label_fixes.py); each part by name, so it can be tested alone
    fixes = set(cfg.audit_fixes)
    if "labels" in fixes:
        from .label_fixes import fix_labels
        df = fix_labels(df, rules)
        prep["label_fixes"] = df.attrs["label_fixes"]
    if "generations" in fixes:
        from .label_fixes import fix_generations
        df = fix_generations(df)
        prep["generation_from_code"] = df.attrs["generation_from_code"]
    if "engines" in fixes:
        from .label_fixes import fix_drivetrain, fix_engine_sizes
        relinked = link_listings(df, merge_lines=True)             # with the ordinary Focus engines back
        focus = relinked["cat_liters"].notna() & df["engine_liters"].isna()
        df.loc[focus, "engine_liters"] = relinked.loc[focus, "cat_liters"]
        df = fix_engine_sizes(fix_drivetrain(df))
        prep["engine_sizes"] = df.attrs["engine_sizes"]
    if "shape" in cfg.categorical_features:
        from .label_fixes import add_shape
        df = add_shape(df)
    if rules >= 2:
        df = demote_implausible_tiers(df, rules=rules)
        prep["tiers_demoted"] = int(df["tier_demoted"].sum())
        prep["hp_blanked_for_badge"] = int(df["hp_blanked"].sum())
    if cfg.clean_rows:
        df = repair_power(df)
        prep["power_repaired"] = df.attrs["power_repaired"]
    df["split"] = split_frame(df, by_car=cfg.split_by_car)
    if cfg.drop_unused_stock:
        df, new = split_unused_stock(df, (log_dir / "new_prices.csv") if log_dir else None)
        prep["new_price_ads_removed"] = int(len(new))
    countries = {} if cfg.country_index in (True, False) else {"countries": tuple(cfg.country_index)}
    if "indexes" in fixes:
        # countries first (against AutoScout24 Germany alone), so the 2023 prices are compared with 2025 prices
        # at German level; the other way round, the Dutch and Austrian taxes hid half of the price fall
        from .country_index import apply as apply_country_index
        from .price_index import apply as apply_price_index
        log = lambda name: (log_dir / f"{cfg.version_tag}_{name}_index.csv") if log_dir else None
        df = apply_country_index(df, log("country"), same_market=True, **countries)
        prep["country_index"] = {"rows_adjusted": df.attrs["country_index"].get("rows_adjusted", 0)}
        df = apply_price_index(df, latest_market_year(cfg.sources), log("price"), matched_power=True)
        prep["price_index"] = df.attrs["price_index"]
    elif cfg.price_index and cfg.sources:
        # before the cleaning, so its comparable-car medians compare prices on one market level
        from .price_index import apply as apply_price_index
        df = apply_price_index(df, latest_market_year(cfg.sources),
                               (log_dir / f"{cfg.version_tag}_price_index.csv") if log_dir else None)
        prep["price_index"] = df.attrs["price_index"]
    if cfg.country_index and "indexes" not in fixes:
        # after the year index (Germany 2023 is then on 2025 level, so it can serve as the
        # German reference) and before the cleaning (its peer medians then compare one market)
        from .country_index import apply as apply_country_index
        df = apply_country_index(df, (log_dir / f"{cfg.version_tag}_country_index.csv") if log_dir else None, **countries)
        prep["country_index"] = {"rows_adjusted": df.attrs["country_index"].get("rows_adjusted", 0)}
    if cfg.clean_rows:
        df = clean_frame(df, (log_dir / f"{cfg.version_tag}_dropped_rows.csv") if log_dir else None,
                         cheap_rule=cfg.cheap_outliers, pricey_rule=cfg.pricey_outliers)
        prep["dropped"] = df.attrs["dropped"]
    if cfg.size_features:
        from .size_features import add_size
        df = add_size(df)
    prep["rows_kept"] = int(len(df))
    df = df.reset_index(drop=True)
    df.attrs["prep"] = prep
    return df


def latest_market_year(sources) -> int:
    """The newest market a model trained on these sources has seen (the API prices in it)."""
    return max(LISTING_YEARS[s] for s in sources)
