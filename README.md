# Restaurant Location Intelligence: Pune

**Data-driven location, cuisine and profitability analysis using Python, SQL, Excel and Power BI.**

> **Business problem:** An investor wants to open a restaurant or cloud kitchen in Pune.
> Which locality and cuisine offer the best opportunity, and would the outlet be profitable?

## Tools and what each does
| Tool | Role in this project |
|------|----------------------|
| **Python** (pandas, matplotlib) | Clean the raw data, engineer features, build the opportunity score, make charts |
| **SQL** (SQLite; standard SQL) | Competition analysis, ranking with window functions, cuisine "white-space" gap analysis |
| **Excel** (openpyxl-built model) | Scenario-based financial model: monthly P&L, break-even, sensitivity grid, live COUNTIFS/AVERAGEIFS area summary |
| **Power BI** | 3-page interactive dashboard: market overview, opportunity finder, financial view |

## Questions answered
1. How crowded is each Pune locality, and how much customer interest does each restaurant get?
2. Which cuisines are saturated, and which are under-served in each area?
3. Which locality + cuisine combinations have the highest opportunity?
4. For the best opportunity, what are the monthly profit, break-even point and payback period under Worst / Base / Best scenarios?

## Project structure
```
Restaurant-Location-Intelligence-Pune/
├── data/
│   ├── raw/                 <- put the real Kaggle CSV here (not committed)
│   ├── sample/              <- SYNTHETIC test file (pipeline testing only)
│   └── processed/           <- cleaned tables created by the pipeline
├── src/
│   ├── config.py            <- paths, thresholds, score weights, column overrides
│   ├── 01_clean_data.py     <- Python: cleaning + feature engineering
│   ├── 02_build_metrics.py  <- Python: area / cuisine metrics + opportunity score
│   ├── 03_run_sql_analysis.py <- loads SQLite, runs sql/analysis.sql
│   ├── 04_build_excel_model.py <- builds the Excel financial model
│   ├── 05_make_charts.py    <- README charts
│   └── make_sample_data.py  <- generates the synthetic sample file
├── sql/                     <- schema.sql, analysis.sql (8 documented queries)
├── excel/                   <- Pune_Restaurant_Financial_Model.xlsx (generated)
├── powerbi/                 <- POWERBI_GUIDE.md + your .pbix
├── outputs/                 <- data_quality_report.txt, top_opportunities.csv, sql_results/
├── docs/                    <- charts, screenshots, INTERVIEW_QA.md
├── run_all.py
└── requirements.txt
```

## How to run
```bash
# 1. Install
pip install -r requirements.txt

# 2. Download the Pune/Zomato CSV from Kaggle and place it in data/raw/   (see data/raw/README.md)

# 3. Run the whole pipeline
python run_all.py

# Optional: test the pipeline on SYNTHETIC data first (results are NOT real)
python run_all.py --sample
```
Then open `excel/Pune_Restaurant_Financial_Model.xlsx` in Excel, press **Ctrl+S** once, and follow
`powerbi/POWERBI_GUIDE.md` to build the dashboard.

## Methodology

### Data cleaning (Python)
- Map the dataset's columns (`rest_name`, `loc`, `cuisine`, `cost`, `dine_rating`/`delivery_rating`, `dine_reviews`/`delivery_reviews`)
- Parse messy text (`"Rs. 4,300"` -> 4300, `"(707 Reviews)"` -> 707); average dine-in and delivery ratings; add dine-in and delivery reviews together as the demand signal ("votes")
- Collapse hidden line breaks in restaurant names; take the **area** from locality text like `"The Westin, Mundhwa"` (last part); merge spelling variants (Hinjewadi/Hinjawadi, Kondhwa/Kondhawa, Yerwada/Yerawada)
- Remove 503 duplicate listings (same Zomato link); keep different outlets of the same chain because they are real competitors
- Drop places outside Pune city (Lonavala, Khandala, Lavasa) and localities with fewer than 10 outlets
- Split multi-cuisine restaurants so each counts in every cuisine it serves
- Create `price_band` from cost for two: Budget (<= Rs 300), Mid (<= 600), Premium (<= 1,200), Fine Dining (> 1,200) - chosen from this data (median Rs 400, 90th percentile Rs 1,300)
- Every cleaning step and its row counts are logged to `outputs/data_quality_report.txt`

### Opportunity score (0-100) for each locality x cuisine
| Component | Weight | Meaning |
|-----------|--------|---------|
| Demand intensity | 50% | votes / number of restaurants |
| Quality gap | 30% | 5 - average rating (weak incumbents = room for a better entrant) |
| Low competition | 20% | fewer restaurants is better |

