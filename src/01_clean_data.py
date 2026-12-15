"""
STEP 1 - DATA CLEANING (Python / pandas)

Input : raw Zomato-style restaurant CSV (data/raw/*.csv)  or  --sample for the synthetic file
Output: data/processed/restaurants_master.csv      (one row per restaurant)
        data/processed/restaurant_cuisines.csv     (one row per restaurant-cuisine pair)
        outputs/data_quality_report.txt            (what was cleaned and how many rows were affected)

Why these steps? Real-world data is messy. A recruiter wants to see that you (a) inspected the data,
(b) fixed problems with a clear rule, and (c) kept a record of what you changed.
"""
import re
import sys
import numpy as np
import pandas as pd
import config

# Likely column names for each field (checked in this order, ignoring case/spaces/symbols)
CANDIDATES = {
    "name":     ["name", "restaurantname", "restname", "restaurant", "title"],
    "locality": ["locality", "location", "loc", "area", "localityverbose", "neighbourhood", "neighborhood", "listedincity"],
    "cuisines": ["cuisines", "cuisine"],
    "cost":     ["costfortwo", "approxcostfortwopeople", "averagecostfortwo", "averagecost", "costfor2",
                 "costfortwopeople", "approxcost", "cost", "price", "pricefortwo"],
    "rating":   ["rating", "rate", "aggregaterating", "ratings", "diningrating", ["dinerating", "deliveryrating"]],
    "votes":    ["votes", "ratingcount", "ratingcounts", "reviews", "reviewcount", "totalreviews", ["dinereviews", "deliveryreviews"]],
    "link":     ["link", "url"],
    "city":     ["city"],
    "delivery": ["onlineorder", "hasonlinedelivery", "onlinedelivery", "delivery"],
}


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


def detect_columns(df: pd.DataFrame) -> dict:
    """Return {field: column name OR list of column names}. A list means 'combine these columns'
    (ratings are averaged, review counts are added). Overrides that do not exist in the file are ignored."""
    lookup = {norm(c): c for c in df.columns}
    mapping = {}
    for key, options in CANDIDATES.items():
        override = config.COLUMN_OVERRIDES.get(key)
        if override is not None:
            wanted = [override] if isinstance(override, str) else list(override)
            present = [c for c in wanted if c in df.columns]
            if present:
                mapping[key] = present[0] if isinstance(override, str) else present
                continue
        for opt in options:
            if isinstance(opt, list):                       # several columns combined
                found = [lookup[norm(o)] for o in opt if norm(o) in lookup]
                if found:
                    mapping[key] = found
                    break
            elif norm(opt) in lookup:
                mapping[key] = lookup[norm(opt)]
                break
    return mapping


def numeric_from(df: pd.DataFrame, cols, how: str) -> pd.Series:
    """Read one or several columns as numbers. how = 'mean' (ratings) or 'sum' (vote / review counts)."""
    cols = [cols] if isinstance(cols, str) else cols
    frame = pd.concat([to_number(df[c]) for c in cols], axis=1)
    return frame.mean(axis=1) if how == "mean" else frame.sum(axis=1, min_count=1)


def to_number(series: pd.Series) -> pd.Series:
    """'Rs. 1,200 for two' -> 1200 ;  '4.1/5' -> 4.1 ;  '1.2K' -> 1200 ;  'NEW' / '-' / '' -> NaN"""
    text = series.astype(str).str.replace(",", "", regex=False).str.strip()
    parts = text.str.extract(r"(\d+\.?\d*)\s*([KkMm])?(?![A-Za-z])")
    number = pd.to_numeric(parts[0], errors="coerce")
    multiplier = parts[1].str.lower().map({"k": 1_000, "m": 1_000_000}).fillna(1)
    return number * multiplier


def smart_title(text):
    """Title-case but keep short acronyms: 'fc road' -> 'FC Road', 'bbq' -> 'BBQ'."""
    if not isinstance(text, str):
        return text
    words = []
    for w in text.split():
        words.append(w.upper() if (w.isupper() and len(w) <= 3) else w.capitalize())
    return " ".join(words)


