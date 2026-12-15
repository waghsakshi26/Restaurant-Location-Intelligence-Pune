"""
Central configuration for the Restaurant Location Intelligence: Pune project.

Every script imports this file, so paths, thresholds and scoring weights live in ONE place.
"""
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# ----------------------------------------------------------------------------------
# 1. COLUMN OVERRIDES
# The cleaning script auto-detects common column names (name, locality/location, cuisines,
# cost, rating, votes). If your dataset uses different names, tell the script here, e.g.
#   COLUMN_OVERRIDES = {"locality": "Locality Verbose", "cost": "Average Cost for two"}
# Valid keys: name, locality, cuisines, cost, rating, votes, city, delivery
# ----------------------------------------------------------------------------------
# Pre-filled for the Kaggle "Zomato Pune 2" file (zomato_outlet_final.csv). Overrides that do not
# exist in a file are ignored, so the sample file still works. A LIST means "combine these columns":
# ratings are averaged, review counts are added (dine-in + delivery).
COLUMN_OVERRIDES = {
    "name": "rest_name",
    "locality": "loc",
    "cuisines": "cuisine",
    "cost": "cost",
    "rating": ["dine_rating", "delivery_rating"],
    "votes": ["dine_reviews", "delivery_reviews"],
}

# ----------------------------------------------------------------------------------
# 2. BUSINESS RULES
# ----------------------------------------------------------------------------------
CITY_NAME = "pune"                 # rows are filtered to this city if the dataset has a city column
MAX_REASONABLE_COST = 10000        # cost-for-two above this (Rs) is treated as a data error
PRICE_BANDS = {                    # upper limit (Rs, cost for two) -> label
    300: "Budget",                 # Pune cost-for-two in this data: median ~Rs 400, 75th pct ~Rs 700, 90th ~Rs 1,300
    600: "Mid",
    1200: "Premium",
    float("inf"): "Fine Dining",
}

# Locality text such as "The Westin, Mundhwa" = "<hotel/building>, <area>". The AREA is the LAST part.
LOCALITY_PART = "last"             # "last" or "first" (use "first" for "Koregaon Park, Pune"-style values)
LOCALITY_ALIASES = {               # fix different spellings of the same area
    "Hinjewadi": "Hinjawadi",
    "Kondhawa": "Kondhwa",
    "Yerwada": "Yerawada",
    "Camp": "Camp Area",
}
EXCLUDE_LOCALITIES = ["Lonavala", "Khandala", "Lavasa", "Pune"]   # outside Pune city / too vague to analyse
MIN_RESTAURANTS_PER_LOCALITY = 10  # localities with fewer outlets are dropped (too little evidence)

# ----------------------------------------------------------------------------------
# 3. OPPORTUNITY SCORE (see README -> Methodology)
#    score = 100 * (W_DEMAND * demand_rank + W_GAP * quality_gap_rank + W_LOWCOMP * low_competition_rank)
#    where each *_rank is a percentile rank (0-1) among eligible area-cuisine combinations.
# ----------------------------------------------------------------------------------
MIN_RESTAURANTS_PER_COMBO = 5      # ignore area-cuisine pairs with fewer restaurants (one popular outlet would distort the average)
MIN_CITY_RESTAURANTS_PER_CUISINE = 40   # the cuisine must be established citywide (filters out niche menu tags)
W_DEMAND = 0.50                    # votes per restaurant  (customer interest relative to supply)
W_GAP = 0.30                       # 5 - avg rating        (existing players are weak -> room for a better one)
W_LOWCOMP = 0.20                   # fewer restaurants     (less competition)
TOP_N_OPPORTUNITIES = 15


def get_paths(sample: bool = False) -> dict:
    """Return all input/output paths. Sample mode writes to separate "sample" sub-folders so
    synthetic results can never be mixed up with real results."""
    def sub(base: Path) -> Path:
        return base / "sample" if sample else base

    paths = {
        "raw_dir": ROOT / "data" / "raw",
        "sample_file": ROOT / "data" / "sample" / "sample_pune_restaurants_SYNTHETIC.csv",
        "processed": sub(ROOT / "data" / "processed"),
        "outputs": sub(ROOT / "outputs"),
        "excel": sub(ROOT / "excel"),
        "charts": sub(ROOT / "docs" / "charts"),
        "sql_dir": ROOT / "sql",
    }
    for key in ("processed", "outputs", "excel", "charts"):
        paths[key].mkdir(parents=True, exist_ok=True)
    return paths


def parse_args(description: str):
    p = argparse.ArgumentParser(description=description)
    p.add_argument("--sample", action="store_true",
                   help="Use the SYNTHETIC sample file (only to test that the pipeline runs).")
    p.add_argument("--input", type=str, default=None,
                   help="Path to your raw CSV. Default: the first .csv found in data/raw/")
    return p.parse_args()


def sample_banner(sample: bool):
    if sample:
        print("\n" + "!" * 78)
        print("  SAMPLE MODE: using SYNTHETIC (made-up) data. Results are NOT real Pune insights.")
        print("  Never put numbers from sample mode on your resume or in your README.")
        print("!" * 78 + "\n")
