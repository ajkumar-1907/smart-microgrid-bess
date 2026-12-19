"""Build calcs/Microgrid_Design_Calcs.xlsx: 16 sheets, live formulas, inputs in yellow, results in green.
Simulation-derived values (monthly PV, dispatch day, scenario table, sensitivity) are pasted as values from results/*.csv.
"""
import json, numpy as np, pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as L
from .common import ROOT, load_config

Y = PatternFill("solid", fgColor="FFF2CC"); G = PatternFill("solid", fgColor="D9EAD3"); H = PatternFill("solid", fgColor="17375E")
BLUE = Font(color="0000FF"); GREEN = Font(color="00803C"); WHITE = Font(color="FFFFFF", bold=True); BOLD = Font(bold=True)
thin = Side(style="thin", color="BBBBBB"); BOX = Border(left=thin, right=thin, top=thin, bottom=thin)

def hdr(ws, row, labels, col=2):
    for i, t in enumerate(labels):
        c = ws.cell(row, col + i, t); c.fill = H; c.font = WHITE; c.alignment = Alignment(wrap_text=True, vertical="center"); c.border = BOX

def title(ws, text, sub=None):
    ws["B1"] = text; ws["B1"].font = Font(bold=True, size=14, color="17375E")
    if sub: ws["B2"] = sub; ws["B2"].font = Font(italic=True, color="555555")

def put(ws, ref, v, kind=None, fmt=None):
    c = ws[ref]; c.value = v; c.border = BOX
    if kind == "in": c.fill = Y; c.font = BLUE
    elif kind == "res": c.fill = G; c.font = BOLD
    elif kind == "link": c.font = GREEN
    if fmt: c.number_format = fmt
    return c

def widths(ws, w):
    for i, x in enumerate(w, start=1): ws.column_dimensions[L(i)].width = x

