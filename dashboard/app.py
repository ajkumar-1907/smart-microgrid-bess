"""Streamlit monitoring dashboard for the simulated microgrid.   streamlit run dashboard/app.py"""
import json, pathlib
import pandas as pd
import streamlit as st

ROOT = pathlib.Path(__file__).resolve().parents[1]
R = ROOT / "results"
st.set_page_config(page_title="Smart Microgrid + BESS", layout="wide")
st.title("Smart Microgrid + BESS: simulated monitoring dashboard")
st.caption("Simulated 15-minute data (synthetic Delhi weather, assumed tariff). Not live plant data.")

@st.cache_data
def load():
    d = pd.read_csv(R / "annual_dispatch.csv", parse_dates=["timestamp"], index_col="timestamp")
    return d, pd.read_csv(R / "scenario_comparison.csv", index_col=0), pd.read_csv(R / "battery_sizing_sweep.csv"), \
        pd.read_csv(R / "economics.csv"), pd.read_csv(R / "sensitivity.csv"), json.load(open(R / "summary.json"))

try:
    disp, sc, sw, econ, sens, summ = load()
except FileNotFoundError:
    st.error("Run `python run_all.py` first to generate results/."); st.stop()

tab1, tab2, tab3, tab4, tab5 = st.tabs(["Live-style day view", "Scenarios", "Battery sizing", "Economics", "Alarms and checks"])

with tab1:
    c1, c2 = st.columns([1, 3])
    day = c1.date_input("Day", value=pd.Timestamp("2026-06-10").date(),
                        min_value=disp.index[0].date(), max_value=disp.index[-1].date())
    scen = c1.radio("EMS", ["S3 (optimised)", "S2 (rule-based)"])
    k = "S3" if scen.startswith("S3") else "S2"
    dd = disp[disp.index.date == day]
    t = c1.select_slider("Time", options=list(dd.index.strftime("%H:%M")), value="14:00")
    row = dd.loc[dd.index.strftime("%H:%M") == t].iloc[0]
    import math
    mode = "Idle"
    if row[f"{k}_bess_kw"] > 1: mode = "Discharging (peak shaving / tariff)"
    elif row[f"{k}_bess_kw"] < -1: mode = "Charging"
    c1.metric("Building + EV demand", f"{row.load_kw:.0f} kW"); c1.metric("PV", f"{row.pv_kw:.0f} kW")
    c1.metric("Battery", f"{row[f'{k}_bess_kw']:+.0f} kW", mode); c1.metric("Grid import", f"{row[f'{k}_grid_kw']:.0f} kW")
    c1.metric("SOC", f"{row[f'{k}_soc']*100:.0f}%"); c1.metric("Tariff", f"Rs {row.price_rs_kwh:.2f}/kWh")
    c2.subheader("Power (kW)")
    c2.line_chart(dd[["load_kw", "pv_kw", f"{k}_grid_kw", f"{k}_bess_kw"]].rename(columns={f"{k}_grid_kw": "grid", f"{k}_bess_kw": "battery (+ discharge)"}))
    c2.subheader("Battery SOC")
    c2.line_chart(dd[[f"{k}_soc"]])

with tab2:
    cols = ["grid_import_mwh", "pv_self_consumed_mwh", "bess_discharge_mwh", "adjusted_cost_rs", "peak_kva", "saving_vs_S0_pct", "peak_reduction_vs_S0_pct"]
    st.dataframe(sc[cols].round(2))
    st.bar_chart(sc["adjusted_cost_rs"] / 1e5, y_label="Annual cost, Rs lakh")
    st.bar_chart(sc["peak_kva"], y_label="Peak kVA")

with tab3:
    st.dataframe(sw.round(1)); st.line_chart(sw.set_index("capacity_kwh")[["saving_vs_S1_rs"]]); st.line_chart(sw.set_index("capacity_kwh")[["bess_npv_rs"]])
    st.dataframe(sens.round(2))

with tab4:
    st.dataframe(econ.round(3))
    st.info("Cost and tariff inputs are assumptions (config/tariff_parameters.yaml). Replace with quotes before using the numbers.")

with tab5:
    s3 = sc.loc["S3"]
    st.metric("SOC violations", int(s3.soc_violations)); st.metric("Transformer intervals over design limit", int(s3.transformer_over_design_intervals))
    st.metric("Max power-balance error (kW)", f"{s3.power_balance_max_abs_kw:.2e}"); st.metric("Export intervals", int(s3.export_intervals))
    soc = disp["S3_soc"]; st.metric("Min / max SOC observed", f"{soc.min()*100:.0f}% / {soc.max()*100:.0f}%")
    st.write("EV DLM:", summ["ev"])