def price_band(cost):
    if pd.isna(cost):
        return "Unknown"
    for upper, label in config.PRICE_BANDS.items():
        if cost <= upper:
            return label
    return "Unknown"


def main():
    args = config.parse_args("Step 1: clean the raw restaurant data")
    paths = config.get_paths(args.sample)
    config.sample_banner(args.sample)
    log = []

    def note(msg):
        print(msg)
        log.append(msg)

    # ---- 1. LOAD -----------------------------------------------------------------
    if args.sample:
        src = paths["sample_file"]
    elif args.input:
        src = args.input
    else:
        csvs = sorted(paths["raw_dir"].glob("*.csv"))
        if not csvs:
            sys.exit("No CSV found in data/raw/. Download the dataset first (see data/raw/README.md), "
                     "or run with --sample to test the pipeline.")
        src = csvs[0]
    df = pd.read_csv(src, encoding="utf-8", encoding_errors="replace", low_memory=False)
    note(f"[1] Loaded {src}\n    raw shape: {df.shape[0]:,} rows x {df.shape[1]} columns")

    # ---- 2. MAP COLUMNS ----------------------------------------------------------
    m = detect_columns(df)
    note(f"[2] Column mapping detected: {m}")
    required = ["name", "locality", "cuisines"]
    missing = [r for r in required if r not in m]
    if missing:
        sys.exit(f"Could not find columns for {missing}. Columns in file: {list(df.columns)}\n"
                 f"Fix: add them to COLUMN_OVERRIDES in src/config.py")
    for optional in ("cost", "rating", "votes"):
        if optional not in m:
            note(f"    WARNING: no '{optional}' column found - related metrics will be limited.")

    d = pd.DataFrame({"name": df[m["name"]], "locality": df[m["locality"]], "cuisines": df[m["cuisines"]]})
    d["cost_for_two"] = numeric_from(df, m["cost"], "mean") if "cost" in m else np.nan
    d["rating"] = numeric_from(df, m["rating"], "mean") if "rating" in m else np.nan
    d["votes"] = numeric_from(df, m["votes"], "sum") if "votes" in m else np.nan
    if "delivery" in m:
        d["online_delivery"] = (df[m["delivery"]].astype(str).str.strip().str.lower()
                                .map({"yes": "Yes", "true": "Yes", "1": "Yes", "no": "No", "false": "No", "0": "No"})
                                .fillna("Unknown"))
    else:
        d["online_delivery"] = "Unknown"

    # ---- 3. FILTER TO PUNE -------------------------------------------------------
    if "city" in m:
        city = df[m["city"]].astype(str).str.lower()
        keep = city.str.contains(config.CITY_NAME, na=False)
        if keep.sum() == 0:
            top = df[m["city"]].value_counts().head(8).to_dict()
            sys.exit(f"No rows for '{config.CITY_NAME}'. Cities in file: {top}")
        note(f"[3] City filter: kept {keep.sum():,} of {len(d):,} rows ({config.CITY_NAME})")
        d = d[keep.values].copy()
    else:
        note("[3] No city column - assuming the whole file is already Pune.")

    # ---- 4. STANDARDISE TEXT -----------------------------------------------------
    # Names can contain hidden line breaks (e.g. "Mix@36 - The Westin\r\r\n      ") -> collapse all whitespace.
    d["name"] = d["name"].astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
    part = -1 if config.LOCALITY_PART == "last" else 0
    d["locality"] = (d["locality"].astype(str).str.split(",").str[part].str.strip()
                     .replace({"": np.nan, "nan": np.nan, "None": np.nan}).apply(smart_title)
                     .replace(config.LOCALITY_ALIASES))
    if "link" in m:
        d["link"] = df.loc[d.index, m["link"]].astype(str).str.strip()
    note(f"[4] Standardised text: collapsed hidden line breaks in names; locality = {config.LOCALITY_PART} part of "
         f"the text before/after commas; merged spelling variants {list(config.LOCALITY_ALIASES)}.")

    # ---- 5. MISSING VALUES -------------------------------------------------------
    before = len(d)
    d["cuisines"] = d["cuisines"].astype(str).str.strip().replace({"": np.nan, "nan": np.nan, "None": np.nan})
    d = d.dropna(subset=["name", "locality", "cuisines"])
    note(f"[5] Dropped {before - len(d):,} rows missing name / locality / cuisines.")
    n_unrated = d["rating"].isna().sum()
    note(f"    Kept {n_unrated:,} unrated/new restaurants (rating left blank so it does not distort averages).")
    d["votes"] = d["votes"].fillna(0).astype(int)

    # ---- 6. OUTLIERS / BAD VALUES --------------------------------------------------
    bad_cost = (d["cost_for_two"] <= 0) | (d["cost_for_two"] > config.MAX_REASONABLE_COST)
    d.loc[bad_cost, "cost_for_two"] = np.nan
    bad_rating = (d["rating"] < 0) | (d["rating"] > 5)
    d.loc[bad_rating, "rating"] = np.nan
    note(f"[6] Set {bad_cost.sum():,} impossible costs and {bad_rating.sum():,} impossible ratings to blank.")

    # ---- 7. DUPLICATES -------------------------------------------------------------
    before = len(d)
    key = ["link"] if "link" in d.columns else ["name", "locality"]
    d = d.sort_values("votes", ascending=False).drop_duplicates(subset=key, keep="first")
    note(f"[7] Removed {before - len(d):,} duplicate listings (same {' + '.join(key)}; kept the one with most votes). "
         f"Outlets of the same chain in one area are kept - they are real competitors.")

    # ---- 7b. SCOPE: drop non-Pune places and tiny localities -------------------------
    before = len(d)
    d = d[~d["locality"].isin(config.EXCLUDE_LOCALITIES)]
    counts = d["locality"].map(d["locality"].value_counts())
    n_small = int((counts < config.MIN_RESTAURANTS_PER_LOCALITY).sum())
    d = d[counts >= config.MIN_RESTAURANTS_PER_LOCALITY]
    note(f"[7b] Scope filter: removed {before - len(d):,} rows ({before - len(d) - n_small} in excluded places "
         f"{config.EXCLUDE_LOCALITIES}, {n_small} in localities with < {config.MIN_RESTAURANTS_PER_LOCALITY} outlets).")

    # ---- 8. FEATURES -----------------------------------------------------------------
    d = d.reset_index(drop=True)
    d.insert(0, "restaurant_id", ["R" + str(i + 1).zfill(5) for i in range(len(d))])
    d["price_band"] = d["cost_for_two"].apply(price_band)
    cu_list = d["cuisines"].str.split(",").apply(lambda xs: [smart_title(x.strip()) for x in xs if x.strip()])
    d["cuisines"] = cu_list.apply(lambda xs: ", ".join(xs))
    d["primary_cuisine"] = cu_list.apply(lambda xs: xs[0] if xs else np.nan)
    d["n_cuisines"] = cu_list.apply(len)
    note("[8] Created restaurant_id, price_band, primary_cuisine, n_cuisines.")

    # ---- 9. ONE ROW PER CUISINE ------------------------------------------------------
    # A restaurant serving 'North Indian, Chinese' competes in BOTH cuisines, so we explode the list.
    ex = d.assign(cuisine=cu_list).explode("cuisine")
    ex = ex[["restaurant_id", "name", "locality", "cuisine", "cost_for_two", "price_band", "rating", "votes"]]
    note(f"[9] Exploded cuisines: {len(d):,} restaurants -> {len(ex):,} restaurant-cuisine rows, "
         f"{ex['cuisine'].nunique()} distinct cuisines, {d['locality'].nunique()} localities.")

    d.to_csv(paths["processed"] / "restaurants_master.csv", index=False)
    ex.to_csv(paths["processed"] / "restaurant_cuisines.csv", index=False)

    report = ["DATA QUALITY REPORT", "=" * 60] + log
    if args.sample:
        report.insert(1, "!! SAMPLE MODE - SYNTHETIC DATA - NOT REAL RESULTS !!")
    (paths["outputs"] / "data_quality_report.txt").write_text("\n".join(report), encoding="utf-8")
    print(f"\nSaved cleaned files to {paths['processed']}")


if __name__ == "__main__":
    main()
