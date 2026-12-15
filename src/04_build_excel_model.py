"""
STEP 4 - EXCEL MODEL (openpyxl)

Builds excel/Pune_Restaurant_Financial_Model.xlsx - a working financial model for the best opportunity
found by the pipeline. Everything that can be a formula IS a formula, so you can change an assumption
and watch profit, break-even and payback update.

Sheets
  README            how to use + colour legend
  Assumptions       all inputs for Worst / Base / Best scenarios + scenario selector (dropdown)
  Monthly_PnL       monthly profit & loss for the selected scenario
  Break_Even        break-even orders/day, margin of safety, sensitivity grid (orders x order value)
  Scenarios         the three scenarios side by side + chart
  Area_Analysis     COUNTIFS / AVERAGEIFS / SUMIFS formulas over the Data sheet (live market summary)
  Top_Opportunities top opportunity combinations from the Python/SQL pipeline + chart
  Data              cleaned restaurant-level data (source for Area_Analysis)

Colour code (standard financial-model convention):
  blue text = hard-coded input | black = formula | green = link to another sheet | yellow fill = key input
"""
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
import config

FONT = "Arial"
NAVY = "1F3864"
BLUE = Font(name=FONT, size=10, color="0000FF")
BLACK = Font(name=FONT, size=10, color="000000")
GREEN = Font(name=FONT, size=10, color="008000")
BOLD = Font(name=FONT, size=10, bold=True)
HDR = Font(name=FONT, size=10, bold=True, color="FFFFFF")
TITLE = Font(name=FONT, size=14, bold=True, color=NAVY)
NOTE = Font(name=FONT, size=9, italic=True, color="595959")
HDR_FILL = PatternFill("solid", fgColor=NAVY)
YELLOW = PatternFill("solid", fgColor="FFFF00")
GREY = PatternFill("solid", fgColor="F2F2F2")
THIN = Side(style="thin", color="BFBFBF")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

INR = '"₹"#,##0;("₹"#,##0);"-"'
PCT = '0.0%;(0.0%);"-"'
NUM = '#,##0;(#,##0);"-"'
DEC = '0.0'

# Assumption rows (Assumptions sheet)
R = dict(ORD=8, AOV=9, FC=10, COM=11, PKG=12, RENT=13, STAFF=14, UTIL=15, MKT=16, OTH=17, DAYS=18, INV=19)


def put(ws, ref, value, font=BLACK, fmt=None, fill=None, bold=False, align=None, border=True):
    c = ws[ref]
    c.value = value
    c.font = Font(name=font.name, size=font.size, color=font.color, bold=bold or font.bold, italic=font.italic)
    if fmt:
        c.number_format = fmt
    if fill:
        c.fill = fill
    if align:
        c.alignment = align
    if border:
        c.border = BOX
    return c


def header(ws, row, labels, start_col=1):
    for i, text in enumerate(labels):
        c = ws.cell(row=row, column=start_col + i, value=text)
        c.font, c.fill, c.border = HDR, HDR_FILL, BOX
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def title(ws, text, sub=None):
    ws["A1"].value = text
    ws["A1"].font = TITLE
    if sub:
        ws["A2"].value = sub
        ws["A2"].font = NOTE
    ws.sheet_view.showGridLines = False


def widths(ws, mapping):
    for col, w in mapping.items():
        ws.column_dimensions[col].width = w


def style_chart(ch, title_text, x_title=None, y_title=None):
    ch.title = title_text
    ch.title.overlay = False
    ch.roundedCorners = False
    if ch.legend is not None:
        ch.legend.overlay = False
    ch.x_axis.delete = False
    ch.y_axis.delete = False
    if x_title:
        ch.x_axis.title = x_title
        ch.x_axis.title.overlay = False
    if y_title:
        ch.y_axis.title = y_title
        ch.y_axis.title.overlay = False


