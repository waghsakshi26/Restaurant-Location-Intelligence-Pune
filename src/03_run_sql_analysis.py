"""
STEP 3 - SQL ANALYSIS (SQLite + pandas)

1. Loads the cleaned CSVs into a SQLite database  (outputs/restaurants.db)
2. Runs every query in sql/analysis.sql
3. Saves each result as outputs/sql_results/<query_name>.csv  (these feed Excel / Power BI / README)

SQLite is used because it needs no installation. The SQL itself is standard, so you can also
load the same CSVs into MySQL / PostgreSQL / SQL Server and run sql/analysis.sql there.
"""
import re
import sqlite3
import pandas as pd
import config


def main():
    args = config.parse_args("Step 3: load data into SQLite and run sql/analysis.sql")
    paths = config.get_paths(args.sample)
    config.sample_banner(args.sample)

    db_path = paths["outputs"] / "restaurants.db"
    if db_path.exists():
        db_path.unlink()
    con = sqlite3.connect(db_path)

    master = pd.read_csv(paths["processed"] / "restaurants_master.csv")
    ex = pd.read_csv(paths["processed"] / "restaurant_cuisines.csv")
    ac = pd.read_csv(paths["processed"] / "area_cuisine_metrics.csv")
    master.to_sql("restaurants", con, index=False)
    ex.to_sql("restaurant_cuisines", con, index=False)
    ac.to_sql("area_cuisine_metrics", con, index=False)
    print(f"Loaded tables -> {db_path.name}: restaurants={len(master):,}, "
          f"restaurant_cuisines={len(ex):,}, area_cuisine_metrics={len(ac):,}")

    sql_text = (paths["sql_dir"] / "analysis.sql").read_text(encoding="utf-8")
    blocks = re.split(r"^-- name:\s*", sql_text, flags=re.MULTILINE)[1:]
    out_dir = paths["outputs"] / "sql_results"
    out_dir.mkdir(exist_ok=True)

    for block in blocks:
        name, _, body = block.partition("\n")
        name = name.strip()
        query = "\n".join(l for l in body.splitlines() if not l.strip().startswith("--")).strip().rstrip(";")
        result = pd.read_sql_query(query, con)
        result.to_csv(out_dir / f"{name}.csv", index=False)
        print(f"\n--- {name}  ({len(result)} rows)")
        print(result.head(5).to_string(index=False))

    con.close()
    print(f"\nSaved {len(blocks)} query results to {out_dir}")


if __name__ == "__main__":
    main()
