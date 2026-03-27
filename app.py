import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import io
import warnings
warnings.filterwarnings("ignore")

# ─────────────────────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="FCF & Earnings Quality Analyser",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─────────────────────────────────────────────────────────────
# CSS
# ─────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

.stApp { background:#0b1220; color:#e2e8f0; font-family:'Inter',sans-serif; }

.hero {
    background: linear-gradient(135deg,#0f1e38 0%,#162644 60%,#0f1e38 100%);
    border:1px solid rgba(99,179,237,0.22);
    border-radius:16px; padding:2rem 2.5rem; margin-bottom:1.5rem; text-align:center;
}
.hero h1 {
    background:linear-gradient(135deg,#63b3ed,#9f7aea,#68d391);
    -webkit-background-clip:text; -webkit-text-fill-color:transparent;
    font-size:2.1rem; font-weight:800; margin:0;
}
.hero p { color:#94a3b8; font-size:.95rem; margin:.4rem 0 0; }

.kpi {
    background:linear-gradient(135deg,#162644 0%,#0b1220 100%);
    border:1px solid rgba(99,179,237,0.15); border-radius:12px;
    padding:1.1rem 1.4rem; text-align:center; transition:.3s;
}
.kpi:hover { border-color:rgba(99,179,237,.4); transform:translateY(-2px); }
.kpi-val {
    font-size:1.9rem; font-weight:800;
    background:linear-gradient(135deg,#63b3ed,#9f7aea);
    -webkit-background-clip:text; -webkit-text-fill-color:transparent;
}
.kpi-lbl { color:#94a3b8; font-size:.74rem; text-transform:uppercase; letter-spacing:1px; margin-top:.25rem; }
.kpi-sub { font-size:.73rem; margin-top:.2rem; }
.pos { color:#68d391; } .neg { color:#fc8181; } .neu { color:#f6ad55; }

.sec {
    background:linear-gradient(90deg,rgba(99,179,237,.1),transparent);
    border-left:3px solid #63b3ed; padding:.7rem 1.1rem;
    margin:1.6rem 0 .9rem; border-radius:0 8px 8px 0;
}
.sec h3 { color:#bee3f8; font-size:1rem; font-weight:600; margin:0; }
.sec p  { color:#94a3b8; font-size:.78rem; margin:.15rem 0 0; }

.flag {
    border-radius:10px; padding:1rem 1.3rem; margin:.6rem 0;
    border:1px solid rgba(252,129,74,.35);
    background:linear-gradient(135deg,rgba(252,129,74,.07),rgba(154,52,18,.12));
}
.flag h4 { color:#fc8181; margin:0 0 .4rem; font-size:.92rem; }
.flag p  { color:#94a3b8; margin:0; font-size:.83rem; line-height:1.65; }

.good {
    border:1px solid rgba(104,211,145,.3);
    background:linear-gradient(135deg,rgba(104,211,145,.06),rgba(6,78,59,.1));
}
.good h4 { color:#68d391; }

.info-box {
    background:rgba(99,179,237,.07); border:1px solid rgba(99,179,237,.18);
    border-radius:9px; padding:.9rem 1.2rem; margin:.7rem 0;
    font-size:.86rem; line-height:1.7; color:#cbd5e0;
}
.info-box strong { color:#90cdf4; }

.metric-table { width:100%; border-collapse:collapse; font-size:.84rem; }
.metric-table th {
    background:#162644; color:#90cdf4; padding:.55rem .9rem;
    text-align:left; border-bottom:1px solid rgba(99,179,237,.2); font-weight:600;
}
.metric-table td { padding:.5rem .9rem; border-bottom:1px solid rgba(99,179,237,.08); color:#e2e8f0; }
.metric-table tr:hover td { background:rgba(99,179,237,.05); }

.upload-area {
    background:rgba(15,30,56,.6); border:2px dashed rgba(99,179,237,.3);
    border-radius:12px; padding:1.5rem; text-align:center; margin:.5rem 0;
}

div[data-testid="stTabs"] button {
    background:transparent !important; color:#94a3b8 !important;
    border:none !important; border-bottom:2px solid transparent !important;
    padding:.7rem 1.1rem !important; font-weight:500 !important;
}
div[data-testid="stTabs"] button[aria-selected="true"] {
    color:#90cdf4 !important; border-bottom:2px solid #63b3ed !important;
}
.stSidebar > div { background:#0f1e38; }
div[data-testid="stExpander"] { border:1px solid rgba(99,179,237,.15); border-radius:9px; }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────
CHART_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Inter", color="#e2e8f0", size=12),
    margin=dict(l=40, r=40, t=50, b=40),
    legend=dict(bgcolor="rgba(0,0,0,0)"),
)

def sc(fig, h=360):
    fig.update_layout(**CHART_LAYOUT, height=h)
    fig.update_xaxes(gridcolor="rgba(99,179,237,.07)", zerolinecolor="rgba(99,179,237,.07)")
    fig.update_yaxes(gridcolor="rgba(99,179,237,.07)", zerolinecolor="rgba(99,179,237,.07)")
    return fig

def fmt_m(v, decimals=1):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "N/A"
    if abs(v) >= 1000:
        return f"${v/1000:.{decimals}f}B"
    return f"${v:.0f}M"

def fmt_x(v):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "N/A"
    return f"{v:.1f}×"

def fmt_pct(v):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "N/A"
    return f"{v:.1f}%"

def safe_div(a, b):
    if b == 0 or b is None:
        return np.nan
    return a / b


# ─────────────────────────────────────────────────────────────
# CORE COMPUTATION ENGINE
# ─────────────────────────────────────────────────────────────
REQUIRED_ITEMS = [
    "Revenue", "Net Income", "Depreciation & Amortisation",
    "Stock-Based Compensation (non-cash)", "Increase in Accounts Receivable",
    "Increase in Inventories", "Increase in Accounts Payable",
    "Increase in Deferred Revenue", "Capital Expenditures",
    "Acquisitions (cash paid)", "Total Debt", "Cash & Equivalents",
    "Total Equity", "Total Assets", "Shares Outstanding (millions)", "Share Price"
]

def compute_all(df_raw: pd.DataFrame, firm_name: str = "Firm",
                justified_multiple: float = 25.0,
                acquired_rev_pct: float = 10.0) -> dict:
    """
    Given a DataFrame with columns [Item, FY 2025, FY 2024] (or similar),
    compute ALL metrics for Question 8.1 and 8.2.
    Returns a dict of scalar results keyed by metric name.
    """
    # Build lookup — normalise column names
    df = df_raw.copy()
    df.columns = [str(c).strip() for c in df.columns]
    item_col = df.columns[0]
    years = [c for c in df.columns if c != item_col]

    def get(item, year):
        row = df[df[item_col].str.strip() == item.strip()]
        if row.empty:
            return np.nan
        val = row.iloc[0][year]
        if isinstance(val, str):
            val = val.replace("$", "").replace(",", "").strip()
            if val in ("N/A", "n/a", "", "-", "–"):
                return np.nan
        try:
            return float(val)
        except Exception:
            return np.nan

    results = {"firm": firm_name, "years": years}

    for yr in years:
        p = yr  # period prefix
        rev        = get("Revenue", yr)
        ni         = get("Net Income", yr)
        da         = get("Depreciation & Amortisation", yr)
        sbc        = get("Stock-Based Compensation (non-cash)", yr)
        d_ar       = get("Increase in Accounts Receivable", yr)
        d_inv      = get("Increase in Inventories", yr)
        d_ap       = get("Increase in Accounts Payable", yr)
        d_dr       = get("Increase in Deferred Revenue", yr)
        capex      = get("Capital Expenditures", yr)
        acq        = get("Acquisitions (cash paid)", yr)
        debt       = get("Total Debt", yr)
        cash       = get("Cash & Equivalents", yr)
        equity     = get("Total Equity", yr)
        assets     = get("Total Assets", yr)
        shares     = get("Shares Outstanding (millions)", yr)
        price      = get("Share Price", yr)

        # 8.1a — CFO (indirect)
        cfo = ni + da + sbc - d_ar - d_inv + d_ap + d_dr
        cfo_adj_sbc = cfo - sbc  # SBC-adjusted CFO

        # 8.1b — FCFF
        fcff = cfo - capex
        fcff_incl_acq = cfo - capex - acq  # Including acquisitions

        # 8.1d — Adjusted Net Income
        adj_ni = ni - sbc
        sbc_pct_ni = safe_div(sbc, ni) * 100

        # 8.1e — Accrual Ratio
        accrual_num = ni - cfo
        accrual_ratio = safe_div(accrual_num, assets) * 100

        # 8.1f — Cash-to-Earnings
        c2e = safe_div(cfo, ni)
        c2e_adj = safe_div(cfo_adj_sbc, ni)

        # 8.2 — EV & valuation
        market_cap = shares * price if not (np.isnan(shares) or np.isnan(price)) else np.nan
        net_debt   = debt - cash
        ev         = market_cap + net_debt
        ev_fcff    = safe_div(ev, fcff)
        eps        = safe_div(ni, shares)
        pe_rep     = safe_div(price, eps)
        adj_eps    = safe_div(adj_ni, shares)
        pe_adj     = safe_div(price, adj_eps)

        # Implied fair value (using justified multiple from sidebar)
        implied_ev  = fcff * justified_multiple
        implied_eq  = implied_ev - net_debt
        implied_ps  = safe_div(implied_eq, shares)  # per share
        premium     = safe_div(price - implied_ps, implied_ps) * 100 if not np.isnan(implied_ps) else np.nan

        # CapEx as % of CFO
        capex_pct_cfo = safe_div(capex, cfo) * 100

        # Organic growth — only computable for latest year (uses acquired_rev_pct)
        acq_rev      = rev * (acquired_rev_pct / 100)
        organic_rev  = rev - acq_rev

        results[p] = dict(
            rev=rev, ni=ni, da=da, sbc=sbc,
            d_ar=d_ar, d_inv=d_inv, d_ap=d_ap, d_dr=d_dr,
            capex=capex, acq=acq, debt=debt, cash=cash,
            equity=equity, assets=assets, shares=shares, price=price,
            # Computed
            cfo=cfo, cfo_adj_sbc=cfo_adj_sbc,
            fcff=fcff, fcff_incl_acq=fcff_incl_acq,
            adj_ni=adj_ni, sbc_pct_ni=sbc_pct_ni,
            accrual_ratio=accrual_ratio,
            c2e=c2e, c2e_adj=c2e_adj,
            market_cap=market_cap, net_debt=net_debt, ev=ev,
            ev_fcff=ev_fcff, eps=eps, pe_rep=pe_rep,
            adj_eps=adj_eps, pe_adj=pe_adj,
            implied_ev=implied_ev, implied_eq=implied_eq,
            implied_ps=implied_ps, premium=premium,
            capex_pct_cfo=capex_pct_cfo,
            organic_rev=organic_rev, acq_rev=acq_rev,
        )

    # YoY deltas (latest vs prior)
    if len(years) >= 2:
        cur, prv = years[0], years[1]
        c, p2 = results[cur], results[prv]
        results["delta"] = {
            "rev_g":  safe_div(c["rev"] - p2["rev"], p2["rev"]) * 100,
            "cfo_g":  safe_div(c["cfo"] - p2["cfo"], p2["cfo"]) * 100,
            "fcff_g": safe_div(c["fcff"] - p2["fcff"], p2["fcff"]) * 100,
            "ni_g":   safe_div(c["ni"] - p2["ni"], p2["ni"]) * 100,
            # organic growth (need prior organic rev — use prior rev as proxy)
            "org_g":  safe_div(c["organic_rev"] - p2["rev"], p2["rev"]) * 100,
            # AR growth vs revenue growth
            "ar_g":   safe_div(c["d_ar"] - p2["d_ar"], p2["d_ar"]) * 100 if p2["d_ar"] != 0 else np.nan,
        }
    else:
        results["delta"] = {}

    results["justified_multiple"] = justified_multiple
    results["acquired_rev_pct"]   = acquired_rev_pct
    return results


# ─────────────────────────────────────────────────────────────
# DATA LOADING
# ─────────────────────────────────────────────────────────────
DEMO_DATA = {
    "Item": REQUIRED_ITEMS,
    "FY 2025": [5200, 780, 260, 390, 320, 180, 110, 200, 650, 400, 2000, 900, 3200, 7800, 600, 52],
    "FY 2024": [3900, 507, 195, 234, 156,  78,  72, 130, 390,   0, 1200, 600, 2600, 5400, 550, 38],
}

def load_excel(file_bytes) -> pd.DataFrame:
    xl = pd.read_excel(io.BytesIO(file_bytes), sheet_name=None)
    # Take first sheet
    first_sheet = list(xl.values())[0]
    return first_sheet


# ─────────────────────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 🏦 Firm Analysis Engine")
    st.caption("Upload one or more firm Excel files, or use the demo data.")

    uploaded_files = st.file_uploader(
        "Upload Excel File(s)",
        type=["xlsx", "xls"],
        accept_multiple_files=True,
        help="Each file should have columns: Item | FY YYYY | FY YYYY"
    )

    st.markdown("---")
    st.markdown("#### ⚙️ Valuation Assumptions")
    justified_multiple = st.slider("Justified EV/FCFF Multiple (×)", 10, 50, 25, 1,
                                   help="The sustainable multiple used to back-calculate implied fair value")
    acquired_rev_pct = st.slider("Estimated Acquired Revenue (%)", 0, 40, 10, 1,
                                 help="What % of latest year revenue came from acquisitions (to compute organic growth)")

    st.markdown("---")
    st.markdown("#### 📋 Required Excel Format")
    st.markdown("""
    Your Excel file needs **one sheet** with these exact row labels in the **first column**:
    """)
    for item in REQUIRED_ITEMS:
        st.caption(f"• {item}")

    # Download template
    template_df = pd.DataFrame({"Item": REQUIRED_ITEMS, "FY 2025": [""]*len(REQUIRED_ITEMS), "FY 2024": [""]*len(REQUIRED_ITEMS)})
    buf = io.BytesIO()
    template_df.to_excel(buf, index=False)
    st.download_button("⬇️ Download Blank Template", buf.getvalue(),
                       file_name="firm_template.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


# ─────────────────────────────────────────────────────────────
# LOAD DATA — demo or uploaded
# ─────────────────────────────────────────────────────────────
firms = {}

if uploaded_files:
    for f in uploaded_files:
        try:
            df_raw = load_excel(f.read())
            firm_name = f.name.replace(".xlsx", "").replace(".xls", "")
            firms[firm_name] = compute_all(df_raw, firm_name, justified_multiple, acquired_rev_pct)
        except Exception as e:
            st.sidebar.error(f"Error loading {f.name}: {e}")
else:
    demo_df = pd.DataFrame(DEMO_DATA)
    firms["VelocityTech Inc. (Demo)"] = compute_all(demo_df, "VelocityTech Inc. (Demo)", justified_multiple, acquired_rev_pct)

# Recompute when sliders change
for name, r in list(firms.items()):
    if "demo" in name.lower() or not uploaded_files:
        firms[name] = compute_all(pd.DataFrame(DEMO_DATA), name, justified_multiple, acquired_rev_pct)
    # For uploaded files we'd need to cache the raw df — handled via re-upload

firm_names = list(firms.keys())


# ─────────────────────────────────────────────────────────────
# HEADER
# ─────────────────────────────────────────────────────────────
st.markdown("""
<div class='hero'>
    <h1>📊 Free Cash Flow & Earnings Quality Analyser</h1>
    <p>Forensic analysis engine — Actual & Implied metrics from raw financials · CFO · FCFF · FCFE · Accruals · Valuation</p>
</div>
""", unsafe_allow_html=True)

if not uploaded_files:
    st.info("💡 **Demo Mode** — Using VelocityTech Inc. data from the assignment. Upload your own Excel file(s) from the sidebar to analyse any firm.", icon="ℹ️")

# Firm selector (if multiple uploaded)
if len(firm_names) > 1:
    selected_firm = st.selectbox("Select Firm to Analyse", firm_names)
else:
    selected_firm = firm_names[0]

res = firms[selected_firm]
years = res["years"]
cur_yr = years[0]
prv_yr = years[1] if len(years) > 1 else None
c = res[cur_yr]
p_data = res[prv_yr] if prv_yr else None
delta = res.get("delta", {})

st.markdown(f"<h3 style='color:#90cdf4;margin:0 0 .8rem'>🏢 {selected_firm}</h3>", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────
# KPI STRIP
# ─────────────────────────────────────────────────────────────
k1,k2,k3,k4,k5,k6,k7,k8 = st.columns(8)
kpis = [
    (k1, fmt_m(c["cfo"]),        "Cash Flow Ops",      f"SBC-adj: {fmt_m(c['cfo_adj_sbc'])}", "neu"),
    (k2, fmt_m(c["fcff"]),       "FCFF",               f"+Acq: {fmt_m(c['fcff_incl_acq'])}", "pos" if c["fcff"] > 0 else "neg"),
    (k3, fmt_m(c["adj_ni"]),     "Adj Net Income",     f"Reported: {fmt_m(c['ni'])}", "neu"),
    (k4, fmt_pct(c["sbc_pct_ni"]), "SBC / Net Income",f"SBC: {fmt_m(c['sbc'])}", "neg" if c["sbc_pct_ni"] > 30 else "neu"),
    (k5, fmt_x(c["c2e"]),        "Cash/Earnings",      f"SBC-adj: {fmt_x(c['c2e_adj'])}", "pos" if c["c2e"] and c["c2e"] >= 1 else "neg"),
    (k6, fmt_pct(c["accrual_ratio"]), "Accrual Ratio", "Negative = CFO > NI", "neu"),
    (k7, fmt_x(c["ev_fcff"]),    "EV / FCFF",          f"EV: {fmt_m(c['ev'])}", "neg" if c["ev_fcff"] and c["ev_fcff"] > 35 else "pos"),
    (k8, f"${c['implied_ps']:.2f}" if not np.isnan(c["implied_ps"]) else "N/A",
         "Implied Fair Value", f"Market: ${c['price']:.2f}", "neg" if c.get("premium",0) > 20 else "pos"),
]
for col, val, lbl, sub, cls in kpis:
    with col:
        st.markdown(f"<div class='kpi'><div class='kpi-val'>{val}</div><div class='kpi-lbl'>{lbl}</div><div class='kpi-sub {cls}'>{sub}</div></div>", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────
# TABS
# ─────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "💰 Cash Flow Analysis",
    "📐 Earnings Quality",
    "📈 Valuation",
    "🚨 Red Flag Summary",
    "📋 Raw Data & Export"
])


# ══════════════════════════════════════════════════════════════
# TAB 1 — CASH FLOW ANALYSIS
# ══════════════════════════════════════════════════════════════
with tab1:
    st.markdown("<div class='sec'><h3>💰 Cash Flow from Operations — Indirect Method</h3><p>Build-up from Net Income to CFO</p></div>", unsafe_allow_html=True)

    # CFO waterfall
    def cfo_waterfall(data, yr_label):
        labels = ["Net Income","+ D&A","+ SBC","− ΔA/R","− ΔInv","+ ΔA/P","+ ΔDef Rev","= CFO"]
        values = [
            data["ni"],
            data["da"],
            data["sbc"],
            -data["d_ar"],
            -data["d_inv"],
            data["d_ap"],
            data["d_dr"],
            data["cfo"],
        ]
        measures = ["absolute","relative","relative","relative","relative","relative","relative","total"]
        colors = ["#63b3ed","#68d391","#f6ad55","#fc8181","#fc8181","#68d391","#68d391","#9f7aea"]
        fig = go.Figure(go.Waterfall(
            orientation="v", measure=measures,
            x=labels, y=values,
            connector=dict(line=dict(color="rgba(99,179,237,.3)", width=1)),
            increasing=dict(marker_color="#68d391"),
            decreasing=dict(marker_color="#fc8181"),
            totals=dict(marker_color="#9f7aea"),
            text=[f"${v:.0f}M" for v in values],
            textposition="outside",
        ))
        fig.update_layout(title=f"CFO Bridge — {yr_label}", showlegend=False)
        return sc(fig, 400)

    if prv_yr:
        c1, c2 = st.columns(2)
        with c1: st.plotly_chart(cfo_waterfall(c, cur_yr), use_container_width=True)
        with c2: st.plotly_chart(cfo_waterfall(p_data, prv_yr), use_container_width=True)
    else:
        st.plotly_chart(cfo_waterfall(c, cur_yr), use_container_width=True)

    # CFO detailed table
    rows = [
        ("Net Income", c["ni"], p_data["ni"] if p_data else None, "black"),
        ("Add: Depreciation & Amortisation", c["da"], p_data["da"] if p_data else None, "green"),
        ("Add: Stock-Based Compensation", c["sbc"], p_data["sbc"] if p_data else None, "green"),
        ("Less: Increase in Accounts Receivable", -c["d_ar"], -p_data["d_ar"] if p_data else None, "red"),
        ("Less: Increase in Inventories", -c["d_inv"], -p_data["d_inv"] if p_data else None, "red"),
        ("Add: Increase in Accounts Payable", c["d_ap"], p_data["d_ap"] if p_data else None, "green"),
        ("Add: Increase in Deferred Revenue", c["d_dr"], p_data["d_dr"] if p_data else None, "green"),
        ("= Cash Flow from Operations (CFO)", c["cfo"], p_data["cfo"] if p_data else None, "total"),
        ("Less: SBC (economic cost)", -c["sbc"], -p_data["sbc"] if p_data else None, "red"),
        ("= SBC-Adjusted CFO", c["cfo_adj_sbc"], p_data["cfo_adj_sbc"] if p_data else None, "total"),
    ]
    color_map = {"black":"#e2e8f0","green":"#68d391","red":"#fc8181","total":"#90cdf4"}
    html = "<table class='metric-table'><tr><th>Line Item</th>"
    for yr in years: html += f"<th>{yr} ($M)</th>"
    html += "<th>YoY Δ</th></tr>"
    for lbl, v_cur, v_prv, clr in rows:
        bold = " font-weight:700;" if "=" in lbl else ""
        yoy = ""
        if v_prv is not None and v_prv != 0 and not np.isnan(v_prv):
            pct = (v_cur - v_prv) / abs(v_prv) * 100
            yoy = f"<span class='{'pos' if pct >= 0 else 'neg'}'>{'+' if pct >= 0 else ''}{pct:.1f}%</span>"
        html += f"<tr><td style='color:{color_map[clr]};{bold}'>{lbl}</td>"
        html += f"<td style='{bold}'>{v_cur:,.0f}</td>"
        if v_prv is not None: html += f"<td style='{bold}'>{v_prv:,.0f}</td>"
        html += f"<td>{yoy}</td></tr>"
    html += "</table>"
    st.markdown(html, unsafe_allow_html=True)

    # FCFF & FCFE
    st.markdown("<div class='sec'><h3>🏗️ FCFF & FCFE</h3><p>Free Cash Flow to Firm and Free Cash Flow to Equity</p></div>", unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    with c1:
        rows2 = [
            ("Cash Flow from Operations", c["cfo"], p_data["cfo"] if p_data else None),
            ("Less: Capital Expenditures", -c["capex"], -p_data["capex"] if p_data else None),
            ("= FCFF", c["fcff"], p_data["fcff"] if p_data else None),
            ("Less: Acquisitions (cash paid)", -c["acq"], -p_data["acq"] if p_data else None),
            ("= FCFF incl. Acquisitions", c["fcff_incl_acq"], p_data["fcff_incl_acq"] if p_data else None),
        ]
        h = "<table class='metric-table'><tr><th>Item</th>"
        for yr in years: h += f"<th>{yr} ($M)</th>"
        h += "</tr>"
        for lbl, v1, v2 in rows2:
            bold = " font-weight:700;" if "=" in lbl else ""
            h += f"<tr><td style='{bold}'>{lbl}</td><td style='{bold}'>{v1:,.0f}</td>"
            if v2 is not None: h += f"<td style='{bold}'>{v2:,.0f}</td>"
            h += "</tr>"
        h += "</table>"
        st.markdown(h, unsafe_allow_html=True)

    with c2:
        net_borrow = c["debt"] - (p_data["debt"] if p_data else 0)
        fcfe = c["fcff"] + net_borrow
        h2 = "<table class='metric-table'><tr><th>Item</th><th>Value ($M)</th></tr>"
        h2 += f"<tr><td>FCFF</td><td>{c['fcff']:,.0f}</td></tr>"
        h2 += f"<tr><td>Net Borrowing (ΔTotal Debt)</td><td>+{net_borrow:,.0f}</td></tr>"
        h2 += f"<tr><td style='font-weight:700;color:#90cdf4'>= FCFE</td><td style='font-weight:700;color:#90cdf4'>{fcfe:,.0f}</td></tr>"
        h2 += f"<tr><td>CapEx as % of CFO</td><td>{fmt_pct(c['capex_pct_cfo'])}</td></tr>"
        h2 += "</table>"
        st.markdown(h2, unsafe_allow_html=True)

    # Bar chart — CFO vs FCFF vs NI comparison
    st.markdown("<div class='sec'><h3>📊 CFO / FCFF / Net Income Comparison</h3></div>", unsafe_allow_html=True)

    metrics = ["CFO", "SBC-Adj CFO", "FCFF", "FCFF incl. Acq", "Reported NI", "Adj NI"]
    if prv_yr:
        fig = go.Figure()
        cur_vals = [c["cfo"], c["cfo_adj_sbc"], c["fcff"], c["fcff_incl_acq"], c["ni"], c["adj_ni"]]
        prv_vals = [p_data["cfo"], p_data["cfo_adj_sbc"], p_data["fcff"], p_data["fcff_incl_acq"], p_data["ni"], p_data["adj_ni"]]
        fig.add_trace(go.Bar(name=cur_yr, x=metrics, y=cur_vals, marker_color="#63b3ed",
                             text=[f"${v:.0f}M" for v in cur_vals], textposition="outside"))
        fig.add_trace(go.Bar(name=prv_yr, x=metrics, y=prv_vals, marker_color="#9f7aea", opacity=.75,
                             text=[f"${v:.0f}M" for v in prv_vals], textposition="outside"))
        fig.update_layout(title="Key Cash Flow & Earnings Metrics by Year", barmode="group")
        st.plotly_chart(sc(fig, 400), use_container_width=True)
    else:
        vals = [c["cfo"], c["cfo_adj_sbc"], c["fcff"], c["fcff_incl_acq"], c["ni"], c["adj_ni"]]
        fig = go.Figure(go.Bar(x=metrics, y=vals, marker_color="#63b3ed",
                               text=[f"${v:.0f}M" for v in vals], textposition="outside"))
        fig.update_layout(title="Key Cash Flow & Earnings Metrics")
        st.plotly_chart(sc(fig, 380), use_container_width=True)

    st.markdown(f"""<div class='info-box'>
    <strong>📖 CFO Interpretation:</strong> Reported CFO of <strong>{fmt_m(c['cfo'])}</strong> includes 
    <strong>{fmt_m(c['sbc'])}</strong> of non-cash SBC add-back — a real economic cost borne by shareholders. 
    Stripping SBC yields SBC-adjusted CFO of <strong>{fmt_m(c['cfo_adj_sbc'])}</strong>. 
    CapEx consumed <strong>{fmt_pct(c['capex_pct_cfo'])}</strong> of CFO, leaving FCFF of <strong>{fmt_m(c['fcff'])}</strong>.
    Including the <strong>{fmt_m(c['acq'])}</strong> acquisition, capital-deployment-adjusted FCFF falls to <strong>{fmt_m(c['fcff_incl_acq'])}</strong>.
    </div>""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
# TAB 2 — EARNINGS QUALITY
# ══════════════════════════════════════════════════════════════
with tab2:
    st.markdown("<div class='sec'><h3>📐 Earnings Quality Metrics</h3><p>Accrual Ratio · Cash-to-Earnings · SBC Burden · AR vs Revenue Growth</p></div>", unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### 📋 Adjusted Net Income")
        rows = [
            ("Reported Net Income", c["ni"], p_data["ni"] if p_data else None),
            ("Less: Stock-Based Compensation", -c["sbc"], -p_data["sbc"] if p_data else None),
            ("= Adjusted Net Income", c["adj_ni"], p_data["adj_ni"] if p_data else None),
            ("SBC as % of Reported NI", c["sbc_pct_ni"], p_data["sbc_pct_ni"] if p_data else None),
        ]
        h = "<table class='metric-table'><tr><th>Item</th>"
        for yr in years: h += f"<th>{yr}</th>"
        h += "</tr>"
        for lbl, v1, v2 in rows:
            bold = " font-weight:700;" if "=" in lbl else ""
            fmtv = lambda v: f"{v:.1f}%" if "%" in lbl else f"${v:,.0f}M"
            h += f"<tr><td style='{bold}'>{lbl}</td><td style='{bold}'>{fmtv(v1)}</td>"
            if v2 is not None: h += f"<td style='{bold}'>{fmtv(v2)}</td>"
            h += "</tr>"
        h += "</table>"
        st.markdown(h, unsafe_allow_html=True)

    with c2:
        st.markdown("#### 📋 Accrual Ratio & Cash-to-Earnings")
        rows2 = [
            ("Net Income ($M)", c["ni"], p_data["ni"] if p_data else None, False),
            ("CFO ($M)", c["cfo"], p_data["cfo"] if p_data else None, False),
            ("NI − CFO ($M)", c["ni"] - c["cfo"], (p_data["ni"] - p_data["cfo"]) if p_data else None, False),
            ("Total Assets ($M)", c["assets"], p_data["assets"] if p_data else None, False),
            ("Accrual Ratio", c["accrual_ratio"], p_data["accrual_ratio"] if p_data else None, True),
            ("Cash-to-Earnings (Reported)", c["c2e"], p_data["c2e"] if p_data else None, True),
            ("Cash-to-Earnings (SBC-Adj)", c["c2e_adj"], p_data["c2e_adj"] if p_data else None, True),
        ]
        h = "<table class='metric-table'><tr><th>Metric</th>"
        for yr in years: h += f"<th>{yr}</th>"
        h += "</tr>"
        for lbl, v1, v2, is_ratio in rows2:
            fmtv = lambda v: (fmt_pct(v) if "Accrual" in lbl else (fmt_x(v) if is_ratio else f"${v:,.0f}M"))
            bold = " font-weight:700;" if "Ratio" in lbl or "Earn" in lbl else ""
            h += f"<tr><td style='{bold}'>{lbl}</td><td style='{bold}'>{fmtv(v1)}</td>"
            if v2 is not None: h += f"<td style='{bold}'>{fmtv(v2)}</td>"
            h += "</tr>"
        h += "</table>"
        st.markdown(h, unsafe_allow_html=True)

    # Visual gauges
    st.markdown("<div class='sec'><h3>🎯 Earnings Quality Gauges</h3></div>", unsafe_allow_html=True)

    g1, g2, g3 = st.columns(3)

    def gauge(val, title, low_good, rng, suffix=""):
        if np.isnan(val): return go.Figure()
        lo, hi = rng
        if low_good:
            col = "#68d391" if val < (lo+hi)/3 else "#f6ad55" if val < 2*(lo+hi)/3 else "#fc8181"
        else:
            col = "#fc8181" if val < (lo+hi)/3 else "#f6ad55" if val < 2*(lo+hi)/3 else "#68d391"
        fig = go.Figure(go.Indicator(
            mode="gauge+number",
            value=val,
            number={"suffix": suffix, "font": {"size": 30, "color": col}},
            title={"text": title, "font": {"size": 13, "color": "#e2e8f0"}},
            gauge=dict(
                axis=dict(range=[lo, hi], tickcolor="#475569"),
                bar=dict(color=col),
                bgcolor="rgba(0,0,0,0)",
                steps=[dict(range=[lo, hi], color="rgba(99,179,237,.06)")],
            )
        ))
        return sc(fig, 260)

    with g1:
        st.plotly_chart(gauge(c["sbc_pct_ni"], "SBC as % of Net Income", True, [0, 80], "%"), use_container_width=True)
        st.caption("⚠️ >30% = earnings quality concern")
    with g2:
        val = c["c2e"] if not np.isnan(c["c2e"]) else 0
        st.plotly_chart(gauge(val, "Cash-to-Earnings Ratio", False, [0, 3], "×"), use_container_width=True)
        st.caption("✅ >1.0× is healthy | ⚠️ <1.0× is a red flag")
    with g3:
        ar = abs(c["accrual_ratio"]) if not np.isnan(c["accrual_ratio"]) else 0
        st.plotly_chart(gauge(ar, "Abs. Accrual Ratio", True, [0, 20], "%"), use_container_width=True)
        st.caption("✅ Closer to 0% = higher earnings quality")

    # SBC trend
    if prv_yr:
        st.markdown("<div class='sec'><h3>📊 SBC Burden & Revenue vs AR Growth</h3></div>", unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        with c1:
            fig = go.Figure()
            fig.add_trace(go.Bar(name="Reported NI", x=years, y=[c["ni"], p_data["ni"]], marker_color="#63b3ed"))
            fig.add_trace(go.Bar(name="SBC", x=years, y=[c["sbc"], p_data["sbc"]], marker_color="#fc8181"))
            fig.add_trace(go.Bar(name="Adjusted NI", x=years, y=[c["adj_ni"], p_data["adj_ni"]], marker_color="#68d391"))
            fig.update_layout(title="Net Income vs SBC Burden", barmode="group")
            st.plotly_chart(sc(fig, 360), use_container_width=True)
        with c2:
            rev_g = delta.get("rev_g", 0)
            ar_g  = delta.get("ar_g", 0)
            if not np.isnan(ar_g):
                fig = go.Figure(go.Bar(
                    x=["Revenue Growth", "Δ Accounts Receivable Growth"],
                    y=[rev_g, ar_g],
                    marker_color=["#63b3ed", "#fc8181" if ar_g > rev_g else "#68d391"],
                    text=[f"{rev_g:.1f}%", f"{ar_g:.1f}%"],
                    textposition="outside"
                ))
                fig.update_layout(title="Revenue Growth vs AR Growth (YoY %)", yaxis_title="%")
                st.plotly_chart(sc(fig, 360), use_container_width=True)
            else:
                st.info("AR growth comparison requires two years of data.")

    st.markdown(f"""<div class='info-box'>
    <strong>📖 Earnings Quality Interpretation:</strong> 
    SBC represents <strong>{fmt_pct(c['sbc_pct_ni'])}</strong> of reported net income — 
    {'a severe dilution concern' if c['sbc_pct_ni'] > 40 else 'elevated'} for shareholders. 
    The reported Cash-to-Earnings ratio of <strong>{fmt_x(c['c2e'])}</strong> appears healthy, 
    but once SBC is stripped, it drops to <strong>{fmt_x(c['c2e_adj'])}</strong> — 
    {'barely above 1×, offering little comfort' if c['c2e_adj'] and c['c2e_adj'] < 1.2 else 'still reasonable'}.
    The accrual ratio of <strong>{fmt_pct(c['accrual_ratio'])}</strong> is negative (CFO > NI), 
    but is distorted by SBC as a non-cash add-back.
    </div>""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
# TAB 3 — VALUATION
# ══════════════════════════════════════════════════════════════
with tab3:
    st.markdown("<div class='sec'><h3>📈 Valuation Analysis — Actual vs Implied</h3><p>EV/FCFF · P/E Reported vs SBC-Adjusted · Organic Growth · Implied Fair Value</p></div>", unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### Enterprise Value Build-Up")
        ev_rows = [
            ("Market Cap (Shares × Price)", c["market_cap"]),
            ("+ Total Debt", c["debt"]),
            ("− Cash & Equivalents", -c["cash"]),
            ("= Enterprise Value (EV)", c["ev"]),
            ("FCFF", c["fcff"]),
            ("EV / FCFF Multiple", c["ev_fcff"]),
        ]
        h = "<table class='metric-table'><tr><th>Item</th><th>Value</th></tr>"
        for lbl, v in ev_rows:
            bold = " font-weight:700;" if "=" in lbl or "EV /" in lbl else ""
            fmtv = fmt_x(v) if "Multiple" in lbl else fmt_m(v)
            h += f"<tr><td style='{bold}'>{lbl}</td><td style='{bold}'>{fmtv}</td></tr>"
        h += "</table>"
        st.markdown(h, unsafe_allow_html=True)

    with c2:
        st.markdown("#### P/E Analysis — Reported vs SBC-Adjusted")
        pe_rows = [
            ("Reported Net Income ($M)", c["ni"], c["adj_ni"]),
            ("EPS ($)", c["eps"], c["adj_eps"]),
            ("Share Price ($)", c["price"], c["price"]),
            ("P/E Ratio", c["pe_rep"], c["pe_adj"]),
        ]
        h = "<table class='metric-table'><tr><th>Metric</th><th>Reported</th><th>SBC-Adjusted</th></tr>"
        for lbl, v1, v2 in pe_rows:
            bold = " font-weight:700;" if "P/E" in lbl else ""
            def fv(v):
                if "EPS" in lbl: return f"${v:.2f}"
                if "Price" in lbl: return f"${v:.2f}"
                if "P/E" in lbl: return fmt_x(v)
                return fmt_m(v)
            h += f"<tr><td style='{bold}'>{lbl}</td><td style='{bold}'>{fv(v1)}</td><td style='color:#fc8181;{bold}'>{fv(v2)}</td></tr>"
        h += "</table>"
        st.markdown(h, unsafe_allow_html=True)

    # Implied Fair Value
    st.markdown("<div class='sec'><h3>🎯 Implied Fair Value vs Market Price</h3><p>Using the justified EV/FCFF multiple set in the sidebar</p></div>", unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    with c1:
        iv_rows = [
            ("FCFF ($M)", c["fcff"]),
            (f"Justified EV/FCFF Multiple ({res['justified_multiple']}×)", res["justified_multiple"]),
            ("= Implied Enterprise Value ($M)", c["implied_ev"]),
            ("Less: Net Debt ($M)", -(c["net_debt"])),
            ("= Implied Equity Value ($M)", c["implied_eq"]),
            ("÷ Shares Outstanding (M)", c["shares"]),
            ("= Implied Fair Value per Share ($)", c["implied_ps"]),
            ("Current Market Price ($)", c["price"]),
            (f"Premium / (Discount)", c.get("premium", np.nan)),
        ]
        h = "<table class='metric-table'><tr><th>Step</th><th>Value</th></tr>"
        for lbl, v in iv_rows:
            bold = " font-weight:700;" if "=" in lbl or "Premium" in lbl else ""
            if "Premium" in lbl or "Discount" in lbl:
                prem = c.get("premium", np.nan)
                cls = "color:#fc8181" if prem > 0 else "color:#68d391"
                fmtv = f"<span style='{cls}'>{'+' if prem > 0 else ''}{prem:.1f}% {'OVERVALUED' if prem > 0 else 'UNDERVALUED'}</span>"
            elif "Multiple" in lbl:
                fmtv = f"{v:.0f}×"
            elif "Shares" in lbl:
                fmtv = f"{v:.0f}M"
            elif "per Share" in lbl or "Price" in lbl:
                fmtv = f"${v:.2f}"
            else:
                fmtv = fmt_m(v)
            h += f"<tr><td style='{bold}'>{lbl}</td><td style='{bold}'>{fmtv}</td></tr>"
        h += "</table>"
        st.markdown(h, unsafe_allow_html=True)

    with c2:
        # Price vs implied bar
        price_bar = go.Figure(go.Bar(
            x=["Market Price", "Implied Fair Value"],
            y=[c["price"], c["implied_ps"] if not np.isnan(c["implied_ps"]) else 0],
            marker_color=["#fc8181", "#68d391"],
            text=[f"${c['price']:.2f}", f"${c['implied_ps']:.2f}" if not np.isnan(c["implied_ps"]) else "N/A"],
            textposition="outside"
        ))
        price_bar.update_layout(title=f"Market Price vs Implied Fair Value ({res['justified_multiple']}× justified)", yaxis_title="$ per Share")
        st.plotly_chart(sc(price_bar, 360), use_container_width=True)

    # Organic revenue
    st.markdown("<div class='sec'><h3>🌱 Organic vs Reported Revenue Growth</h3></div>", unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    with c1:
        org_rows = [
            ("Reported Revenue ($M)", c["rev"]),
            (f"Less: Acquired Revenue ({res['acquired_rev_pct']:.0f}% assumed) ($M)", -c["acq_rev"]),
            ("= Organic Revenue ($M)", c["organic_rev"]),
            ("Prior Year Revenue ($M)", p_data["rev"] if p_data else np.nan),
            ("Organic Revenue Growth Rate", delta.get("org_g", np.nan)),
            ("Reported Revenue Growth Rate", delta.get("rev_g", np.nan)),
        ]
        h = "<table class='metric-table'><tr><th>Item</th><th>Value</th></tr>"
        for lbl, v in org_rows:
            bold = " font-weight:700;" if "=" in lbl or "Rate" in lbl else ""
            fmtv = fmt_pct(v) if "Rate" in lbl else fmt_m(v)
            h += f"<tr><td style='{bold}'>{lbl}</td><td style='{bold}'>{fmtv}</td></tr>"
        h += "</table>"
        st.markdown(h, unsafe_allow_html=True)

    with c2:
        if prv_yr:
            fig = go.Figure()
            fig.add_trace(go.Bar(x=["Reported Growth", "Organic Growth"],
                                 y=[delta.get("rev_g", 0), delta.get("org_g", 0)],
                                 marker_color=["#f6ad55", "#63b3ed"],
                                 text=[f"{delta.get('rev_g',0):.1f}%", f"{delta.get('org_g',0):.1f}%"],
                                 textposition="outside"))
            fig.update_layout(title="Reported vs Organic Revenue Growth Rate", yaxis_title="%")
            st.plotly_chart(sc(fig, 320), use_container_width=True)

    # Sensitivity table: different justified multiples
    st.markdown("<div class='sec'><h3>📊 Sensitivity: Implied Share Price vs EV/FCFF Multiple</h3></div>", unsafe_allow_html=True)
    multiples = [10, 15, 20, 25, 30, 35, 40, 50]
    sens_data = []
    for m in multiples:
        imp_ev = c["fcff"] * m
        imp_eq = imp_ev - c["net_debt"]
        imp_ps = imp_eq / c["shares"] if c["shares"] else np.nan
        prem   = (c["price"] - imp_ps) / imp_ps * 100 if not np.isnan(imp_ps) and imp_ps > 0 else np.nan
        sens_data.append({"EV/FCFF Multiple": f"{m}×", "Implied EV ($M)": f"${imp_ev:,.0f}M",
                           "Implied Price/Share": f"${imp_ps:.2f}" if not np.isnan(imp_ps) else "N/A",
                           "Premium/(Discount) vs Market": f"{'+' if prem > 0 else ''}{prem:.1f}%" if not np.isnan(prem) else "N/A"})
    sens_df = pd.DataFrame(sens_data)

    h = "<table class='metric-table'><tr>"
    for col in sens_df.columns: h += f"<th>{col}</th>"
    h += "</tr>"
    for _, row in sens_df.iterrows():
        prem_val = row["Premium/(Discount) vs Market"]
        is_over  = prem_val.startswith("+") if isinstance(prem_val, str) else True
        h += "<tr>"
        for col_name, val in row.items():
            if "Premium" in col_name:
                clr = "color:#fc8181" if is_over else "color:#68d391"
                h += f"<td style='{clr};font-weight:600'>{val}</td>"
            elif "Multiple" in col_name and val == f"{res['justified_multiple']}×":
                h += f"<td style='color:#f6ad55;font-weight:700'>{val} ← used</td>"
            else:
                h += f"<td>{val}</td>"
        h += "</tr>"
    h += "</table>"
    st.markdown(h, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
# TAB 4 — RED FLAGS
# ══════════════════════════════════════════════════════════════
with tab4:
    st.markdown("<div class='sec'><h3>🚨 Red Flag Summary — Forensic Earnings Analysis</h3><p>Auto-generated based on computed metrics</p></div>", unsafe_allow_html=True)

    flags = []

    # Flag 1: SBC > 30% of NI
    if c["sbc_pct_ni"] > 30:
        flags.append(("🔴 SBC Burden — Earnings Overstated", "red",
            f"SBC of {fmt_m(c['sbc'])} equals {fmt_pct(c['sbc_pct_ni'])} of reported net income ({fmt_m(c['ni'])}). "
            f"SBC-adjusted net income is only {fmt_m(c['adj_ni'])} — a real economic cost GAAP ignores. "
            f"{'This worsened from ' + fmt_pct(p_data['sbc_pct_ni']) + ' in ' + prv_yr if p_data else ''}"))

    # Flag 2: AR growing faster than revenue
    if not np.isnan(delta.get("ar_g", np.nan)) and not np.isnan(delta.get("rev_g", np.nan)):
        if delta["ar_g"] > delta["rev_g"] * 1.3:
            flags.append(("🔴 Accounts Receivable Growing Faster Than Revenue", "red",
                f"Revenue grew {fmt_pct(delta['rev_g'])} YoY, but the increment in A/R grew {fmt_pct(delta['ar_g'])}. "
                f"An increasing share of revenue was recognised before cash collection — signal of aggressive revenue recognition "
                f"or deteriorating customer credit quality. Net cash-collection gap widened to {fmt_m(c['d_ar'] - c['d_dr'])}."))

    # Flag 3: EV/FCFF > 35×
    if not np.isnan(c["ev_fcff"]) and c["ev_fcff"] > 35:
        flags.append(("🔴 Extreme EV/FCFF Multiple — Severe Overvaluation Risk", "red",
            f"EV/FCFF of {fmt_x(c['ev_fcff'])} implies investors are paying ${c['ev_fcff']:.2f} for every $1 of free cash. "
            f"Even rapidly growing tech companies rarely sustain EV/FCFF above 30–35×. "
            f"At a justified {res['justified_multiple']}× multiple, implied fair value is ${c['implied_ps']:.2f}/share — "
            f"{fmt_pct(abs(c.get('premium', 0)))} {'below' if c.get('premium', 0) > 0 else 'above'} the current ${c['price']:.2f}."))

    # Flag 4: SBC-adjusted P/E > 60×
    if not np.isnan(c["pe_adj"]) and c["pe_adj"] > 60:
        flags.append(("🔴 SBC-Adjusted P/E Extremely High", "red",
            f"Reported P/E of {fmt_x(c['pe_rep'])} doubles to {fmt_x(c['pe_adj'])} once SBC is treated as a cost. "
            f"At {fmt_x(c['pe_adj'])} SBC-adjusted earnings, the valuation offers no margin of safety relative to peer-group P/Es of 30–40×."))

    # Flag 5: Organic growth materially below reported
    if not np.isnan(delta.get("org_g", np.nan)) and not np.isnan(delta.get("rev_g", np.nan)):
        inorganic_ppts = delta["rev_g"] - delta["org_g"]
        if inorganic_ppts > 5:
            flags.append(("🟡 Inorganic Revenue Inflation", "yellow",
                f"Reported revenue growth of {fmt_pct(delta['rev_g'])} includes ~{fmt_pct(inorganic_ppts)} of acquisition-driven growth. "
                f"Organic growth is only {fmt_pct(delta['org_g'])}. The market may be extrapolating headline growth "
                f"into perpetuity — a risk if acquisition pace slows."))

    # Flag 6: C2E declining
    if p_data and not np.isnan(c["c2e"]) and not np.isnan(p_data["c2e"]):
        if c["c2e"] < p_data["c2e"] and c["c2e_adj"] < 1.2:
            flags.append(("🟡 Cash-to-Earnings Ratio Deteriorating", "yellow",
                f"Reported C/E fell from {fmt_x(p_data['c2e'])} to {fmt_x(c['c2e'])}. "
                f"SBC-adjusted C/E is only {fmt_x(c['c2e_adj'])} — barely above 1×. "
                f"CFO and adjusted earnings are nearly one-for-one, providing limited earnings quality comfort."))

    # Good signals
    good_flags = []
    if c["c2e"] and c["c2e"] >= 1.5:
        good_flags.append(("✅ Strong Reported Cash-to-Earnings",
            f"C/E ratio of {fmt_x(c['c2e'])} confirms that CFO substantially exceeds reported net income on a headline basis."))
    if c["accrual_ratio"] and c["accrual_ratio"] < 0:
        good_flags.append(("✅ Negative Accrual Ratio",
            f"CFO ({fmt_m(c['cfo'])}) exceeds net income ({fmt_m(c['ni'])}), superficially suggesting high earnings quality (though note SBC distortion)."))
    if c["fcff"] and c["fcff"] > 0:
        good_flags.append(("✅ Positive FCFF",
            f"FCFF of {fmt_m(c['fcff'])} confirms the firm generates free cash after capital expenditures."))

    if not flags and not good_flags:
        st.success("No major red flags detected based on the configured thresholds. Review individual tabs for detailed metrics.")
    else:
        if flags:
            st.markdown(f"#### 🚨 {len(flags)} Risk Signal{'s' if len(flags) > 1 else ''} Detected")
            for title, sev, desc in flags:
                st.markdown(f"<div class='flag'><h4>{title}</h4><p>{desc}</p></div>", unsafe_allow_html=True)
        if good_flags:
            st.markdown("#### ✅ Positive Signals")
            for title, desc in good_flags:
                st.markdown(f"<div class='flag good'><h4>{title}</h4><p>{desc}</p></div>", unsafe_allow_html=True)

    # Summary scorecard
    st.markdown("<div class='sec'><h3>📊 Overall Assessment Scorecard</h3></div>", unsafe_allow_html=True)

    scorecard = [
        ("CFO ($M)", fmt_m(c["cfo"]), "Neutral (SBC-inflated)"),
        ("FCFF ($M)", fmt_m(c["fcff"]), "Modest"),
        ("Adj Net Income ($M)", fmt_m(c["adj_ni"]), "🔴 50% haircut from reported NI" if c["sbc_pct_ni"] > 40 else "Acceptable"),
        ("Accrual Ratio", fmt_pct(c["accrual_ratio"]), "Neutral (SBC-distorted)"),
        ("Cash-to-Earnings", fmt_x(c["c2e"]), "Deteriorating" if (p_data and c["c2e"] < p_data["c2e"]) else "Stable"),
        ("Organic Revenue Growth", fmt_pct(delta.get("org_g", np.nan)), "Solid but below headline" if not np.isnan(delta.get("org_g", np.nan)) else "N/A (single year)"),
        ("Reported P/E", fmt_x(c["pe_rep"]), "🔴 Rich" if c["pe_rep"] and c["pe_rep"] > 35 else "Acceptable"),
        ("SBC-Adjusted P/E", fmt_x(c["pe_adj"]), "🔴 Extreme" if c["pe_adj"] and c["pe_adj"] > 60 else "Elevated"),
        ("EV / FCFF", fmt_x(c["ev_fcff"]), "🔴 Severely Overvalued" if c["ev_fcff"] and c["ev_fcff"] > 40 else "Elevated"),
        ("Implied Fair Value/Share", f"${c['implied_ps']:.2f}" if not np.isnan(c["implied_ps"]) else "N/A",
         f"🔴 {fmt_pct(c.get('premium',0))} below market price" if c.get("premium", 0) > 20 else "Reasonable"),
    ]
    h = "<table class='metric-table'><tr><th>Metric</th><th>Value</th><th>Signal</th></tr>"
    for lbl, v, sig in scorecard:
        clr = "color:#fc8181" if "🔴" in sig else "color:#68d391" if "✅" in sig else "color:#f6ad55"
        h += f"<tr><td>{lbl}</td><td style='font-weight:600'>{v}</td><td style='{clr}'>{sig}</td></tr>"
    h += "</table>"
    st.markdown(h, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
# TAB 5 — RAW DATA & EXPORT
# ══════════════════════════════════════════════════════════════
with tab5:
    st.markdown("<div class='sec'><h3>📋 Raw Input Data</h3></div>", unsafe_allow_html=True)

    if uploaded_files:
        for f in uploaded_files:
            f.seek(0)
            df_show = load_excel(f.read())
            st.markdown(f"**{f.name}**")
            st.dataframe(df_show, use_container_width=True)
    else:
        st.dataframe(pd.DataFrame(DEMO_DATA), use_container_width=True)

    # Full computed metrics export
    st.markdown("<div class='sec'><h3>📤 Export Computed Metrics</h3></div>", unsafe_allow_html=True)

    export_rows = []
    for yr in years:
        d = res[yr]
        export_rows.append({
            "Firm": selected_firm, "Year": yr,
            "Revenue ($M)": d["rev"], "Net Income ($M)": d["ni"],
            "CFO ($M)": d["cfo"], "SBC-Adjusted CFO ($M)": d["cfo_adj_sbc"],
            "FCFF ($M)": d["fcff"], "FCFF incl. Acq ($M)": d["fcff_incl_acq"],
            "Adj Net Income ($M)": d["adj_ni"], "SBC % of NI": round(d["sbc_pct_ni"],2),
            "Accrual Ratio (%)": round(d["accrual_ratio"],2),
            "Cash-to-Earnings (×)": round(d["c2e"],2) if not np.isnan(d["c2e"]) else None,
            "SBC-Adj C2E (×)": round(d["c2e_adj"],2) if not np.isnan(d["c2e_adj"]) else None,
            "EV ($M)": d["ev"], "EV/FCFF (×)": round(d["ev_fcff"],1) if not np.isnan(d["ev_fcff"]) else None,
            "Reported P/E (×)": round(d["pe_rep"],1) if not np.isnan(d["pe_rep"]) else None,
            "SBC-Adj P/E (×)": round(d["pe_adj"],1) if not np.isnan(d["pe_adj"]) else None,
            "Implied Fair Value/Share ($)": round(d["implied_ps"],2) if not np.isnan(d["implied_ps"]) else None,
            "Market Price ($)": d["price"],
            "Premium/(Discount) (%)": round(d["premium"],1) if not np.isnan(d.get("premium", np.nan)) else None,
        })

    export_df = pd.DataFrame(export_rows)
    st.dataframe(export_df, use_container_width=True)

    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        export_df.to_excel(writer, sheet_name="Computed Metrics", index=False)
    st.download_button(
        "⬇️ Download Computed Metrics (Excel)",
        buf.getvalue(),
        file_name=f"{selected_firm}_computed_metrics.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

    # Multi-firm comparison
    if len(firm_names) > 1:
        st.markdown("<div class='sec'><h3>🔍 Multi-Firm Comparison</h3></div>", unsafe_allow_html=True)
        comp_rows = []
        for fn, fr in firms.items():
            yr = fr["years"][0]
            d = fr[yr]
            comp_rows.append({
                "Firm": fn,
                "CFO ($M)": d["cfo"], "FCFF ($M)": d["fcff"],
                "SBC % of NI": round(d["sbc_pct_ni"],1),
                "EV/FCFF (×)": round(d["ev_fcff"],1) if not np.isnan(d["ev_fcff"]) else None,
                "Implied Price ($)": round(d["implied_ps"],2) if not np.isnan(d["implied_ps"]) else None,
                "Market Price ($)": d["price"],
                "Premium/(Discount)%": round(d.get("premium",np.nan),1) if not np.isnan(d.get("premium",np.nan)) else None,
            })
        comp_df = pd.DataFrame(comp_rows)
        st.dataframe(comp_df, use_container_width=True)

        fig = go.Figure()
        for col in ["CFO ($M)", "FCFF ($M)"]:
            fig.add_trace(go.Bar(name=col, x=comp_df["Firm"], y=comp_df[col]))
        fig.update_layout(title="Cross-Firm: CFO vs FCFF Comparison", barmode="group")
        st.plotly_chart(sc(fig, 360), use_container_width=True)


# ─────────────────────────────────────────────────────────────
# FOOTER
# ─────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown("""
<div style='text-align:center;color:#475569;font-size:.78rem;padding:1rem;'>
    <strong style='color:#63b3ed'>FCF & Earnings Quality Analyser</strong> · 
    Built with Streamlit & Plotly · 
    Q8: Cash Flow, Earnings Quality & Forensic Valuation · 
    Supports multi-firm upload & comparison
</div>
""", unsafe_allow_html=True)
