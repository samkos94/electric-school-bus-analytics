# app.py — Electric School Bus KPI Dashboard (v3.1)
import pandas as pd
import numpy as np
import streamlit as st
import plotly.express as px

# -----------------------------
# Page config & style
# -----------------------------
st.set_page_config(
    page_title="Electric School Bus — KPI Dashboard",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
:root { --card-bg:#fff; --muted:#6b7280; --border:#e5e7eb; }
h1, h2, h3 { font-weight: 700 !important; }
.small-muted { color: var(--muted); font-size: 0.92rem; }

/* KPI cards */
.kpi-card {
  border: 1px solid var(--border); border-radius: 14px; padding: 16px 18px;
  background: var(--card-bg); box-shadow: 0 3px 12px rgba(0,0,0,0.04);
}
.kpi-label { font-size: 0.85rem; color: var(--muted); margin-bottom: 6px; }
.kpi-value { font-size: 1.8rem; font-weight: 700; line-height: 1.1; }

/* Blocks */
.block {
  border: 1px solid var(--border); border-radius: 14px; padding: 16px; background: var(--card-bg);
  box-shadow: 0 2px 8px rgba(0,0,0,0.03);
}

/* Tabs spacing & buttons */
.stTabs [role="tablist"] { gap: 14px; }
.stTabs [role="tab"] {
  padding: 8px 16px !important;
  border: 1px solid var(--border);
  border-radius: 10px !important;
}

/* Reduce chart outer margins globally */
.js-plotly-plot .plotly .main-svg { overflow: visible !important; }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

st.title("Electric School Bus — KPI Dashboard")

# -----------------------------
# Helpers
# -----------------------------
def _to_float(x):
    if pd.isna(x): return np.nan
    s = str(x).strip().replace("%","").replace(",",".")
    try: return float(s)
    except ValueError: return np.nan

def standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.rename(columns={c: c.strip() for c in df.columns})
    mapping = {
        "1a. State": "State",
        "1b. Local Education Agency (LEA) or entity name": "District",
        "2a. Total number of buses": "TotalNumberOfBuses",
        "3i. Percent of fleet that is electric": "PercentFleetElectric",
        "3m. Other notes": "OtherNotes",
        "4e. Percentage of students in district eligible for free or reduced price lunch": "FRL_EligibilityPercent",
        "4g. Percent of population below the poverty level": "PovertyRatePercent",
    }
    for src, dst in mapping.items():
        if src in df.columns: df = df.rename(columns={src: dst})
    return df

def compute_fields(df: pd.DataFrame, thresholds=(1,10,25,50)) -> pd.DataFrame:
    for c in ["PercentFleetElectric","FRL_EligibilityPercent","PovertyRatePercent"]:
        if c in df.columns: df[c] = df[c].apply(_to_float)
    if "TotalNumberOfBuses" in df.columns:
        df["TotalNumberOfBuses"] = pd.to_numeric(df["TotalNumberOfBuses"], errors="coerce")

    # estimated volumes
    if {"TotalNumberOfBuses","PercentFleetElectric"}.issubset(df.columns):
        df["ElectricBuses_est"] = (df["TotalNumberOfBuses"]*(df["PercentFleetElectric"].fillna(0)/100)).clip(lower=0)
        df["DieselBuses_est"]   = (df["TotalNumberOfBuses"]-df["ElectricBuses_est"]).clip(lower=0)
    else:
        df["ElectricBuses_est"] = np.nan; df["DieselBuses_est"] = np.nan

    # adoption stage (if missing)
    if "AdoptionStage" not in df.columns and "PercentFleetElectric" in df.columns:
        e,g,m,a = thresholds
        def stage(p):
            if pd.isna(p): return "No Data"
            if p >= a: return "Advanced (50%+)"
            if p >= m: return "Moderate (25–49%)"
            if p >= g: return "Growing (10–24%)"
            if p >= e: return "Early (1–9%)"
            if p == 0: return "Not Started (0%)"
            return "No Data"
        df["AdoptionStage"] = df["PercentFleetElectric"].apply(stage)
    return df

def kpi_card(label, value):
    st.markdown(
        f'<div class="kpi-card"><div class="kpi-label">{label}</div><div class="kpi-value">{value}</div></div>',
        unsafe_allow_html=True
    )

# -----------------------------
# Data loading
# -----------------------------
@st.cache_data(show_spinner=False)
def load_data():
    df_local = pd.read_csv("all_data.csv", low_memory=False)
    df_local = standardize_columns(df_local)
    df_local = compute_fields(df_local)
    return df_local

df = load_data()

# -----------------------------
# Sidebar filters
# -----------------------------
st.sidebar.header("Filters")

states = sorted(df["State"].dropna().unique()) if "State" in df.columns else []
state_sel = st.sidebar.multiselect("State", states)

if state_sel:
    df_for_districts = df[df["State"].isin(state_sel)]
else:
    df_for_districts = df

districts = sorted(df_for_districts["District"].dropna().unique()) if "District" in df.columns else []
district_sel = st.sidebar.multiselect("District", districts)

st.sidebar.header("Options")
show_data = st.sidebar.checkbox("Show data table", value=True)
top_n = st.sidebar.slider("Top N states (ranked views)", min_value=5, max_value=30, value=15, step=1)

# Apply filters
df_view = df.copy()
if state_sel:   df_view = df_view[df_view["State"].isin(state_sel)]
if district_sel: df_view = df_view[df_view["District"].isin(district_sel)]

# -----------------------------
# KPI cards (4 KPI)
# -----------------------------
total_buses    = float(df_view["TotalNumberOfBuses"].sum()) if "TotalNumberOfBuses" in df_view.columns else 0.0
total_electric = float(df_view["ElectricBuses_est"].sum())  if "ElectricBuses_est" in df_view.columns else 0.0
total_diesel   = max(total_buses - total_electric, 0.0)
pct_electric   = (total_electric/total_buses*100.0) if total_buses>0 else 0.0
avg_frl        = float(df_view["FRL_EligibilityPercent"].mean()) if "FRL_EligibilityPercent" in df_view.columns else np.nan
avg_poverty    = float(df_view["PovertyRatePercent"].mean())     if "PovertyRatePercent" in df_view.columns else np.nan

c1,c2,c3,c4 = st.columns(4)
with c1: kpi_card("Total Electric Buses (est.)", f"{int(round(total_electric)):,}")
with c2: kpi_card("% Electric (fleet-weighted)", f"{pct_electric:.2f}%")
with c3: kpi_card("Diesel Buses (est.)", f"{int(round(total_diesel)):,}")
with c4:
    if not np.isnan(avg_frl) and not np.isnan(avg_poverty):
        kpi_card("FRL % / Poverty % (avg)", f"{avg_frl:.1f}% / {avg_poverty:.1f}%")
    elif not np.isnan(avg_frl):
        kpi_card("FRL % (avg)", f"{avg_frl:.1f}%")
    elif not np.isnan(avg_poverty):
        kpi_card("Poverty % (avg)", f"{avg_poverty:.1f}%")
    else:
        kpi_card("FRL % / Poverty %", "—")

st.markdown("")

# -----------------------------
# Tabs
# -----------------------------
tab_overview, tab_ranking, tab_equity, tab_data = st.tabs(
    ["Overview", "Ranking", "Equity by State", "Data & Export"]
)

# ===== Overview (now 4 KPI charts) =====
with tab_overview:
    # Row 1: Stage + Mix
    row1_left, row1_right = st.columns(2)

    # KPI 1 — Stage breakdown
    with row1_left:
        if {"AdoptionStage","ElectricBuses_est"}.issubset(df_view.columns):
            stage = (df_view.groupby("AdoptionStage", as_index=False)["ElectricBuses_est"]
                     .sum().sort_values("ElectricBuses_est", ascending=False))
            fig_stage = px.bar(
                stage, x="AdoptionStage", y="ElectricBuses_est",
                title="Electric Buses by Adoption Stage (est.)",
                labels={"AdoptionStage":"Adoption Stage","ElectricBuses_est":"Electric Buses (est.)"}
            )
            fig_stage.update_layout(margin=dict(l=10,r=10,t=50,b=10))
            st.plotly_chart(fig_stage, use_container_width=True)
        else:
            st.info("Adoption stage or electric counts not available.")

    # KPI 3 — Mix Electric vs Diesel
    with row1_right:
        if total_buses > 0:
            mix = pd.DataFrame({"Type":["Electric","Diesel"],"Buses":[total_electric,total_diesel]})
            fig_pie = px.pie(mix, names="Type", values="Buses", hole=0.55, title="Electric vs Diesel (estimated)")
            fig_pie.update_traces(textposition="inside", textinfo="percent+label")
            fig_pie.update_layout(margin=dict(l=10,r=10,t=50,b=10))
            st.plotly_chart(fig_pie, use_container_width=True)
        else:
            st.info("No fleet size data.")

    # Row 2: Avg % Electric + Equity overview (NEW)
    row2_left, row2_right = st.columns(2)

    # KPI 2 — Avg % Electric by State
    with row2_left:
        if {"State","PercentFleetElectric"}.issubset(df_view.columns):
            avg_elec = (df_view.groupby("State", as_index=False)["PercentFleetElectric"]
                        .mean().sort_values("PercentFleetElectric", ascending=False))
            fig_avg = px.bar(
                avg_elec, x="State", y="PercentFleetElectric",
                title="Average % of Electric Buses by State",
                labels={"PercentFleetElectric":"Average % Electric"}
            )
            fig_avg.update_layout(margin=dict(l=10,r=10,t=50,b=10))
            st.plotly_chart(fig_avg, use_container_width=True)
        else:
            st.info("PercentFleetElectric not available.")

    # KPI 4 — Equity overview (NEW on Overview)
    with row2_right:
        if {"FRL_EligibilityPercent","PovertyRatePercent"}.issubset(df_view.columns):
            # Moyennes sur le périmètre filtré
            frl = df_view["FRL_EligibilityPercent"].mean()
            pov = df_view["PovertyRatePercent"].mean()
            eq_df = pd.DataFrame({
                "Indicator": ["FRL_EligibilityPercent","PovertyRatePercent"],
                "Percent": [frl, pov]
            })
            fig_eq = px.bar(
                eq_df, x="Indicator", y="Percent",
                title="Equity overview (averages on current selection)",
                labels={"Percent":"Percent (%)"}
            )
            fig_eq.update_layout(margin=dict(l=10,r=10,t=50,b=10), xaxis_title="")
            st.plotly_chart(fig_eq, use_container_width=True)
        else:
            st.info("Equity fields not available.")

# ===== Ranking =====
with tab_ranking:
    st.markdown('<div class="block">', unsafe_allow_html=True)
    colA, colB = st.columns(2)
    with colA:
        if {"State","ElectricBuses_est"}.issubset(df_view.columns):
            states_e = (df_view.groupby("State", as_index=False)["ElectricBuses_est"].sum()
                        .sort_values("ElectricBuses_est", ascending=False).head(top_n))
            fig_top_e = px.bar(
                states_e, x="ElectricBuses_est", y="State", orientation="h",
                title=f"Top {top_n} States — Total Electric Buses (est.)",
                labels={"ElectricBuses_est":"Electric Buses (est.)", "State":"State"}
            )
            fig_top_e.update_layout(margin=dict(l=10,r=10,t=50,b=10))
            st.plotly_chart(fig_top_e, use_container_width=True)
        else:
            st.info("Not enough data for ranking by electric buses.")
    with colB:
        if {"State","PercentFleetElectric"}.issubset(df_view.columns):
            states_p = (df_view.groupby("State", as_index=False)["PercentFleetElectric"].mean()
                        .sort_values("PercentFleetElectric", ascending=False).head(top_n))
            fig_top_p = px.bar(
                states_p, x="PercentFleetElectric", y="State", orientation="h",
                title=f"Top {top_n} States — Average % Electric",
                labels={"PercentFleetElectric":"Average % Electric", "State":"State"}
            )
            fig_top_p.update_layout(margin=dict(l=10,r=10,t=50,b=10))
            st.plotly_chart(fig_top_p, use_container_width=True)
        else:
            st.info("Not enough data for ranking by % electric.")
    st.markdown('</div>', unsafe_allow_html=True)

# ===== Equity by State =====
with tab_equity:
    st.markdown('<div class="block">', unsafe_allow_html=True)
    if {"State","FRL_EligibilityPercent","PovertyRatePercent"}.issubset(df_view.columns):
        equity = (df_view.groupby("State", as_index=False)[["FRL_EligibilityPercent","PovertyRatePercent"]]
                  .mean().sort_values("FRL_EligibilityPercent", ascending=False))
        equity_long = equity.melt(id_vars="State", var_name="Indicator", value_name="Percent")
        fig_equity = px.bar(
            equity_long, x="State", y="Percent", color="Indicator", barmode="group",
            title="Equity Indicators by State (averages)", labels={"Percent":"Percent (%)"}
        )
        fig_equity.update_layout(margin=dict(l=10,r=10,t=50,b=10), legend_title="")
        st.plotly_chart(fig_equity, use_container_width=True)
    else:
        st.info("Equity fields not available (need FRL_EligibilityPercent & PovertyRatePercent).")
    st.markdown('</div>', unsafe_allow_html=True)

# ===== Data & Export =====
with tab_data:
    st.markdown('<div class="block">', unsafe_allow_html=True)
    st.subheader("Data preview")
    show_cols = [c for c in [
        "State","District",
        "TotalNumberOfBuses","PercentFleetElectric",
        "ElectricBuses_est","DieselBuses_est",
        "FRL_EligibilityPercent","PovertyRatePercent",
        "AdoptionStage","OtherNotes"
    ] if c in df_view.columns]
    if show_data:
        st.dataframe(df_view[show_cols].head(1000), use_container_width=True)
    csv = df_view[show_cols].to_csv(index=False).encode("utf-8")
    st.download_button("Download filtered data (CSV)", data=csv, file_name="filtered_all_data.csv", mime="text/csv")
    with st.expander("Data dictionary & methodology"):
        st.markdown("""
- **State** / **District**: administrative identifiers (filters).
- **TotalNumberOfBuses**: fleet size (KPI calculations base).
- **PercentFleetElectric**: share of electric buses in a district (0–100).  
- **AdoptionStage** *(derived)*: Not Started (0%), Early (1–9%), Growing (10–24%), Moderate (25–49%), Advanced (50%+).
- **ElectricBuses_est** = Total × %Electric / 100 (estimated volume).
- **DieselBuses_est** = Total − Electric (estimated volume).
- **FRL_EligibilityPercent**: % of students eligible for free/reduced lunch (equity).
- **PovertyRatePercent**: % of population below the poverty line (equity).
        """)