Each component is converted to a percentile rank (0-1) so different units can be combined.
Only combinations with at least 5 restaurants, for cuisines with at least 40 restaurants citywide, are scored (so one popular outlet or a niche menu tag cannot win). Weights and thresholds are in `src/config.py`.

### SQL analysis
Eight documented queries (`sql/analysis.sql`) using `GROUP BY`/`HAVING`, window functions
(`RANK() OVER (PARTITION BY ...)`, `SUM(COUNT(*)) OVER`), CTEs, `CROSS JOIN` + `LEFT JOIN` gap analysis,
scalar subqueries and `CASE` ordering.

### Excel financial model
Worst / Base / Best scenarios chosen from a dropdown; monthly P&L, break-even orders/day, margin of safety,
a profit sensitivity grid (orders/day x order value), a scenario comparison chart, and a live area summary built
with `COUNTIFS`, `AVERAGEIFS`, `SUMIFS`, `RANK`. Standard colour code: blue inputs, black formulas, green cross-sheet links.

## Key findings
Dataset: Zomato Pune listings, 5,433 raw rows -> **4,774 outlets in 74 localities** after cleaning (4,213 with a rating; median cost for two Rs 400; average rating 3.69).

1. **Crowded is not the same as high demand.** The most crowded areas are Kothrud (254 outlets), Viman Nagar (243), Hinjawadi (229), Wakad (219) and Baner (212). But among localities with 30+ outlets, customer interest per outlet is highest in Magarpatta (about 3,060 reviews per outlet), FC Road (about 2,680) and Senapati Bapat Road (about 2,410), compared with about 1,680 in Kothrud.
2. **Cuisine landscape.** North Indian (1,797 outlets), Fast Food (1,351) and Chinese (1,258) dominate. Among cuisines with 100+ outlets the lowest average ratings are Sandwich (3.51), Cafe (3.58) and Bakery (3.60), which are the places where a better-run entrant has room to stand out.
3. **Quality rises with price.** Average rating: Budget 3.65, Mid 3.66, Premium 3.78, Fine Dining 3.84.
4. **Top locality + cuisine opportunities** (score out of 100): Karve Nagar - Rolls (92.1; 6 outlets, average rating 3.17), Model Colony - Fast Food (90.1), Viman Nagar - Kebab (90.0), Viman Nagar - Healthy Food (89.2), Aundh - Finger Food (89.2). The pattern is a small group of weakly rated outlets that still attract a lot of customer interest.
5. **Financial view (illustrative assumptions) for a Rolls kitchen in Karve Nagar:** Base case monthly net profit about Rs 49,500 (10% margin), payback about 12 months, break-even about 33 orders/day against 45 planned (26% margin of safety). Worst case loses about Rs 75,700 a month; best case earns about Rs 2.5 lakh a month with payback in about 2 months.

These are screening results to be validated on the ground (footfall, rent, competitors' menus), not proof that an outlet will succeed.

<!-- Add dashboard screenshots from docs/screenshots/ and the charts from docs/charts/ here -->

## Assumptions and limitations
- **Votes are a proxy for demand** (dine-in + delivery review counts), not real sales. Older listings accumulate more reviews.
- The data is a **snapshot** of Zomato listings. The CSV inside the Kaggle download carries a June 2020 file date, so ratings and reviews likely reflect that time (check the collection date on the Kaggle page). Restaurants that opened or closed since then are not reflected.
- `cost` is read as Zomato's cost for two; "Cafe", "Beverages", "Finger Food" etc. are Zomato menu tags, not strict cuisines.
- 604 listings have no rating (new outlets); they are kept but excluded from rating averages.
- **Financial inputs are illustrative estimates**, not figures from the dataset. Replace them with real rent, salary and commission data.
- The model ignores GST, depreciation, tax, loan interest, ramp-up time and seasonality.
- Score weights are a judgement call. Try different weights and see whether the top results change (sensitivity).

## Possible extensions
Latitude/longitude map and competitor-distance analysis, review-sentiment analysis, rent by locality,
and a predictive model of rating from price, cuisine and locality.

## Data source
Kaggle: "Pune restaurants - Zomato" (notebook "Zomato Pune 2"), file `zomato_outlet_final.csv`. **Add the author name, URL and licence from the Kaggle page here.** The raw CSV is excluded from Git by `.gitignore`; remove that line only if the licence allows redistribution.

## Author
Sakshi Wagh · [GitHub](https://github.com/waghsakshi26)
