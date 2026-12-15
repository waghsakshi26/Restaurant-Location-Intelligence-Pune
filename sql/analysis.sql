-- =====================================================================================
-- RESTAURANT LOCATION INTELLIGENCE: PUNE  -  SQL ANALYSIS
-- Each query starts with "-- name:" so the Python runner can execute it and save the
-- result as a CSV in outputs/sql_results/.   Syntax: SQLite (window functions need >= 3.25).
-- =====================================================================================

-- name: 01_area_competition
-- question: How crowded is each locality and how much customer interest does it get per restaurant?
-- skills: GROUP BY, HAVING, aggregate functions, ROUND
SELECT locality,
       COUNT(*)                                   AS restaurants,
       ROUND(AVG(rating), 2)                      AS avg_rating,
       ROUND(AVG(cost_for_two))                   AS avg_cost_for_two,
       SUM(votes)                                 AS total_votes,
       ROUND(1.0 * SUM(votes) / COUNT(*), 1)      AS votes_per_restaurant
FROM restaurants
GROUP BY locality
HAVING COUNT(*) >= 10
ORDER BY votes_per_restaurant DESC;

-- name: 02_cuisine_saturation
-- question: Which cuisines are crowded AND poorly rated (hard to win) vs. rare and well rated?
-- skills: GROUP BY on a derived table, COUNT DISTINCT, HAVING
SELECT cuisine,
       COUNT(DISTINCT restaurant_id)  AS restaurants,
       ROUND(AVG(rating), 2)          AS avg_rating,
       SUM(votes)                     AS total_votes
FROM restaurant_cuisines
GROUP BY cuisine
HAVING COUNT(DISTINCT restaurant_id) >= 20
ORDER BY restaurants DESC;

-- name: 03_top3_cuisines_per_area
-- question: In every locality, which 3 cuisines have the highest opportunity score?
-- skills: window function RANK() OVER (PARTITION BY ...), subquery
SELECT *
FROM (
    SELECT locality, cuisine, restaurants, avg_rating, demand_per_restaurant, opportunity_score,
           RANK() OVER (PARTITION BY locality ORDER BY opportunity_score DESC) AS rnk
    FROM area_cuisine_metrics
    WHERE eligible = 1
) ranked
WHERE rnk <= 3
ORDER BY locality, rnk;

-- name: 04_price_band_mix_by_area
-- question: What share of each locality's restaurants is Budget / Mid / Premium / Fine Dining?
-- skills: aggregate + window function (SUM(COUNT(*)) OVER), percentage of total
SELECT locality,
       price_band,
       COUNT(*) AS restaurants,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY locality), 1) AS pct_of_area
FROM restaurants
WHERE price_band <> 'Unknown'
GROUP BY locality, price_band
ORDER BY locality, restaurants DESC;

-- name: 05_cuisine_gap_analysis
-- question: Which popular citywide cuisines are missing (<= 1 restaurant) from busy localities?
-- skills: CTEs, CROSS JOIN, LEFT JOIN, COALESCE   (the "white space" finder)
WITH city AS (
    SELECT cuisine,
           SUM(total_votes) AS city_votes,
           SUM(restaurants) AS city_restaurants
    FROM area_cuisine_metrics
    GROUP BY cuisine
    HAVING SUM(restaurants) >= 30
),
busy_areas AS (
    SELECT locality
    FROM restaurants
    GROUP BY locality
    HAVING COUNT(*) >= 30
)
SELECT a.locality,
       c.cuisine,
       c.city_restaurants,
       c.city_votes,
       COALESCE(m.restaurants, 0) AS restaurants_in_area
FROM busy_areas a
CROSS JOIN city c
LEFT JOIN area_cuisine_metrics m
       ON m.locality = a.locality AND m.cuisine = c.cuisine
WHERE COALESCE(m.restaurants, 0) <= 1
ORDER BY c.city_votes DESC
LIMIT 50;

-- name: 06_top15_overall_opportunities
-- question: What are the 15 best locality + cuisine combinations overall?
-- skills: filtering, ORDER BY, LIMIT
SELECT locality, cuisine, restaurants, avg_rating, total_votes,
       ROUND(demand_per_restaurant, 1) AS demand_per_restaurant,
       ROUND(avg_cost)                 AS avg_cost,
       opportunity_score
FROM area_cuisine_metrics
WHERE eligible = 1
ORDER BY opportunity_score DESC
LIMIT 15;

-- name: 07_rating_by_price_band
-- question: Do pricier restaurants get better ratings?
-- skills: GROUP BY, custom sort order using CASE
SELECT price_band,
       COUNT(*)              AS restaurants,
       ROUND(AVG(rating), 2) AS avg_rating,
       ROUND(AVG(votes), 1)  AS avg_votes
FROM restaurants
WHERE price_band <> 'Unknown'
GROUP BY price_band
ORDER BY CASE price_band
             WHEN 'Budget' THEN 1 WHEN 'Mid' THEN 2
             WHEN 'Premium' THEN 3 ELSE 4 END;

-- name: 08_underrated_localities
-- question: Which localities are better rated than the city average but have fewer restaurants than average?
-- skills: scalar subqueries, comparison against overall averages
SELECT locality,
       COUNT(*)              AS restaurants,
       ROUND(AVG(rating), 2) AS avg_rating
FROM restaurants
GROUP BY locality
HAVING AVG(rating) > (SELECT AVG(rating) FROM restaurants)
   AND COUNT(*) < (SELECT COUNT(*) * 1.0 / COUNT(DISTINCT locality) FROM restaurants)
ORDER BY avg_rating DESC;
