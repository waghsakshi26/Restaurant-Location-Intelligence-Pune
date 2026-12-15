"""
STEP 2 - BUSINESS METRICS (Python / pandas)

Builds the three tables the rest of the project uses:
  area_summary.csv          - one row per locality (competition, rating, price, demand)
  cuisine_summary.csv       - one row per cuisine  (how crowded / how well rated)
  area_cuisine_metrics.csv  - one row per locality x cuisine, with the OPPORTUNITY SCORE
  top_opportunities.csv     - the best combinations

OPPORTUNITY SCORE (0-100) = how attractive is it to open a <cuisine> place in <locality>?
  50%  Demand intensity  = total votes / number of restaurants   (lots of interest, few players)
  30%  Quality gap       = 5 - average rating                    (existing players are weak)
  20%  Low competition   = fewer restaurants is better
Each part is converted to a percentile rank (0-1) so different units can be combined fairly.
Only combinations with >= MIN_RESTAURANTS_PER_COMBO restaurants, for cuisines with >= MIN_CITY_RESTAURANTS_PER_CUISINE
restaurants citywide, are scored. This avoids "winners" that are just one popular outlet or a niche menu tag.
"""
import numpy as np
import pandas as pd
import config


def main():
    args = config.parse_args("Step 2: build area / cuisine metrics and the opportunity score")
    paths = config.get_paths(args.sample)
    config.sample_banner(args.sample)

    master = pd.read_csv(paths["processed"] / "restaurants_master.csv")
    ex = pd.read_csv(paths["processed"] / "restaurant_cuisines.csv")

    # ---- Area summary --------------------------------------------------------------
    area = (master.groupby("locality")
            .agg(restaurants=("restaurant_id", "nunique"),
                 avg_rating=("rating", "mean"),
                 avg_cost_for_two=("cost_for_two", "mean"),
                 median_cost_for_two=("cost_for_two", "median"),
                 total_votes=("votes", "sum"),
                 pct_online_delivery=("online_delivery", lambda s: (s == "Yes").mean() * 100))
            .reset_index())
    area["votes_per_restaurant"] = area["total_votes"] / area["restaurants"]
    area = area.sort_values("restaurants", ascending=False).round(2)

    # ---- Cuisine summary -----------------------------------------------------------
    cuisine = (ex.groupby("cuisine")
               .agg(restaurants=("restaurant_id", "nunique"),
                    avg_rating=("rating", "mean"),
                    avg_cost_for_two=("cost_for_two", "mean"),
                    total_votes=("votes", "sum"))
               .reset_index())
    cuisine["votes_per_restaurant"] = cuisine["total_votes"] / cuisine["restaurants"]
    cuisine = cuisine.sort_values("restaurants", ascending=False).round(2)

    # ---- Area x cuisine + opportunity score ----------------------------------------
    ac = (ex.groupby(["locality", "cuisine"])
          .agg(restaurants=("restaurant_id", "nunique"),
               avg_rating=("rating", "mean"),
               total_votes=("votes", "sum"),
               avg_cost=("cost_for_two", "mean"))
          .reset_index())
    ac["demand_per_restaurant"] = ac["total_votes"] / ac["restaurants"]
    city_size = ac.groupby("cuisine")["restaurants"].transform("sum")      # restaurants serving this cuisine citywide
    ac["eligible"] = ((ac["restaurants"] >= config.MIN_RESTAURANTS_PER_COMBO)
                      & (city_size >= config.MIN_CITY_RESTAURANTS_PER_CUISINE)).astype(int)

    el = ac["eligible"] == 1
    rating_filled = ac["avg_rating"].fillna(ac.loc[el, "avg_rating"].median())
    ac["demand_rank"] = np.nan
    ac["gap_rank"] = np.nan
    ac["lowcomp_rank"] = np.nan
    ac.loc[el, "demand_rank"] = ac.loc[el, "demand_per_restaurant"].rank(pct=True)
    ac.loc[el, "gap_rank"] = (5 - rating_filled[el]).rank(pct=True)
    ac.loc[el, "lowcomp_rank"] = (-ac.loc[el, "restaurants"]).rank(pct=True)
    ac["opportunity_score"] = 100 * (config.W_DEMAND * ac["demand_rank"]
                                     + config.W_GAP * ac["gap_rank"]
                                     + config.W_LOWCOMP * ac["lowcomp_rank"])
    ac = ac.round(2).sort_values(["eligible", "opportunity_score"], ascending=[False, False])

    top = (ac[ac["eligible"] == 1].head(config.TOP_N_OPPORTUNITIES)
           [["locality", "cuisine", "restaurants", "avg_rating", "total_votes",
             "demand_per_restaurant", "avg_cost", "opportunity_score"]])

    area.to_csv(paths["processed"] / "area_summary.csv", index=False)
    cuisine.to_csv(paths["processed"] / "cuisine_summary.csv", index=False)
    ac.to_csv(paths["processed"] / "area_cuisine_metrics.csv", index=False)
    top.to_csv(paths["outputs"] / "top_opportunities.csv", index=False)

    print(f"Localities: {len(area)} | Cuisines: {len(cuisine)} | "
          f"Area-cuisine combos: {len(ac)} ({int(ac['eligible'].sum())} eligible for scoring)")
    print("\nTop opportunities:")
    print(top.head(10).to_string(index=False))


if __name__ == "__main__":
    main()
