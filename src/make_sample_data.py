"""
Generates a SYNTHETIC (made-up) Pune restaurant file so the pipeline can be tested end-to-end
before you download the real Kaggle dataset.

!! Every number in this file is random. Do NOT use results from it on your resume. !!
"""
import numpy as np
import pandas as pd
from config import ROOT

rng = np.random.default_rng(42)

# locality -> (popularity weight, price multiplier)
LOCALITIES = {
    "Koregaon Park": (1.6, 1.6), "Kalyani Nagar": (1.4, 1.5), "Viman Nagar": (1.4, 1.2),
    "Baner": (1.7, 1.3), "Aundh": (1.2, 1.2), "Kothrud": (1.8, 1.0), "Hinjewadi": (1.3, 1.0),
    "Wakad": (1.2, 0.9), "Pimple Saudagar": (0.9, 0.85), "Pimpri": (0.7, 0.75),
    "Chinchwad": (0.8, 0.8), "Hadapsar": (1.1, 0.9), "Magarpatta": (0.8, 1.2),
    "Kharadi": (1.2, 1.2), "Wagholi": (0.5, 0.75), "Shivaji Nagar": (1.0, 0.95),
    "FC Road": (1.5, 0.95), "Deccan Gymkhana": (1.1, 1.05), "Camp": (1.3, 1.1),
    "Sadashiv Peth": (0.6, 0.7), "Swargate": (0.7, 0.7), "Katraj": (0.6, 0.7),
    "Bibwewadi": (0.7, 0.85), "Undri": (0.5, 0.8), "Sinhgad Road": (0.8, 0.8),
    "Dhanori": (0.5, 0.8), "Balewadi": (0.9, 1.2), "Pashan": (0.6, 0.95),
    "Warje": (0.6, 0.8), "Karve Nagar": (0.6, 0.85),
}
CUISINES = {  # cuisine -> weight
    "North Indian": 10, "Chinese": 8, "Fast Food": 7, "South Indian": 5, "Biryani": 5,
    "Cafe": 5, "Desserts": 4, "Pizza": 4, "Italian": 3, "Street Food": 3, "Mughlai": 3,
    "Continental": 2.5, "Maharashtrian": 2.5, "Bakery": 2.5, "Burger": 2.5, "Thai": 1.2,
    "Healthy Food": 1.0, "Mexican": 1.0, "Asian": 1.5, "Japanese": 0.6, "Korean": 0.5,
    "Seafood": 0.9, "Rolls": 1.5, "Ice Cream": 1.5, "Beverages": 2.0,
}
ADJ = ["Royal", "Spice", "Urban", "Tasty", "Golden", "Little", "Grand", "Fresh", "Classic", "Hungry",
       "Desi", "Smoky", "Green", "Blue", "Happy", "Annapurna", "Sai", "Shree", "Moon", "Lucky"]
NOUN = ["Kitchen", "Bites", "Treat", "Tadka", "Cafe", "Darbar", "Hub", "Corner", "Junction", "House",
        "Dhaba", "Bistro", "Express", "Point", "Studio", "Tales", "Plate", "Garden", "Table", "Cart"]

N = 2600
loc_names = list(LOCALITIES)
loc_w = np.array([LOCALITIES[l][0] for l in loc_names]); loc_w /= loc_w.sum()
cu_names = list(CUISINES)
cu_w = np.array([CUISINES[c] for c in cu_names]); cu_w /= cu_w.sum()

rows = []
for i in range(N):
    loc = rng.choice(loc_names, p=loc_w)
    n_cu = rng.choice([1, 2, 3], p=[0.35, 0.45, 0.20])
    cus = list(rng.choice(cu_names, size=n_cu, replace=False, p=cu_w))
    price_mult = LOCALITIES[loc][1]
    cost = int(np.clip(rng.lognormal(np.log(450), 0.55) * price_mult, 100, 4000) // 50 * 50)
    rating = float(np.clip(rng.normal(3.8, 0.4), 2.5, 4.9)) if rng.random() > 0.12 else None
    votes = int(rng.lognormal(4.2, 1.2) * LOCALITIES[loc][0]) if rating else int(rng.integers(0, 15))
    name = f"{rng.choice(ADJ)} {rng.choice(NOUN)}"
    # deliberately messy formats so the cleaning code is exercised
    cost_out = rng.choice([str(cost), f"{cost:,}", f"Rs. {cost:,} for two"], p=[0.6, 0.25, 0.15])
    rating_out = (f"{rating:.1f}" if rating is not None else rng.choice(["NEW", "-", ""]))
    rows.append({
        "name": name, "locality": loc if rng.random() > 0.01 else "",
        "city": "Pune", "cuisines": ", ".join(cus), "cost_for_two": cost_out,
        "rating": rating_out, "votes": votes,
        "online_order": rng.choice(["Yes", "No"], p=[0.7, 0.3]),
        "SYNTHETIC_DATA": "yes - made up, for pipeline testing only",
    })

df = pd.DataFrame(rows)
dups = df.sample(frac=0.03, random_state=1)           # add ~3% exact duplicates
df = pd.concat([df, dups]).sample(frac=1, random_state=2).reset_index(drop=True)
out = ROOT / "data" / "sample" / "sample_pune_restaurants_SYNTHETIC.csv"
df.to_csv(out, index=False)
print(f"Wrote {len(df)} SYNTHETIC rows -> {out}")