def main():
    args = config.parse_args("Step 4: build the Excel financial model")
    paths = config.get_paths(args.sample)
    config.sample_banner(args.sample)

    master = pd.read_csv(paths["processed"] / "restaurants_master.csv")
    area = pd.read_csv(paths["processed"] / "area_summary.csv")
    top = pd.read_csv(paths["outputs"] / "top_opportunities.csv")
    n = len(master)
    last = n + 1  # last data row on the Data sheet

    wb = Workbook()

    # ============================ README ============================
    ws = wb.active
    ws.title = "README"
    title(ws, "Restaurant Location Intelligence: Pune - Financial Model")
    lines = [
        ("What is this?", "A scenario-based profit model for opening a restaurant / cloud kitchen in the best-scoring "
                          "locality + cuisine found by the Python + SQL analysis."),
        ("How to use", "1) Pick Worst / Base / Best in Assumptions!B3.  2) Change blue input cells.  "
                       "3) Read results in Monthly_PnL, Break_Even and Scenarios."),
        ("Colour code", "Blue text = input you can change | Black = formula | Green = link to another sheet | "
                        "Yellow fill = key input."),
        ("IMPORTANT", "Costs, order volumes and order values on the Assumptions sheet are ILLUSTRATIVE ESTIMATES set by "
                      "the analyst. They are NOT taken from the Zomato dataset. Replace them with your own research "
                      "(local rent listings, supplier quotes, delivery-app commission rates) before drawing conclusions."),
        ("Market data", "Area_Analysis recalculates live from the Data sheet (cleaned Zomato data). "
                        "Top_Opportunities is a snapshot of outputs/top_opportunities.csv from the Python/SQL steps."),
        ("Goal Seek", "Data > What-If Analysis > Goal Seek: Set cell Monthly_PnL!B17 to 0 by changing the Base orders/day "
                      "(Assumptions!C8) with scenario 'Base' selected. The answer should match Break_Even!B7."),
        ("Simplifications", "Revenue is treated as net of GST; no depreciation, tax, loan interest or owner's salary; "
                            "constant demand each month (no ramp-up period)."),
    ]
    for i, (k, v) in enumerate(lines, start=3):
        put(ws, f"A{i}", k, BOLD, fill=GREY, align=Alignment(vertical="top"))
        put(ws, f"B{i}", v, BLACK, align=Alignment(wrap_text=True, vertical="top"))
        ws.row_dimensions[i].height = 48
    widths(ws, {"A": 18, "B": 110})

    # ============================ ASSUMPTIONS ============================
    wa = wb.create_sheet("Assumptions")
    title(wa, "Assumptions", "Blue = input. Illustrative estimates - replace with your own research. All amounts in Rs.")
    best_loc = str(top.iloc[0]["locality"]) if len(top) else "n/a"
    best_cui = str(top.iloc[0]["cuisine"]) if len(top) else "n/a"
    AOV_NOTE = "Typical basket for the target price band."
    if len(top) and pd.notna(top.iloc[0]["avg_cost"]):
        AOV_NOTE = (f"Data hint: avg cost for two for {best_cui} in {best_loc} is about Rs {top.iloc[0]['avg_cost']:.0f} "
                    f"(Zomato data). Base case is set close to it.")
    put(wa, "A3", "Selected scenario", BOLD, fill=GREY)
    put(wa, "B3", "Base", BLUE, fill=YELLOW)
    dv = DataValidation(type="list", formula1='"Worst,Base,Best"', allow_blank=False)
    wa.add_data_validation(dv)
    dv.add("B3")
    put(wa, "A4", "Target locality", BOLD, fill=GREY)
    put(wa, "B4", best_loc, BLUE, fill=YELLOW)
    put(wa, "C4", "<- top-ranked area from the pipeline (Top_Opportunities). Change rent below to match this area.", NOTE, border=False)
    put(wa, "A5", "Target cuisine", BOLD, fill=GREY)
    put(wa, "B5", best_cui, BLUE, fill=YELLOW)

    header(wa, 7, ["Driver", "Worst", "Base", "Best", "Active", "Unit", "Note"])
    rows = [
        ("ORD", "Orders per day", 25, 45, 70, NUM, "orders/day", "Dine-in + delivery orders. Biggest driver of profit - test it hardest."),
        ("AOV", "Average order value", 300, 360, 420, INR, "Rs/order", AOV_NOTE),
        ("FC", "Food cost", 0.38, 0.35, 0.32, PCT, "% of revenue", "Ingredients as % of revenue; 30-38% is common for restaurants."),
        ("COM", "Delivery-app commission", 0.25, 0.22, 0.20, PCT, "% of revenue", "Check current Swiggy/Zomato rates for your category."),
        ("PKG", "Packaging & delivery cost", 0.04, 0.04, 0.04, PCT, "% of revenue", "Boxes, bags, cutlery, delivery subsidies."),
        ("RENT", "Rent", 40000, 35000, 32000, INR, "Rs/month", "Use real listings for the target locality."),
        ("STAFF", "Staff salaries", 65000, 65000, 65000, INR, "Rs/month", "Cook, helper, packer, part-time manager."),
        ("UTIL", "Utilities (power, gas, water)", 12000, 12000, 12000, INR, "Rs/month", ""),
        ("MKT", "Marketing", 20000, 20000, 20000, INR, "Rs/month", "App promotions, ads, offers."),
        ("OTH", "Other fixed costs", 8000, 8000, 8000, INR, "Rs/month", "Licences, software, maintenance, insurance."),
        ("DAYS", "Working days per month", 28, 30, 30, NUM, "days", ""),
        ("INV", "Initial investment", 700000, 600000, 550000, INR, "Rs one-time", "Kitchen equipment, FSSAI/licences, deposit, branding."),
    ]
    for key, label, w, b, be, fmt, unit, note in rows:
        r = R[key]
        put(wa, f"A{r}", label, BLACK)
        for col, val in zip("BCD", (w, b, be)):
            put(wa, f"{col}{r}", val, BLUE, fmt)
        put(wa, f"E{r}", f"=INDEX(B{r}:D{r},MATCH($B$3,$B$7:$D$7,0))", BLACK, fmt, fill=GREY)
        put(wa, f"F{r}", unit, BLACK)
        put(wa, f"G{r}", note, NOTE)
    widths(wa, {"A": 32, "B": 16, "C": 16, "D": 16, "E": 16, "F": 14, "G": 70})
    wa.freeze_panes = "B8"

    A = lambda key: f"Assumptions!$E${R[key]}"   # active-scenario reference

    # ============================ MONTHLY P&L ============================
    wp = wb.create_sheet("Monthly_PnL")
    title(wp, "Monthly Profit & Loss (selected scenario)", "Scenario is chosen in Assumptions!B3. All cells are formulas.")
    put(wp, "A3", "Scenario", BOLD, fill=GREY)
    put(wp, "B3", "=Assumptions!B3", GREEN)
    pnl = [
        (4, "Orders per month", f"={A('ORD')}*{A('DAYS')}", NUM, BLACK),
        (5, "Revenue", f"=B4*{A('AOV')}", INR, BLACK),
        (6, "Food cost", f"=B5*{A('FC')}", INR, BLACK),
        (7, "Platform commission", f"=B5*{A('COM')}", INR, BLACK),
        (8, "Packaging & delivery", f"=B5*{A('PKG')}", INR, BLACK),
        (9, "Gross profit", "=B5-B6-B7-B8", INR, BLACK),
        (10, "Gross margin %", "=IFERROR(B9/B5,0)", PCT, BLACK),
        (11, "Rent", f"={A('RENT')}", INR, GREEN),
        (12, "Staff salaries", f"={A('STAFF')}", INR, GREEN),
        (13, "Utilities", f"={A('UTIL')}", INR, GREEN),
        (14, "Marketing", f"={A('MKT')}", INR, GREEN),
        (15, "Other fixed costs", f"={A('OTH')}", INR, GREEN),
        (16, "Total fixed costs", "=SUM(B11:B15)", INR, BLACK),
        (17, "Net profit (monthly)", "=B9-B16", INR, BLACK),
        (18, "Net margin %", "=IFERROR(B17/B5,0)", PCT, BLACK),
        (19, "Initial investment", f"={A('INV')}", INR, GREEN),
        (20, "Payback period (months)", '=IF(B17>0,B19/B17,"Not profitable")', DEC, BLACK),
        (21, "Annual net profit", "=B17*12", INR, BLACK),
        (22, "Annual ROI on investment", "=IFERROR(B21/B19,0)", PCT, BLACK),
    ]
    bold_rows = {5, 9, 16, 17, 20}
    for r, label, f, fmt, font in pnl:
        put(wp, f"A{r}", label, BLACK, bold=r in bold_rows)
        put(wp, f"B{r}", f, font, fmt, bold=r in bold_rows)
    widths(wp, {"A": 32, "B": 20})
    wp.conditional_formatting.add("B17", CellIsRule(operator="lessThan", formula=["0"], font=Font(name=FONT, color="C00000", bold=True)))

    # ============================ BREAK EVEN ============================
    wbk = wb.create_sheet("Break_Even")
    title(wbk, "Break-even analysis (selected scenario)", "Break-even = the orders needed so that contribution covers fixed costs.")
    be = [
        (4, "Contribution per order (Rs)", f"={A('AOV')}*(1-{A('FC')}-{A('COM')}-{A('PKG')})", INR, BLACK),
        (5, "Fixed costs per month", "=Monthly_PnL!B16", INR, GREEN),
        (6, "Break-even orders per month", '=IF(B4>0,B5/B4,"n/a")', NUM, BLACK),
        (7, "Break-even orders per day", f'=IF(ISNUMBER(B6),B6/{A("DAYS")},"n/a")', DEC, BLACK),
        (8, "Planned orders per day", f"={A('ORD')}", NUM, GREEN),
        (9, "Margin of safety %", '=IF(ISNUMBER(B7),(B8-B7)/B8,"n/a")', PCT, BLACK),
        (10, "Break-even revenue per month", f'=IF(ISNUMBER(B6),B6*{A("AOV")},"n/a")', INR, BLACK),
    ]
    for r, label, f, fmt, font in be:
        put(wbk, f"A{r}", label, BLACK, bold=r in (7, 9))
        put(wbk, f"B{r}", f, font, fmt, bold=r in (7, 9))
    put(wbk, "A11", "Margin of safety = how far orders can fall before the business starts losing money.", NOTE, border=False)

    put(wbk, "A13", "Sensitivity: monthly net profit (Rs) - orders per day (rows) vs average order value (columns)", BOLD, border=False)
    header(wbk, 14, ["Orders/day  \\  Order value (Rs)"])
    aovs = [350, 400, 450, 500, 550]
    orders = [20, 30, 40, 50, 60, 70, 80]
    for j, a in enumerate(aovs):
        put(wbk, f"{get_column_letter(2 + j)}14", a, Font(name=FONT, size=10, bold=True, color="0000FF"), INR, fill=GREY)
    for i, o in enumerate(orders):
        r = 15 + i
        put(wbk, f"A{r}", o, Font(name=FONT, size=10, bold=True, color="0000FF"), NUM, fill=GREY)
        for j in range(len(aovs)):
            col = get_column_letter(2 + j)
            f = (f"=$A{r}*{A('DAYS')}*({col}$14*(1-{A('FC')}-{A('COM')}-{A('PKG')}))-Monthly_PnL!$B$16")
            put(wbk, f"{col}{r}", f, BLACK, INR)
    rng = f"B15:{get_column_letter(1 + len(aovs))}{14 + len(orders)}"
    wbk.conditional_formatting.add(rng, CellIsRule(operator="lessThan", formula=["0"], fill=PatternFill("solid", bgColor="F8CBAD"), font=Font(name=FONT, color="C00000")))
    wbk.conditional_formatting.add(rng, CellIsRule(operator="greaterThanOrEqual", formula=["0"], fill=PatternFill("solid", bgColor="C6EFCE"), font=Font(name=FONT, color="006100")))
    widths(wbk, {"A": 34, "B": 16, "C": 16, "D": 16, "E": 16, "F": 16})

    # ============================ SCENARIOS ============================
    wsn = wb.create_sheet("Scenarios")
    title(wsn, "Scenario comparison", "Worst / Base / Best calculated side by side (independent of the dropdown).")
    header(wsn, 3, ["Metric", "Worst", "Base", "Best"])
    sc_rows = [
        (4, "Orders per month", lambda L: f"=Assumptions!{L}{R['ORD']}*Assumptions!{L}{R['DAYS']}", NUM, BLACK),
        (5, "Revenue", lambda L: f"={L}4*Assumptions!{L}{R['AOV']}", INR, BLACK),
        (6, "Variable costs (food + commission + packaging)", lambda L: f"={L}5*(Assumptions!{L}{R['FC']}+Assumptions!{L}{R['COM']}+Assumptions!{L}{R['PKG']})", INR, BLACK),
        (7, "Gross profit", lambda L: f"={L}5-{L}6", INR, BLACK),
        (8, "Fixed costs", lambda L: f"=SUM(Assumptions!{L}{R['RENT']}:{L}{R['OTH']})", INR, BLACK),
        (9, "Net profit (monthly)", lambda L: f"={L}7-{L}8", INR, BLACK),
        (10, "Net margin %", lambda L: f"=IFERROR({L}9/{L}5,0)", PCT, BLACK),
        (11, "Initial investment", lambda L: f"=Assumptions!{L}{R['INV']}", INR, GREEN),
        (12, "Payback period (months)", lambda L: f'=IF({L}9>0,{L}11/{L}9,"Not profitable")', DEC, BLACK),
        (13, "Break-even orders per day", lambda L: (f"=IFERROR({L}8/(Assumptions!{L}{R['AOV']}*(1-Assumptions!{L}{R['FC']}-Assumptions!{L}{R['COM']}-Assumptions!{L}{R['PKG']}))/Assumptions!{L}{R['DAYS']},\"n/a\")"), DEC, BLACK),
    ]
    for r, label, fn, fmt, font in sc_rows:
        put(wsn, f"A{r}", label, BLACK, bold=r in (9, 12))
        for L in "BCD":
            put(wsn, f"{L}{r}", fn(L), font, fmt, bold=r in (9, 12))
    wsn.conditional_formatting.add("B9:D9", CellIsRule(operator="lessThan", formula=["0"], font=Font(name=FONT, color="C00000", bold=True)))
    widths(wsn, {"A": 46, "B": 16, "C": 16, "D": 16})
    ch = BarChart()
    ch.type = "col"
    ch.add_data(Reference(wsn, min_col=2, max_col=4, min_row=9, max_row=9), from_rows=True, titles_from_data=False)
    ch.set_categories(Reference(wsn, min_col=2, max_col=4, min_row=3, max_row=3))
    ch.legend = None
    style_chart(ch, "Monthly net profit by scenario (Rs)", "Scenario", "Rs per month")
    ch.height, ch.width = 8, 14
    wsn.add_chart(ch, "F3")

    # ============================ DATA ============================
    wd = wb.create_sheet("Data")
    cols = ["restaurant_id", "name", "locality", "cuisines", "primary_cuisine", "cost_for_two",
            "price_band", "rating", "votes", "online_delivery"]
    header(wd, 1, cols)
    for i, row in enumerate(master[cols].itertuples(index=False), start=2):
        for j, v in enumerate(row, start=1):
            if pd.isna(v):
                v = None
            c = wd.cell(row=i, column=j, value=v)
            c.font = BLACK
    wd.freeze_panes = "A2"
    widths(wd, {"A": 14, "B": 30, "C": 20, "D": 36, "E": 18, "F": 14, "G": 12, "H": 9, "I": 9, "J": 14})
    wd.auto_filter.ref = f"A1:J{last}"

    # ============================ AREA ANALYSIS ============================
    wl = wb.create_sheet("Area_Analysis")
    title(wl, "Area analysis (live formulas over the Data sheet)",
          "Locality names come from the Python step; every number is a COUNTIFS / AVERAGEIFS / SUMIFS formula.")
    header(wl, 4, ["Locality", "Restaurants", "Avg rating", "Avg cost for two (Rs)", "Total votes",
                   "Votes per restaurant", "Share of all restaurants", "Rank: votes per restaurant"])
    top_areas = area.sort_values("restaurants", ascending=False).head(25)["locality"].tolist()
    r0, r1 = 5, 5 + len(top_areas) - 1
    D = lambda col: f"Data!${col}$2:${col}${last}"
    for i, loc in enumerate(top_areas):
        r = r0 + i
        put(wl, f"A{r}", loc, BLUE)
        put(wl, f"B{r}", f"=COUNTIFS({D('C')},A{r})", BLACK, NUM)
        put(wl, f"C{r}", f'=IFERROR(AVERAGEIFS({D("H")},{D("C")},A{r}),"")', BLACK, "0.00")
        put(wl, f"D{r}", f'=IFERROR(AVERAGEIFS({D("F")},{D("C")},A{r}),"")', BLACK, INR)
        put(wl, f"E{r}", f"=SUMIFS({D('I')},{D('C')},A{r})", BLACK, NUM)
        put(wl, f"F{r}", f"=IFERROR(E{r}/B{r},0)", BLACK, "#,##0.0")
        put(wl, f"G{r}", f"=IFERROR(B{r}/COUNTA({D('A')}),0)", BLACK, PCT)
        put(wl, f"H{r}", f"=RANK(F{r},$F${r0}:$F${r1})", BLACK, "0")
    widths(wl, {"A": 22, "B": 14, "C": 12, "D": 20, "E": 14, "F": 18, "G": 18, "H": 22})
    wl.freeze_panes = "B5"
    ch2 = BarChart()
    ch2.type = "bar"
    ch2.add_data(Reference(wl, min_col=2, min_row=4, max_row=min(r1, r0 + 14)), titles_from_data=True)
    ch2.set_categories(Reference(wl, min_col=1, min_row=r0, max_row=min(r1, r0 + 14)))
    ch2.legend = None
    style_chart(ch2, "Restaurants per locality (top 15)", None, "Restaurants")
    ch2.height, ch2.width = 11, 16
    wl.add_chart(ch2, "J4")

    # ============================ TOP OPPORTUNITIES ============================
    wt = wb.create_sheet("Top_Opportunities")
    title(wt, "Top opportunities (snapshot from Python + SQL pipeline)",
          "Source: outputs/top_opportunities.csv. Static values - re-run the pipeline to refresh. Score is 0-100 (see README methodology).")
    header(wt, 4, ["Locality", "Cuisine", "Restaurants", "Avg rating", "Total votes", "Votes per restaurant",
                   "Avg cost (Rs)", "Opportunity score", "Label"])
    for i, row in enumerate(top.itertuples(index=False), start=5):
        vals = [row.locality, row.cuisine, row.restaurants, row.avg_rating, row.total_votes,
                row.demand_per_restaurant, row.avg_cost, row.opportunity_score]
        fmts = [None, None, NUM, "0.00", NUM, "#,##0.0", INR, "0.0"]
        for j, (v, f) in enumerate(zip(vals, fmts), start=1):
            put(wt, f"{get_column_letter(j)}{i}", None if pd.isna(v) else v, BLUE, f)
        put(wt, f"I{i}", f'=A{i}&" - "&B{i}', BLACK)
    widths(wt, {"A": 20, "B": 18, "C": 13, "D": 11, "E": 12, "F": 19, "G": 14, "H": 18, "I": 34})
    n_top = min(len(top), 10)
    if n_top:
        ch3 = BarChart()
        ch3.type = "bar"
        ch3.add_data(Reference(wt, min_col=8, min_row=4, max_row=4 + n_top), titles_from_data=True)
        ch3.set_categories(Reference(wt, min_col=9, min_row=5, max_row=4 + n_top))
        ch3.legend = None
        style_chart(ch3, "Top 10 opportunity scores", None, "Score (0-100)")
        ch3.x_axis.scaling.orientation = "maxMin"
        ch3.height, ch3.width = 10, 18
        wt.add_chart(ch3, "K4")

    wb.move_sheet("Data", offset=len(wb.sheetnames))   # keep Data as the last tab
    wb.calculation.fullCalcOnLoad = True   # Excel recalculates every formula when the file is opened
    out = paths["excel"] / "Pune_Restaurant_Financial_Model.xlsx"
    wb.save(out)
    print(f"Saved {out}  ({n:,} restaurants on Data sheet). Open it in Excel and press Ctrl+S once so values are saved.")


if __name__ == "__main__":
    main()