def build():
    sysp, tar = load_config()
    res = ROOT / "results"
    summ = json.load(open(res / "summary.json"))
    sc = pd.read_csv(res / "scenario_comparison.csv", index_col=0)
    sens = pd.read_csv(res / "sensitivity.csv"); sw = pd.read_csv(res / "battery_sizing_sweep.csv")
    disp = pd.read_csv(res / "annual_dispatch.csv", parse_dates=["timestamp"], index_col="timestamp")
    wb = Workbook()
    # ---------------------------------------------------------------- README
    ws = wb.active; ws.title = "README"; title(ws, "Smart Microgrid + BESS: design calculations", "Part 3 of the G+2 commercial building series. Prepared by Anuj Kumar (B.Tech EE, DTU). Portfolio design exercise.")
    rows = [("Inputs", "All editable parameters (yellow cells). Sizing sheets recalculate from here."),
            ("Building_Load", "Baseline from Part 1 (non-EV maximum demand) and the Part 2 hourly office profile."),
            ("EV_Load", "Chargers from Part 2, DLM cap per hour."),
            ("PV_Sizing", "Modules, area, DC/AC ratio, quick yield estimate."),
            ("Solar_Generation", "Monthly PV from the 15-minute simulation (values) vs the quick estimate."),
            ("BESS_Sizing", "Backup-driven capacity, usable/delivered energy, backup hours at any SOC."),
            ("PCS_Sizing", "PCS current, kVA, apparent-power check."),
            ("Cable_Schedule", "PCS and PV inverter feeders sized with the Part 1 Havells data."),
            ("Protection", "Breaker, fault-level and interlock checks."),
            ("EMS_Dispatch", "Dispatch of the day with the highest annual peak (values from simulation) with balance checks."),
            ("Tariff", "Time-of-day price table (ASSUMED structure; verify against the current DERC schedule)."),
            ("Economics", "CAPEX, 20-year cash flows, NPV, IRR, payback (live formulas)."),
            ("Sensitivity", "Battery size and price/tariff sensitivities from the optimiser."),
            ("Results", "Headline results and target check."),
            ("References", "Standards, sources, assumptions.")]
    hdr(ws, 4, ["Sheet", "What it contains"])
    for i, (a, b) in enumerate(rows): put(ws, f"B{5+i}", a); put(ws, f"C{5+i}", b)
    put(ws, "B22", "Colour legend", None).font = BOLD
    put(ws, "B23", "Yellow / blue", "in"); put(ws, "C23", "Input: edit")
    put(ws, "B24", "Black"); put(ws, "C24", "Formula")
    put(ws, "B25", "Green text", "link"); put(ws, "C25", "Value linked or pasted from the Python simulation")
    put(ws, "B26", "Green fill", "res"); put(ws, "C26", "Key engineering result")
    ws["B28"] = "Important"; ws["B28"].font = BOLD
    ws["B29"] = "Weather is SYNTHETIC (climate-calibrated Delhi year); tariff and cost inputs are ASSUMED. Replace them before quoting results."
    widths(ws, [2, 22, 100])
    # ---------------------------------------------------------------- Inputs
    ws = wb.create_sheet("Inputs"); title(ws, "Design inputs")
    hdr(ws, 3, ["Parameter", "Value", "Unit", "Basis / note"])
    P = {}
    inputs = [
        ("lt_v", "LT system voltage (L-L)", sysp["network"]["lt_voltage_v"], "V", "Part 1 (433 V is the no-load tap)"),
        ("trafo", "Transformer rating", sysp["network"]["transformer_kva"], "kVA", "Part 1 / Part 2"),
        ("maxload", "Transformer max loading", sysp["network"]["transformer_max_loading"], "-", "Part 1"),
        ("margin", "Future expansion margin", sysp["network"]["future_margin"], "-", "Part 1"),
        ("md_kw", "Building MD, non-EV, after diversity (P)", sysp["building"]["md_kw"], "kW", "Part 1: 166.12 kW x 0.9"),
        ("md_kvar", "Building MD, non-EV, after diversity (Q)", sysp["building"]["md_kvar"], "kVAr", "Part 1: 89.03 kVAr x 0.9"),
        ("ev_conn", "EV connected input", sysp["ev"]["connected_kw"], "kW", "Part 2: 4 x 7.4 kW AC + 2 x 30 kW DC"),
        ("crit", "Critical load", sysp["building"]["critical_load_kw"], "kW", "Blueprint preliminary"),
        ("backup_h", "Required backup", 3.0, "h", "Blueprint target, from full operating SOC"),
        ("module_wp", "Module rating", sysp["pv"]["module_wp"], "Wp", ""),
        ("module_area", "Module area", sysp["pv"]["module_area_m2"], "m²", ""),
        ("pv_target", "PV target size", 75000, "Wp", "Blueprint"),
        ("roof", "Gross rooftop", sysp["pv"]["roof_gross_m2"], "m²", ""),
        ("inv_kw", "Solar inverter", sysp["pv"]["inverter_kw"], "kW", ""),
        ("psh", "Peak sun hours (quick estimate)", 4.5, "h/day", "Replace with simulation"),
        ("pr", "Performance ratio (quick estimate)", 0.80, "-", ""),
        ("bess_kwh", "BESS capacity", sysp["bess"]["capacity_kwh"], "kWh", "Preliminary"),
        ("pcs_kw", "PCS rating", sysp["bess"]["pcs_kw"], "kW", "Preliminary"),
        ("soc_min", "SOC min", sysp["bess"]["soc_min"], "-", ""),
        ("soc_max", "SOC max", sysp["bess"]["soc_max"], "-", ""),
        ("eta_d", "Discharge efficiency (one way)", sysp["bess"]["eta_discharge"], "-", ""),
        ("eta_c", "Charge efficiency (one way)", sysp["bess"]["eta_charge"], "-", ""),
        ("reserve", "EMS backup reserve SOC", sysp["bess"]["reserve_soc"], "-", "EMS never discharges below this while grid is healthy"),
        ("ev_pf", "EV power factor", 0.99, "-", "Part 2"),
        ("temp", "Temperature derating (45 C air)", 0.87, "-", "Part 1 / Havells"),
        ("group", "Grouping factor", 0.71, "-", "Part 1 / Havells"),
        ("vd", "Voltage-drop limit", 0.03, "-", "IS 732 / IEC 60364-5-52"),
    ]
    for i, (k, lab, v, u, n) in enumerate(inputs):
        r = 4 + i; put(ws, f"B{r}", lab); put(ws, f"C{r}", v, "in"); put(ws, f"D{r}", u); put(ws, f"E{r}", n); P[k] = f"Inputs!$C${r}"
    widths(ws, [2, 46, 14, 9, 60])
    # ---------------------------------------------------------------- Building_Load
    ws = wb.create_sheet("Building_Load"); title(ws, "Baseline building demand and transformer headroom (from Parts 1 and 2)")
    hdr(ws, 3, ["Item", "Value", "Unit", "Formula / note"])
    put(ws, "B4", "Building MD, non-EV (P)"); put(ws, "C4", f"={P['md_kw']}", "link", "0.0"); put(ws, "D4", "kW")
    put(ws, "B5", "Building MD, non-EV (Q)"); put(ws, "C5", f"={P['md_kvar']}", "link", "0.0"); put(ws, "D5", "kVAr")
    put(ws, "B6", "Building MD, non-EV (S)"); put(ws, "C6", "=SQRT(C4^2+C5^2)", None, "0.0"); put(ws, "D6", "kVA"); put(ws, "E6", "Part 2 value 169.6 kVA. The 182 kVA in Part 1 includes the 2 x 7.4 kW EV provision that Part 2 replaces.")
    put(ws, "B7", "Design limit on transformer"); put(ws, "C7", f"={P['trafo']}*{P['maxload']}/(1+{P['margin']})", "res", "0.0"); put(ws, "D7", "kVA"); put(ws, "E7", "rating x 0.8 / 1.2")
    put(ws, "B8", "Headroom at design MD"); put(ws, "C8", "=C7-C6", "res", "0.0"); put(ws, "D8", "kVA")
    put(ws, "B9", "Building power factor, uncorrected"); put(ws, "C9", "=C4/C6", None, "0.000")
    hdr(ws, 11, ["Hour", "Office profile (% of MD)", "Building P (kW)", "Building Q (kVAr)", "Building S (kVA)", "% of design limit"])
    prof = [.25,.25,.25,.25,.25,.25,.25,.40,.60,.85,1,1,1,1,1,1,1,.9,.7,.5,.4,.3,.3,.25]
    for h in range(24):
        r = 12 + h; put(ws, f"B{r}", h); put(ws, f"C{r}", prof[h], "in", "0%"); put(ws, f"D{r}", f"=C{r}*$C$4", None, "0.0")
        put(ws, f"E{r}", f"=C{r}*$C$5", None, "0.0"); put(ws, f"F{r}", f"=SQRT(D{r}^2+E{r}^2)", None, "0.0"); put(ws, f"G{r}", f"=F{r}/$C$7", None, "0%")
    ws["B37"] = "The annual dataset (data/building_load.csv) adds weather-driven HVAC, weekends, holidays and noise on top of this peak-day shape."
    widths(ws, [2, 36, 22, 16, 16, 16, 16])
    # ---------------------------------------------------------------- EV_Load
    ws = wb.create_sheet("EV_Load"); title(ws, "EV chargers and hourly DLM cap (Part 2 method)")
    hdr(ws, 3, ["Tag", "Charger", "Qty", "Output kW", "Efficiency", "Input each kW", "Total input kW"])
    put(ws, "B4", "EVC-AC"); put(ws, "C4", "AC wallbox 7.4 kW"); put(ws, "D4", 4, "in"); put(ws, "E4", 7.4, "in"); put(ws, "F4", 0.98, "in"); put(ws, "G4", "=E4/F4", None, "0.00"); put(ws, "H4", "=D4*G4", None, "0.0")
    put(ws, "B5", "EVC-DC"); put(ws, "C5", "DC fast charger 30 kW"); put(ws, "D5", 2, "in"); put(ws, "E5", 30, "in"); put(ws, "F5", 0.94, "in"); put(ws, "G5", "=E5/F5", None, "0.00"); put(ws, "H5", "=D5*G5", None, "0.0")
    put(ws, "B6", "Total"); put(ws, "D6", "=D4+D5"); put(ws, "H6", "=H4+H5", "res", "0.0")
    hdr(ws, 8, ["Hour", "Building P (kW)", "Building Q (kVAr)", "EV allowable (kW)", "EV cap used (kW)"])
    for h in range(24):
        r = 9 + h; put(ws, f"B{r}", h); put(ws, f"C{r}", f"=Building_Load!D{12+h}", "link", "0.0"); put(ws, f"D{r}", f"=Building_Load!E{12+h}", "link", "0.0")
        put(ws, f"E{r}", f"=MAX(0,SQRT(Building_Load!$C$7^2-D{r}^2)-C{r})", None, "0.0")
        put(ws, f"F{r}", f"=MIN($H$6,E{r})", "res", "0.0")
    put(ws, "B34", "Lowest cap during the day"); put(ws, "F34", "=MIN(F9:F32)", "res", "0.0"); put(ws, "G34", "Part 2 rounds this down to a 40 kW cap")
    ws["B36"] = "Simulation: with this DLM and bay contention, EV energy fulfilment over the year is in Results."
    widths(ws, [2, 12, 26, 14, 18, 18, 16, 16])
    # ---------------------------------------------------------------- PV_Sizing
    ws = wb.create_sheet("PV_Sizing"); title(ws, "Rooftop PV sizing")
    hdr(ws, 3, ["Item", "Value", "Unit", "Formula / note"])
    items = [("Modules (round down)", f"=ROUNDDOWN({P['pv_target']}/{P['module_wp']},0)", "nos", "0", "res"),
             ("Array size", f"=C4*{P['module_wp']}/1000", "kWp", "0.0", "res"),
             ("Module surface area", f"=C4*{P['module_area']}", "m²", "0.0", None),
             ("Roof utilisation (gross)", f"=C6/{P['roof']}", "-", "0%", None),
             ("DC/AC ratio", f"=C5/{P['inv_kw']}", "-", "0.00", "res"),
             ("Quick daily energy", f"=C5*{P['psh']}*{P['pr']}", "kWh/day", "0.0", None),
             ("Quick annual energy", "=C9*365/1000", "MWh/yr", "0.0", None),
             ("Quick specific yield", "=C10*1000/C5", "kWh/kWp", "0", None)]
    for i, (a, f, u, fmt, k) in enumerate(items):
        r = 4 + i; put(ws, f"B{r}", a); put(ws, f"C{r}", f, k, fmt); put(ws, f"D{r}", u)
    ws["B13"] = "Verify shading, access, row spacing, structural loading and string voltage limits before finalising. 353.6 m² of modules on 600 m² gross leaves 41% for tilt spacing, access paths and plant."
    widths(ws, [2, 36, 16, 12, 60])
    # ---------------------------------------------------------------- Solar_Generation
    ws = wb.create_sheet("Solar_Generation"); title(ws, "Monthly PV generation (15-minute simulation, synthetic Delhi weather)")
    hdr(ws, 3, ["Month", "Generation (MWh)", "Specific yield (kWh/kWp)"])
    mpv = disp["pv_kw"].resample("MS").sum() * 0.25 / 1000
    for m in range(12):
        r = 4 + m; put(ws, f"B{r}", m + 1); put(ws, f"C{r}", round(float(mpv.iloc[m]), 3), "link", "0.00"); put(ws, f"D{r}", f"=C{r}*1000/PV_Sizing!$C$5", None, "0")
    put(ws, "B16", "Year"); put(ws, "C16", "=SUM(C4:C15)", "res", "0.0"); put(ws, "D16", "=C16*1000/PV_Sizing!$C$5", "res", "0")
    put(ws, "B17", "Quick estimate (PV_Sizing)"); put(ws, "C17", "=PV_Sizing!C10", "link", "0.0"); put(ws, "D17", "=PV_Sizing!C11", "link", "0")
    put(ws, "B18", "Simulation vs quick estimate"); put(ws, "C18", "=C16/C17-1", None, "0.0%")
    ws["B20"] = "Replace the synthetic weather with a PVGIS / NASA POWER hourly file for Delhi and rerun run_all.py for bankable numbers."
    widths(ws, [2, 28, 20, 26])
    # ---------------------------------------------------------------- BESS_Sizing
    ws = wb.create_sheet("BESS_Sizing"); title(ws, "BESS sizing and backup")
    hdr(ws, 3, ["Item", "Value", "Unit", "Formula / note"])
    items = [("Critical-load energy", f"={P['crit']}*{P['backup_h']}", "kWh", "0.0", None, "critical load x backup hours"),
             ("Nominal capacity needed", f"=C4/((({P['soc_max']}-{P['soc_min']}))*{P['eta_d']})", "kWh", "0.0", "res", "uses the 70% window x discharge efficiency"),
             ("Selected capacity", f"={P['bess_kwh']}", "kWh", "0", "link", "next standard size"),
             ("Usable energy", f"=C6*({P['soc_max']}-{P['soc_min']})", "kWh", "0.0", None, ""),
             ("Delivered AC energy", f"=C7*{P['eta_d']}", "kWh", "0.0", None, ""),
             ("Backup from full operating SOC", f"=C8/{P['crit']}", "h", "0.00", "res", "blueprint target ≥ 3 h"),
             ("Guaranteed backup at EMS reserve SOC", f"=({P['reserve']}-{P['soc_min']})*C6*{P['eta_d']}/{P['crit']}", "h", "0.00", "res", "what the EMS always keeps available"),
             ("Minimum PCS output", f"={P['crit']}", "kW", "0", None, ""),
             ("C-rate at PCS rating", f"={P['pcs_kw']}/C6", "1/h", "0.00", None, "0.5 C: easy duty for LiFePO4"),
             ("Round-trip efficiency (cell+PCS)", f"={P['eta_c']}*{P['eta_d']}", "-", "0.0%", None, "")]
    for i, (a, f, u, fmt, k, n) in enumerate(items):
        r = 4 + i; put(ws, f"B{r}", a); put(ws, f"C{r}", f, k, fmt); put(ws, f"D{r}", u); put(ws, f"E{r}", n)
    hdr(ws, 16, ["SOC (%)", "Backup hours at this starting SOC"])
    for i, s in enumerate(range(20, 95, 10)):
        r = 17 + i; put(ws, f"B{r}", s / 100, "in", "0%"); put(ws, f"C{r}", f"=MAX(0,B{r}-{P['soc_min']})*$C$6*{P['eta_d']}/{P['crit']}", None, "0.00")
    ws["B26"] = "Excludes ageing, auxiliaries, temperature derating and transients (blueprint note). PV is ignored (conservative)."
    widths(ws, [2, 40, 16, 10, 50])
    # ---------------------------------------------------------------- PCS_Sizing
    ws = wb.create_sheet("PCS_Sizing"); title(ws, "PCS sizing")
    hdr(ws, 3, ["Item", "Value", "Unit", "Formula / note"])
    items = [("PCS rating", f"={P['pcs_kw']}", "kW", "0", "link"), ("Rated current at unity PF", f"=C4*1000/(SQRT(3)*{P['lt_v']})", "A", "0.0", "res"),
             ("Current at 433 V (blueprint basis)", "=C4*1000/(SQRT(3)*433)", "A", "0.0", None),
             ("Overload allowance for breaker", 1.1, "x", "0.00", "in"), ("Selected PCS apparent rating", "=ROUNDUP(C4/0.95/10,0)*10", "kVA", "0", "res"),
             ("PCS share of transformer", f"=C8/{P['trafo']}", "-", "0%", None),
             ("Worst-case grid S if PCS charges at full rate at design MD", f"=SQRT((Building_Load!C4+C4)^2+Building_Load!C5^2)", "kVA", "0.0", None),
             ("Limit check (hard rating)", f"=IF(C10<={P['trafo']},\"OK\",\"CHECK\")", "", None, "res")]
    for i, (a, f, u, fmt, k) in enumerate(items):
        r = 4 + i; put(ws, f"B{r}", a); put(ws, f"C{r}", f, k, fmt); put(ws, f"D{r}", u)
    ws["B14"] = "Final selection needs manufacturer ratings, overload, reactive-power capability, derating and fault withstand. The EMS never charges at full PCS rate at peak; charging is constrained by the 210 kVA design limit."
    widths(ws, [2, 56, 16, 10, 40])
    # ---------------------------------------------------------------- Cable_Schedule
    ws = wb.create_sheet("Cable_Schedule"); title(ws, "Microgrid feeders (0.6/1 kV Al XLPE armoured, Havells data as in Part 1)")
    cab = [(16, 77, 4.2439), (25, 97, 2.6686), (35, 120, 1.9325), (50, 146, 1.4300), (70, 187, 0.9928), (95, 227, 0.7230), (120, 263, 0.5770),
           (150, 304, 0.4760), (185, 347, 0.3872), (240, 409, 0.3065), (300, 471, 0.2573)]
    brk = [16, 20, 25, 32, 40, 50, 63, 80, 100, 125, 160, 200, 250, 320, 400, 500, 630]
    hdr(ws, 22, ["Size mm²", "Ampacity 30°C (A)", "mV/A/m"], col=2)
    for i, (s, a, m) in enumerate(cab): put(ws, f"B{23+i}", s); put(ws, f"C{23+i}", a); put(ws, f"D{23+i}", m)
    hdr(ws, 22, ["Standard breakers (A)"], col=6)
    for i, b in enumerate(brk): put(ws, f"F{23+i}", b)
    hdr(ws, 3, ["Tag", "Feeder", "Power (kW)", "PF", "Voltage (V)", "Ib (A)", "Breaker In (A)", "Length (m)", "Runs", "Derating", "Iz needed/run (A)", "Size by ampacity", "Max mV/A/m", "Size by ΔV", "Final size (mm²)", "ΔV (%)", "Check"])
    feeders = [("M01", "PCS to MLTP (bidirectional)", f"={P['pcs_kw']}", 1.0, 30, 1), ("M02", "PV inverter to MLTP", f"={P['inv_kw']}", 1.0, 40, 1),
               ("M03", "Microgrid controller panel (aux)", 5, 0.9, 20, 1)]
    for i, (t, n, p, pf, ln, runs) in enumerate(feeders):
        r = 4 + i
        put(ws, f"B{r}", t); put(ws, f"C{r}", n); put(ws, f"D{r}", p, "in" if not str(p).startswith("=") else "link"); put(ws, f"E{r}", pf, "in")
        put(ws, f"F{r}", f"={P['lt_v']}", "link"); put(ws, f"G{r}", f"=D{r}*1000/(SQRT(3)*F{r}*E{r})", None, "0.0")
        put(ws, f"H{r}", f"=_xlfn.MINIFS($F$23:$F$39,$F$23:$F$39,\">=\"&G{r}*1.1)", None, "0"); put(ws, f"I{r}", ln, "in"); put(ws, f"J{r}", runs, "in")
        put(ws, f"K{r}", f"={P['temp']}*{P['group']}", None, "0.0000"); put(ws, f"L{r}", f"=H{r}/J{r}/K{r}", None, "0.0")
        put(ws, f"M{r}", f"=_xlfn.MINIFS($B$23:$B$33,$C$23:$C$33,\">=\"&L{r})", None, "0")
        put(ws, f"N{r}", f"={P['vd']}*F{r}*1000/(G{r}/J{r}*I{r})", None, "0.00")
        put(ws, f"O{r}", f"=_xlfn.MINIFS($B$23:$B$33,$D$23:$D$33,\"<=\"&N{r})", None, "0")
        put(ws, f"P{r}", f"=MAX(M{r},O{r})", "res", "0")
        put(ws, f"Q{r}", f"=INDEX($D$23:$D$33,MATCH(P{r},$B$23:$B$33,0))*G{r}/J{r}*I{r}/(F{r}*1000)", None, "0.00%")
        put(ws, f"R{r}", f"=IF(AND(Q{r}<={P['vd']},INDEX($C$23:$C$33,MATCH(P{r},$B$23:$B$33,0))*K{r}*J{r}>=H{r}),\"OK\",\"CHECK\")", "res")
    ws["B8"] = "Breaker In ≥ 1.1 x Ib (PCS and inverter overload allowance). Size = larger of ampacity and voltage-drop requirement. The DC cable between battery and PCS is supplied inside the BESS enclosure."
    ws["B9"] = "Short-circuit withstand and grouping on the final tray layout must be checked against manufacturer data (same limitation as Part 1)."
    widths(ws, [2, 8, 32, 11, 6, 11, 9, 13, 11, 6, 10, 14, 13, 12, 12, 13, 9, 8])
    # ---------------------------------------------------------------- Protection
    ws = wb.create_sheet("Protection"); title(ws, "Protection and interlocking checks")
    hdr(ws, 3, ["Item", "Value", "Unit", "Note"])
    put(ws, "B4", "Transformer LV full-load current"); put(ws, "C4", f"={P['trafo']}*1000/(SQRT(3)*{P['lt_v']})", None, "0.0"); put(ws, "D4", "A")
    put(ws, "B5", "Transformer impedance"); put(ws, "C5", 0.045, "in", "0.0%"); put(ws, "D5", "p.u."); put(ws, "E5", "Part 1")
    put(ws, "B6", "LV fault level, grid only"); put(ws, "C6", "=C4/C5/1000", None, "0.00"); put(ws, "D6", "kA"); put(ws, "E6", "infinite-source, conservative (Part 1: 9.7 kA)")
    put(ws, "B7", "PCS fault contribution"); put(ws, "C7", f"=1.2*PCS_Sizing!C5/1000", None, "0.00"); put(ws, "D7", "kA"); put(ws, "E7", "assumed 1.2 x In; confirm with vendor")
    put(ws, "B8", "PV inverter fault contribution"); put(ws, "C8", f"=1.1*{P['inv_kw']}*1000/(SQRT(3)*{P['lt_v']})/1000", None, "0.00"); put(ws, "D8", "kA"); put(ws, "E8", "assumed 1.1 x In")
    put(ws, "B9", "DG fault contribution (3 x In, sub-transient)"); put(ws, "C9", "=3*320*1000/(SQRT(3)*415)/1000", None, "0.00"); put(ws, "D9", "kA"); put(ws, "E9", "DG and grid are interlocked, so they never add; shown for completeness")
    put(ws, "B10", "Total (grid + PCS + PV)"); put(ws, "C10", "=C6+C7+C8", "res", "0.00"); put(ws, "D10", "kA")
    put(ws, "B11", "MLTP rating (Part 1)"); put(ws, "C11", 25, "in"); put(ws, "D11", "kA, 1 s")
    put(ws, "B12", "Check"); put(ws, "C12", "=IF(C10<C11,\"OK\",\"CHECK\")", "res")
    hdr(ws, 14, ["Protection / interlock", "Function"])
    pr = [("PCC breaker + 27/59/81/32R/50/51/67 relay", "Grid isolation for islanding; export blocking (reverse power)"), ("Anti-islanding (IEC 62116)", "PV inverter and PCS trip on loss of mains"),
          ("AMF/ATS interlock", "Grid, DG and PCS-island sources are mechanically and electrically interlocked"), ("BESS breaker + BMS contactor", "Isolates pack on over/under voltage, over-temperature, cell imbalance"),
          ("DC fuse and isolator, surge protection", "String and battery DC side"), ("Fire detection / aerosol suppression, thermal runaway venting", "Container-level safety (IEC 62619 / local fire code)"),
          ("Synchronising check (25)", "Re-connection after grid restoration"), ("Earth-fault and RCD", "TN-S earthing per Part 1; verify earthing of the PV array and BESS frame")]
    for i, (a, b) in enumerate(pr): put(ws, f"B{15+i}", a); put(ws, f"C{15+i}", b)
    widths(ws, [2, 56, 16, 12, 60])
    # ---------------------------------------------------------------- EMS_Dispatch
    ws = wb.create_sheet("EMS_Dispatch"); title(ws, "Dispatch on the annual peak day (values from the optimised EMS, 15-min averaged to hourly)")
    pk = pd.Series(np.hypot(disp["S0_grid_kw"], 0)).groupby(disp.index.date).max().idxmax()
    day = disp[disp.index.date == pk].resample("h").mean()
    put(ws, "B3", "Date"); put(ws, "C3", str(pk), "link")
    hdr(ws, 5, ["Hour", "Load incl. EV (kW)", "PV (kW)", "BESS (kW, + discharge)", "Grid S3 (kW)", "Balance residual (kW)", "SOC (%)", "Price (Rs/kWh)"])
    for h in range(24):
        r = 6 + h; row = day.iloc[h]
        put(ws, f"B{r}", h); put(ws, f"C{r}", round(row.load_kw, 2), "link"); put(ws, f"D{r}", round(row.pv_kw, 2), "link"); put(ws, f"E{r}", round(row.S3_bess_kw, 2), "link")
        put(ws, f"F{r}", round(row.S3_grid_kw, 2), "link"); put(ws, f"G{r}", f"=F{r}+D{r}+E{r}-C{r}-{sysp['bess']['aux_kw']}", None, "0.00")
        put(ws, f"H{r}", round(row.S3_soc * 100, 1), "link"); put(ws, f"I{r}", round(row.price_rs_kwh, 2), "link")
    put(ws, "B31", "Peak grid kW, S0"); put(ws, "C31", f"=MAX(C6:C29)", None, "0.0"); put(ws, "D31", "(load, no PV/BESS)")
    put(ws, "B32", "Peak grid kW, S3"); put(ws, "C32", "=MAX(F6:F29)", "res", "0.0")
    put(ws, "B33", "Reduction"); put(ws, "C33", "=1-C32/C31", "res", "0.0%")
    ws["B35"] = "Hourly averages hide intra-hour peaks; the billing demand uses 15-minute intervals. Residual is non-zero only through the hourly averaging of PV curtailment."
    widths(ws, [2, 24, 18, 12, 22, 14, 20, 10, 14])
    # ---------------------------------------------------------------- Tariff
    ws = wb.create_sheet("Tariff"); title(ws, "Time-of-day tariff (ASSUMED structure and rates: verify against the current DERC / DISCOM schedule)")
    t = tar["tariff"]; tod = t["tod"]
    put(ws, "B3", "Base energy rate (Rs/kWh)"); put(ws, "C3", t["energy_base_rs_per_kwh"], "in"); put(ws, "B4", "Demand charge (Rs/kVA-month)"); put(ws, "C4", t["demand_rs_per_kva_month"], "in")
    put(ws, "B5", "Peak surcharge"); put(ws, "C5", tod["peak_surcharge"], "in", "0%"); put(ws, "B6", "Off-peak rebate"); put(ws, "C6", tod["offpeak_rebate"], "in", "0%")
    put(ws, "B7", "Contract demand (kVA)"); put(ws, "C7", t["contract_demand_kva"], "in"); put(ws, "B8", "Billing floor"); put(ws, "C8", t["billing_demand_floor_fraction"], "in", "0%")
    hdr(ws, 10, ["Hour", "Summer class (1 peak, -1 off, 0)", "Winter class", "Summer Rs/kWh", "Winter Rs/kWh"])
    for h in range(24):
        r = 11 + h; sp = 1 if h in tod["summer_peak_hours"] else (-1 if h in tod["summer_offpeak_hours"] else 0); wp = 1 if h in tod["winter_peak_hours"] else (-1 if h in tod["winter_offpeak_hours"] else 0)
        put(ws, f"B{r}", h); put(ws, f"C{r}", sp, "in"); put(ws, f"D{r}", wp, "in")
        put(ws, f"E{r}", f"=$C$3*(1+IF(C{r}=1,$C$5,IF(C{r}=-1,-$C$6,0)))", "res", "0.00"); put(ws, f"F{r}", f"=$C$3*(1+IF(D{r}=1,$C$5,IF(D{r}=-1,-$C$6,0)))", "res", "0.00")
    put(ws, "B36", "Summer months"); put(ws, "C36", "Apr-Sep"); put(ws, "B37", "Billing: monthly max kVA (15-min), charged on max(MD, floor x contract demand)")
    put(ws, "B38", "Peak/off-peak spread (summer)"); put(ws, "C38", "=MAX(E11:E34)-MIN(E11:E34)", "res", "0.00")
    put(ws, "B39", "Break-even spread for arbitrage"); put(ws, "C39", "=Economics!C25", None, "0.00"); put(ws, "D39", "Rs/kWh wear cost (pack price / lifetime throughput)")
    widths(ws, [2, 34, 30, 16, 14, 14])
    # ---------------------------------------------------------------- Economics
    ws = wb.create_sheet("Economics"); title(ws, "CAPEX, cash flows, NPV, IRR and payback (all cost inputs ASSUMED: replace with quotes)")
    c = tar["costs"]
    hdr(ws, 3, ["Input", "Value", "Unit"])
    ins = [("PV cost", c["pv_rs_per_wp"], "Rs/Wp"), ("BESS pack", c["bess_rs_per_kwh"], "Rs/kWh"), ("PCS", c["pcs_rs_per_kw"], "Rs/kW"), ("EMS and integration", c["ems_and_integration_rs"], "Rs"),
           ("Civil and electrical", c["civil_and_electrical_rs"], "Rs"), ("PV O&M", c["pv_om_rs_per_kwp_year"], "Rs/kWp-yr"), ("BESS O&M fraction", c["bess_om_fraction_year"], "of pack/yr"),
           ("Discount rate", c["discount_rate"], ""), ("Energy escalation", c["escalation_energy"], ""), ("O&M escalation", 0.04, ""), ("PV degradation", sysp["pv"]["degradation_per_year"], "per yr"),
           ("Battery fade (optimised EMS)", round(float(sc.loc["S3", "annual_fade_fraction"]), 5), "per yr"), ("PCS replacement year", c["pcs_replacement_year"], "yr"), ("PCS replacement fraction", c["pcs_replacement_fraction"], ""),
           ("Battery replacement year", c["battery_replacement_year"], "yr"), ("Battery replacement fraction", c["battery_replacement_fraction"], "")]
    for i, (a, v, u) in enumerate(ins): r = 4 + i; put(ws, f"B{r}", a); put(ws, f"C{r}", v, "in"); put(ws, f"D{r}", u)
    # rows 4..19 -> inputs ; map
    IN = {k: f"$C${4+i}" for i, k in enumerate(["pv", "bess", "pcs", "ems", "civil", "pvom", "bessom", "disc", "esc", "omesc", "pvdeg", "fade", "pcsy", "pcsf", "baty", "batf"])}
    put(ws, "B21", "CAPEX build-up", None).font = BOLD
    put(ws, "B22", "PV"); put(ws, "C22", f"=PV_Sizing!C4*{P['module_wp']}*{IN['pv']}", None, "#,##0")
    put(ws, "B23", "BESS pack"); put(ws, "C23", f"={P['bess_kwh']}*{IN['bess']}", None, "#,##0")
    put(ws, "B24", "PCS + EMS + civil/electrical"); put(ws, "C24", f"={P['pcs_kw']}*{IN['pcs']}+{IN['ems']}+{IN['civil']}", None, "#,##0")
    put(ws, "B25", "Wear cost of cycling (Rs/kWh DC throughput)"); put(ws, "C25", f"={IN['bess']}/(6000*({P['soc_max']}-{P['soc_min']}))", "res", "0.00")
    put(ws, "B26", "BESS CAPEX"); put(ws, "C26", "=C23+C24", "res", "#,##0"); put(ws, "B27", "Whole-system CAPEX"); put(ws, "C27", "=C22+C26", "res", "#,##0")
    put(ws, "B29", "Year-1 savings from simulation (values)", None).font = BOLD
    put(ws, "B30", "PV (S1 vs S0)"); put(ws, "C30", round(float(sc.loc["S1", "saving_vs_S0_rs"]), 0), "link", "#,##0")
    put(ws, "B31", "BESS, optimised EMS (S3 vs S1)"); put(ws, "C31", round(float(sc.loc["S3", "saving_vs_S1_rs"]), 0), "link", "#,##0")
    put(ws, "B32", "BESS, rule-based EMS (S2 vs S1)"); put(ws, "C32", round(float(sc.loc["S2", "saving_vs_S1_rs"]), 0), "link", "#,##0")
    # cash flow blocks
    cases = [("PV", "C22", "C30", "pv"), ("BESS (optimised)", "C26", "C31", "bess")]
    start = 35; ws[f"B{start-1}"] = "Cash flows (Rs), years 0 to 20"; ws[f"B{start-1}"].font = BOLD
    rowmap = {}
    hdr(ws, start, ["Row"] + [f"Y{y}" for y in range(21)])
    r0 = start + 1
    for ci, (name, capx, sav, kind) in enumerate(cases):
        base = r0 + ci * 8
        labels = ["Year", "Savings", "O&M", "Replacements", "Net cash flow", "Cumulative", "Payback helper"]
        put(ws, f"B{base}", name).font = BOLD
        for j, lab in enumerate(labels): put(ws, f"B{base+1+j}", f"{name}: {lab}")
        for y in range(21):
            col = L(3 + y)
            put(ws, f"{col}{base+1}", y)
            if y == 0:
                for rr in (2, 3, 4): put(ws, f"{col}{base+rr}", 0, None, "#,##0")
                put(ws, f"{col}{base+5}", f"=-{capx}", None, "#,##0")
            else:
                if kind == "pv":
                    put(ws, f"{col}{base+2}", f"={sav}*(1-{IN['pvdeg']})^({col}{base+1}-1)*(1+{IN['esc']})^({col}{base+1}-1)", None, "#,##0")
                    put(ws, f"{col}{base+3}", f"=-PV_Sizing!$C$5*{IN['pvom']}*(1+{IN['omesc']})^({col}{base+1}-1)", None, "#,##0")
                    put(ws, f"{col}{base+4}", 0, None, "#,##0")
                else:
                    put(ws, f"{col}{base+2}", f"={sav}*MAX(0,1-{IN['fade']}*({col}{base+1}-1))*(1+{IN['esc']})^({col}{base+1}-1)", None, "#,##0")
                    put(ws, f"{col}{base+3}", f"=-$C$23*{IN['bessom']}*(1+{IN['omesc']})^({col}{base+1}-1)", None, "#,##0")
                    put(ws, f"{col}{base+4}", f"=-IF({col}{base+1}={IN['pcsy']},{P['pcs_kw']}*{IN['pcs']}*{IN['pcsf']},0)-IF({col}{base+1}={IN['baty']},$C$23*{IN['batf']},0)", None, "#,##0")
                put(ws, f"{col}{base+5}", f"={col}{base+2}+{col}{base+3}+{col}{base+4}", None, "#,##0")
            prev = L(2 + y)
            put(ws, f"{col}{base+6}", f"={col}{base+5}" if y == 0 else f"={prev}{base+6}+{col}{base+5}", None, "#,##0")
            put(ws, f"{col}{base+7}", "" if y == 0 else f"=IF(AND({col}{base+6}>=0,{prev}{base+6}<0),{prev}{base+1}+(-{prev}{base+6})/{col}{base+5},\"\")")
        rowmap[kind] = base
    res0 = r0 + 2 * 8 + 1
    put(ws, f"B{res0}", "Results", None).font = BOLD
    hdr(ws, res0 + 1, ["Case", "NPV (Rs)", "IRR", "Simple payback (yr)", "CAPEX (Rs)"])
    for i, (name, capx, sav, kind) in enumerate(cases):
        b = rowmap[kind]; r = res0 + 2 + i
        put(ws, f"B{r}", name); put(ws, f"C{r}", f"=NPV({IN['disc']},D{b+5}:W{b+5})+C{b+5}", "res", "#,##0"); put(ws, f"D{r}", f"=IFERROR(IRR(C{b+5}:W{b+5}),\"n/a\")", "res", "0.0%")
        put(ws, f"E{r}", f"=IF(COUNT(D{b+7}:W{b+7})=0,\"> 20\",MIN(D{b+7}:W{b+7}))", "res", "0.0"); put(ws, f"F{r}", f"={capx}", None, "#,##0")
    r = res0 + 4; bp, bb = rowmap["pv"], rowmap["bess"]
    put(ws, f"B{r}", "Whole system (PV + BESS)"); put(ws, f"C{r}", f"=C{r-2}+C{r-1}", "res", "#,##0")
    put(ws, f"D{r}", f"=IFERROR(IRR(C{r+3}:W{r+3}),\"n/a\")", "res", "0.0%"); put(ws, f"F{r}", f"=F{r-2}+F{r-1}", None, "#,##0")
    put(ws, f"B{r+2}", "Whole-system net cash flow helper")
    for y in range(21):
        col = L(3 + y); put(ws, f"{col}{r+3}", f"={col}{bp+5}+{col}{bb+5}", None, "#,##0")
    put(ws, f"E{r}", f"=IF(MIN(C{r+4}:W{r+4})>=0,\"\",\"\")")
    put(ws, f"B{r+4}", "Whole-system cumulative")
    for y in range(21):
        col = L(3 + y); put(ws, f"{col}{r+4}", f"={col}{r+3}" if y == 0 else f"={L(2+y)}{r+4}+{col}{r+3}", None, "#,##0")
    put(ws, f"B{r+5}", "Whole-system payback helper")
    for y in range(1, 21):
        col = L(3 + y); prev = L(2 + y); put(ws, f"{col}{r+5}", f"=IF(AND({col}{r+4}>=0,{prev}{r+4}<0),{y-1}+(-{prev}{r+4})/{col}{r+3},\"\")")
    put(ws, f"E{r}", f"=IF(COUNT(D{r+5}:W{r+5})=0,\"> 20\",MIN(D{r+5}:W{r+5}))", "res", "0.0")
    ws[f"B{r+7}"] = "Python (src/economic_analysis.py) and this sheet implement the same model; results/economics.csv should match the NPV values above."
    ECON_RES = (res0 + 2, r)
    widths(ws, [2, 44, 14, 12, 12] + [12] * 20)
    # ---------------------------------------------------------------- Sensitivity
    ws = wb.create_sheet("Sensitivity"); title(ws, "Battery size and assumption sensitivities (optimised EMS, values from simulation)")
    hdr(ws, 3, ["Battery kWh", "Annual saving vs PV-only (Rs)", "Peak kVA", "EFC/yr", "BESS CAPEX (Rs)", "Incremental NPV (Rs)", "Backup from full SOC (h)"])
    for i, rw in sw.iterrows():
        r = 4 + i; put(ws, f"B{r}", int(rw.capacity_kwh)); put(ws, f"C{r}", round(rw.saving_vs_S1_rs, 0), "link", "#,##0"); put(ws, f"D{r}", round(rw.peak_kva, 1), "link"); put(ws, f"E{r}", round(rw.efc, 1), "link")
        put(ws, f"F{r}", round(rw.capex_bess_rs, 0), "link", "#,##0"); put(ws, f"G{r}", round(rw.bess_npv_rs, 0), "link", "#,##0"); put(ws, f"H{r}", None if pd.isna(rw.get("backup_h_from_full", np.nan)) else round(rw.backup_h_from_full, 2), "link")
    r0 = 4 + len(sw) + 2
    hdr(ws, r0, ["Case", "Year-1 saving (Rs)", "NPV (Rs)", "Peak kVA", "Backup ≥1 h", "Backup ≥2 h", "Backup ≥3 h"])
    for i, rw in sens.iterrows():
        r = r0 + 1 + i; put(ws, f"B{r}", rw.case); put(ws, f"C{r}", round(rw.saving_yr1_rs, 0), "link", "#,##0"); put(ws, f"D{r}", round(rw.npv_rs, 0), "link", "#,##0"); put(ws, f"E{r}", round(rw.peak_kva, 1), "link")
        for j, k in enumerate(("backup_ge_1h", "backup_ge_2h", "backup_ge_3h")): put(ws, f"{L(6+j)}{r}", round(rw[k], 3), "link", "0%")
    ws[f"B{r0+len(sens)+3}"] = "Backup columns = share of the year in which the BESS alone could carry the 40 kW critical load for that long, from the simulated SOC."
    widths(ws, [2, 42, 24, 14, 14, 20, 22, 22])
    # ---------------------------------------------------------------- Results
    ws = wb.create_sheet("Results"); title(ws, "Results summary (simulation values in green text; engineering formulas live)")
    hdr(ws, 3, ["Indicator", "Result", "Blueprint target", "Status"])
    s3 = sc.loc["S3"]; s0 = sc.loc["S0"]; s2 = sc.loc["S2"]
    rt = summ["ride_through"]["S3"]
    rows = [("PV array (kWp)", "=PV_Sizing!C5", "74.8", ""), ("PV generation (MWh/yr, simulation, synthetic weather)", round(summ["pv"]["annual_mwh"], 1), "≈ 98 (preliminary)", ""),
            ("Peak grid demand reduction, S3 vs S0", round(float(s3.peak_reduction_vs_S0_pct) / 100, 4), "15-30%", None), ("Peak grid demand reduction, S2 (rule-based) vs S0", round(float(s2.peak_reduction_vs_S0_pct) / 100, 4), "15-30%", None),
            ("Annual electricity cost reduction, S3 vs S0 (mostly PV)", round(float(s3.saving_vs_S0_pct) / 100, 4), "10-25%", None), ("   of which from the battery (S3 vs S1), % of S0 cost", round(float(s3.saving_vs_S1_rs) / float(s0.adjusted_cost_rs), 4), "-", None),
            ("Backup from full operating SOC (h)", "=BESS_Sizing!C9", "≥ 3", None), ("Guaranteed backup at EMS reserve (h)", "=BESS_Sizing!C10", "-", None),
            ("SOC violations (35,040 intervals)", int(s3.soc_violations), "0", None), ("Transformer intervals over design limit", int(s3.transformer_over_design_intervals), "0", None),
            ("Max power-balance error (kW)", float(s3.power_balance_max_abs_kw), "< tolerance", None), ("EV energy fulfilment (accepted sessions)", round(summ["ev"]["fulfilment"], 4), "100% in feasible schedules", None),
            ("EV sessions turned away (no free bay)", f"{summ['ev']['sessions_rejected_no_bay']} of {summ['ev']['sessions_total']}", "-", None),
            ("PV NPV (Rs)", f"=Economics!C{ECON_RES[0]}", "-", None), ("BESS NPV, optimised (Rs)", f"=Economics!C{ECON_RES[0]+1}", "-", None), ("Whole-system NPV (Rs)", f"=Economics!C{ECON_RES[1]}", "-", None)]
    for i, (a, v, t_, _) in enumerate(rows):
        r = 4 + i; put(ws, f"B{r}", a); c = put(ws, f"C{r}", v, "link" if not str(v).startswith("=") else "res"); put(ws, f"D{r}", t_)
        if "reduction" in a.lower() or "fulfilment" in a.lower() or "battery (S3" in a: c.number_format = "0.0%"
        if "NPV" in a: c.number_format = "#,##0"
    stat = {6: '=IF(AND(C6>=0.15,C6<=0.30),"Met","Below target")', 7: '=IF(AND(C7>=0.15,C7<=0.30),"Met","Below target")', 8: '=IF(AND(C8>=0.10,C8<=0.25),"Met","Outside range")',
            10: '=IF(C10>=3,"Met","Below")', 12: '=IF(C12=0,"Met","Violated")', 13: '=IF(C13=0,"Met","Violated")'}
    for r, f in stat.items(): put(ws, f"E{r}", f, "res")
    ws["E3"].value = "Status"; ws["E3"].fill = H; ws["E3"].font = WHITE
    ws["B22"] = "Honest reading: the PV array carries the economics; at the assumed tariff and prices the battery does not pay back on bill savings alone. Its value is backup and demand reduction (see Sensitivity)."
    widths(ws, [2, 60, 18, 24, 16])
    # ---------------------------------------------------------------- References
    ws = wb.create_sheet("References"); title(ws, "Standards, sources and assumptions")
    refs = ["IEEE 2030.7 / 2030.8 (microgrid controller specification / testing); IEEE 1547; IEC 61727 / 62116; IEC 62109; IEC 62619; IEC 62933 series; IEC 62477-1; IEC 60364; IS 732:2019; IS 3043:2018; IEC 61851; CEA Safety Regulations 2023",
            "Parts 1 and 2: github.com/ajkumar-1907/building-electrical-design-g2 and github.com/ajkumar-1907/ev-charging-design (loads, cable data, DLM method, EV chargers)",
            "Cable ampacity / resistance: Havells International Cables catalogue (as used in Part 1)",
            "Weather: synthetic Delhi year (monthly clearness index and temperature climatology). Replace with PVGIS / NASA POWER / SAM data",
            "Tariff: ToD structure modelled on the DERC pattern; rates are ASSUMED placeholders. Verify with the current DERC order and DISCOM schedule",
            "Costs: ASSUMED indicative C&I prices (PV Rs 40/Wp, LiFePO4 Rs 17,000/kWh, PCS Rs 6,500/kW). Replace with vendor quotes",
            "Referencing standards does not establish compliance. Final design needs site verification, DISCOM approval, fire-safety review and qualified supervision."]
    for i, t_ in enumerate(refs): ws[f"B{3+i}"] = t_
    widths(ws, [2, 160])
    out = ROOT / "calcs" / "Microgrid_Design_Calcs.xlsx"; wb.save(out); return out

if __name__ == "__main__":
    print(build())
