# Raw data (not committed to Git)

Put the real restaurant CSV here. The pipeline reads the first `.csv` in this folder.

## Recommended dataset
Search Kaggle for **"Pune restaurants Zomato"** (for example the notebook/dataset by *nagar500*), or use the
**"Zomato India Restaurants"** dataset and let the script filter to Pune.

The script auto-detects common column names for: restaurant name, locality/location, cuisines,
cost for two, rating, votes, city, online order/delivery.

## What the dataset needs
| Field | Needed? | Examples of accepted column names |
|-------|---------|-----------------------------------|
| name | yes | name, restaurant_name |
| locality | yes | locality, location, area |
| cuisines | yes | cuisines, cuisine |
| cost for two | recommended | cost_for_two, approx_cost(for two people), Average Cost for two |
| rating | recommended | rating, rate, Aggregate rating |
| votes | strongly recommended | votes, rating_count |
| city | optional | city (used to keep only Pune) |

`votes` is the demand signal in the opportunity score. If your file has no votes column,
choose a dataset that does.

If a column is not detected, add it to `COLUMN_OVERRIDES` in `src/config.py`.

## Check the licence
Read the dataset's licence/terms on Kaggle and mention the source and licence in the main README.

## Pre-configured for "Zomato Pune 2" (Kaggle)
`src/config.py` already maps this file's columns: `rest_name` (name), `loc` (locality), `cuisine`, `cost`,
`dine_rating` + `delivery_rating` (averaged into one rating), `dine_reviews` + `delivery_reviews` (added up as votes,
including values written like "1.2K"). Save the file as `data/raw/zomato_outlet_final.csv`.
