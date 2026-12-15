-- Table layout used in this project (SQLite syntax; works with small changes in MySQL / PostgreSQL).
-- The Python script 03_run_sql_analysis.py creates these tables automatically from the CSV files.

CREATE TABLE restaurants (            -- one row per restaurant
    restaurant_id    TEXT PRIMARY KEY,
    name             TEXT,
    locality         TEXT,
    cuisines         TEXT,
    cost_for_two     REAL,
    rating           REAL,
    votes            INTEGER,
    online_delivery  TEXT,             -- Yes / No / Unknown
    price_band       TEXT,             -- Budget / Mid / Premium / Fine Dining / Unknown
    primary_cuisine  TEXT,
    n_cuisines       INTEGER
);

CREATE TABLE restaurant_cuisines (    -- one row per restaurant x cuisine
    restaurant_id    TEXT,
    name             TEXT,
    locality         TEXT,
    cuisine          TEXT,
    cost_for_two     REAL,
    price_band       TEXT,
    rating           REAL,
    votes            INTEGER
);

CREATE TABLE area_cuisine_metrics (   -- one row per locality x cuisine (built in Python, step 2)
    locality               TEXT,
    cuisine                TEXT,
    restaurants            INTEGER,
    avg_rating             REAL,
    total_votes            INTEGER,
    avg_cost               REAL,
    demand_per_restaurant  REAL,
    eligible               INTEGER,    -- 1 if enough restaurants to score
    opportunity_score      REAL
);
