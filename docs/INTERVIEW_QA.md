# Interview Q&A for this project

## 30-second pitch
"I treated it like a consulting problem: where in Pune should someone open a restaurant, and will it make money?
I cleaned Zomato restaurant data in Python, wrote SQL queries including window functions to rank under-served
cuisine and locality combinations, built an Excel model with Worst, Base and Best scenarios and break-even
analysis, and presented it all in a three-page Power BI dashboard."

## Questions to expect (and how to answer)

**1. Why this project?**
Location and menu are the two biggest decisions for a new restaurant, and both can be informed by data.

**2. Where did the data come from and how reliable is it?**
Zomato listings from Kaggle. It is a snapshot, so ratings and votes may be out of date, and it only covers restaurants listed on Zomato.
Say the real limits (and the snapshot date) honestly.

**3. What did you clean?**
Open `outputs/data_quality_report.txt` before the interview and quote the real numbers: duplicates removed, missing values handled,
costs and ratings parsed from text, and cuisines split so one restaurant counts in every cuisine it serves.

**4. Why explode the cuisines column?**
A restaurant serving "North Indian, Chinese" competes in both. Without splitting, competition per cuisine is under-counted.

**5. What does the opportunity score measure and why those weights?**
Attractiveness of a locality and cuisine combination: 50% demand per restaurant (votes / restaurants), 30% quality gap (5 minus average rating), 20% low competition.
The weights are a judgement call, so say that, and say you would test other weights (the code makes this a one-line change in `config.py`).

**6. Votes as demand - is that valid?**
It is a proxy, not real sales. Votes reflect popularity and age of listing too, so older restaurants have more votes. A better source would be order data.

**7. Why a minimum of 3 restaurants per combination?**
One restaurant with a few votes would look like a huge opportunity. A minimum sample size avoids false winners.

**8. Why percentile ranks?**
Votes, ratings and restaurant counts have different units and scales. Percentile ranks put them on a common 0-1 scale and limit the effect of outliers.

**9. Walk me through a SQL query.**
Use query 03: `RANK() OVER (PARTITION BY locality ORDER BY opportunity_score DESC)` gives the rank inside each locality,
and the outer query keeps ranks 1-3. `GROUP BY` alone could not give "top 3 per group".

**10. What is the gap-analysis query (05) doing?**
Builds all locality x cuisine pairs with `CROSS JOIN`, `LEFT JOIN`s the actual counts, and keeps pairs where the area has 0-1 restaurants
even though the cuisine is popular citywide, so it finds "white space".

**11. How did you choose the financial assumptions?**
Be honest: they are illustrative estimates, clearly labelled, and meant to be replaced with real quotes (rent listings, app commission rates).
The value of the model is the structure and the sensitivity analysis, not the exact rupee figures.

**12. What is break-even and how did you compute it?**
Fixed costs divided by contribution per order (order value minus food, commission and packaging), converted to orders per day.
The margin of safety shows how far orders can fall before losses start.

**13. What did Goal Seek do?**
Set net profit to 0 by changing orders per day. It matches the formula-based break-even, which is a good cross-check.

**14. What is in the dashboard and why?**
Page 1 market size, page 2 the opportunity heatmap (the answer), page 3 financial risk. One question per page.

**15. What would you do next?**
Add real order data or footfall, rent by locality, a competitor-distance analysis with latitude/longitude,
and review sentiment analysis.

**16. What was the hardest part?**
Pick one true story (for example the cuisine explosion, parsing messy cost text, or choosing a fair score) and describe the problem, your fix, and the result.

## Before the interview
- Run the project once on your own machine and open every file.
- Memorise your real top-3 findings and one number for each (from `outputs/`).
- Be able to explain every SQL query and every Excel sheet without notes.
