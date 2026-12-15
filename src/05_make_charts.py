"""
STEP 5 - CHARTS (matplotlib)

Creates PNG charts in docs/charts/ for the README and for your portfolio.
  01_top_localities_by_restaurants.png   02_price_vs_rating_by_locality.png
  03_top_cuisines.png                    04_top_opportunities.png
  05_price_band_mix.png
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import config

NAVY, ORANGE = "#1F3864", "#E07B39"
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False})


def save(fig, path):
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print("saved", path.name)


def main():
    args = config.parse_args("Step 5: make charts for the README")
    paths = config.get_paths(args.sample)
    config.sample_banner(args.sample)
    tag = " (SYNTHETIC SAMPLE DATA)" if args.sample else ""

    area = pd.read_csv(paths["processed"] / "area_summary.csv")
    cuisine = pd.read_csv(paths["processed"] / "cuisine_summary.csv")
    master = pd.read_csv(paths["processed"] / "restaurants_master.csv")
    top = pd.read_csv(paths["outputs"] / "top_opportunities.csv")
    out = paths["charts"]

    # 1. localities by restaurant count
    d = area.nlargest(15, "restaurants").sort_values("restaurants")
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.barh(d["locality"], d["restaurants"], color=NAVY)
    ax.set_xlabel("Number of restaurants"); ax.set_title("Most crowded localities in Pune" + tag)
    save(fig, out / "01_top_localities_by_restaurants.png")

    # 2. price vs rating bubble
    d = area[area["restaurants"] >= 10].dropna(subset=["avg_rating", "avg_cost_for_two"])
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.scatter(d["avg_cost_for_two"], d["avg_rating"], s=d["restaurants"] * 1.2, alpha=0.55, color=ORANGE, edgecolor="white")
    for _, r in d.nlargest(8, "restaurants").iterrows():
        ax.annotate(r["locality"], (r["avg_cost_for_two"], r["avg_rating"]), fontsize=8, xytext=(4, 4), textcoords="offset points")
    ax.set_xlabel("Average cost for two (Rs)"); ax.set_ylabel("Average rating")
    ax.set_title("Price vs rating by locality (bubble = no. of restaurants)" + tag, fontsize=10)
    save(fig, out / "02_price_vs_rating_by_locality.png")

    # 3. cuisines
    d = cuisine.nlargest(12, "restaurants").sort_values("restaurants")
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(d["cuisine"], d["restaurants"], color=NAVY)
    ax.set_xlabel("Restaurants serving the cuisine"); ax.set_title("Most common cuisines in Pune" + tag)
    save(fig, out / "03_top_cuisines.png")

    # 4. top opportunities
    d = top.head(10).copy()
    d["label"] = d["locality"] + " - " + d["cuisine"]
    d = d.sort_values("opportunity_score")
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(d["label"], d["opportunity_score"], color=ORANGE)
    ax.set_xlabel("Opportunity score (0-100)"); ax.set_title("Top 10 locality + cuisine opportunities" + tag)
    save(fig, out / "04_top_opportunities.png")

    # 5. price band mix
    order = ["Budget", "Mid", "Premium", "Fine Dining"]
    d = master["price_band"].value_counts().reindex(order).dropna()
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(d.index, d.values, color=NAVY)
    ax.set_ylabel("Restaurants"); ax.set_title("Price band mix" + tag)
    save(fig, out / "05_price_band_mix.png")


if __name__ == "__main__":
    main()
