"""
Runs the whole pipeline in order:  clean -> metrics -> SQL -> Excel model -> charts

    python run_all.py            # uses the real CSV in data/raw/
    python run_all.py --sample   # uses the SYNTHETIC sample file (just to test that everything runs)
"""
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
steps = ["01_clean_data.py", "02_build_metrics.py", "03_run_sql_analysis.py",
         "04_build_excel_model.py", "05_make_charts.py"]
extra = sys.argv[1:]

for s in steps:
    print(f"\n{'=' * 78}\nRUNNING {s}\n{'=' * 78}")
    code = subprocess.call([sys.executable, str(root / "src" / s), *extra])
    if code != 0:
        sys.exit(f"\nStopped: {s} failed (exit code {code}). Read the message above, fix it, and re-run.")

print("\nAll steps finished.")
if "--sample" not in extra:
    print("Next: run the Excel recalculation note in README (open the .xlsx in Excel and save), "
          "then build the Power BI dashboard (powerbi/POWERBI_GUIDE.md).")
