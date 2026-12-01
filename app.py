import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

st.set_page_config(
    page_title="BITS Retail Dashboard (2024–2026)",
    layout="wide",
)

st.title("BITS Retail Performance & Profitability (2024–2026)")
st.caption("Interactive dashboard built on BITS_Retail_Cleaned_2024_2026.csv")


@st.cache_data
def load_data(path: str = "BITS_Retail_Cleaned_2024_2026.csv") -> pd.DataFrame:
    df = pd.read_csv(path)
    df["Order_Date"] = pd.to_datetime(df["Order_Date"], errors="coerce")
    return df


df = load_data()

# Sidebar filters
st.sidebar.header("Filters")
years = sorted(df["Order_Year"].dropna().unique().tolist())
regions = sorted(df["Region"].dropna().unique().tolist())
categories = sorted(df["Category"].dropna().unique().tolist())
segments = sorted(df["Customer_Segment"].dropna().unique().tolist())

sel_years = st.sidebar.multiselect("Order Year", years, default=years)
sel_regions = st.sidebar.multiselect("Region", regions, default=regions)
sel_categories = st.sidebar.multiselect("Category", categories, default=categories)
sel_segments = st.sidebar.multiselect("Customer Segment", segments, default=segments)

filtered = df[
    df["Order_Year"].isin(sel_years)
    & df["Region"].isin(sel_regions)
    & df["Category"].isin(sel_categories)
    & df["Customer_Segment"].isin(sel_segments)
].copy()

if filtered.empty:
    st.warning("No records match the selected filters. Adjust your filter choices.")
    st.stop()

# Top KPIs
total_orders = filtered["Order_ID"].nunique()
total_units = int(filtered["Quantity"].sum())
total_net_sales = float(filtered["Net_Sales"].sum())
total_gross_profit = float(filtered["Gross_Profit"].sum())
overall_margin = (total_gross_profit / total_net_sales * 100) if total_net_sales else 0.0
loss_orders = int((filtered["Gross_Profit"] < 0).sum())

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Unique Orders", f"{total_orders:,}")
k2.metric("Units Sold", f"{total_units:,}")
k3.metric("Net Sales (INR)", f"₹{total_net_sales:,.0f}")
k4.metric("Gross Profit (INR)", f"₹{total_gross_profit:,.0f}")
k5.metric("Profit Margin", f"{overall_margin:.2f}%", delta=f"{loss_orders} loss orders", delta_color="inverse")

# Row 1: Quarterly Trajectory & Regional Comparison
col1, col2 = st.columns(2)

with col1:
    q_df = (
        filtered.groupby(["Order_Year", "Order_Quarter"], as_index=False)
        .agg(Net_Sales=("Net_Sales", "sum"), Gross_Profit=("Gross_Profit", "sum"))
        .sort_values(["Order_Year", "Order_Quarter"])
    )
    q_df["Period"] = q_df["Order_Year"].astype(str) + "-" + q_df["Order_Quarter"].astype(str)
    fig_q = go.Figure()
    fig_q.add_trace(
        go.Bar(x=q_df["Period"], y=q_df["Net_Sales"] / 1e6, name="Net Sales (₹M)", marker_color="#1E3A8A")
    )
    fig_q.add_trace(
        go.Scatter(
            x=q_df["Period"],
            y=q_df["Gross_Profit"] / 1e6,
            name="Gross Profit (₹M)",
            mode="lines+markers",
            line=dict(color="#0F766E", width=3),
        )
    )
    fig_q.update_layout(title="Quarterly Net Sales & Gross Profit (₹ Millions)", height=400, template="plotly_white")
    st.plotly_chart(fig_q, use_container_width=True)

with col2:
    reg_df = (
        filtered.groupby("Region", as_index=False)
        .agg(Net_Sales=("Net_Sales", "sum"), Gross_Profit=("Gross_Profit", "sum"))
        .sort_values("Net_Sales", ascending=True)
    )
    reg_df["Margin_Pct"] = (reg_df["Gross_Profit"] / reg_df["Net_Sales"] * 100).round(2)
    fig_reg = px.bar(
        reg_df,
        x="Net_Sales",
        y="Region",
        orientation="h",
        color="Margin_Pct",
        color_continuous_scale="Teal",
        title="Net Sales by Region (Color = Profit Margin %)",
        labels={"Net_Sales": "Net Sales (INR)", "Margin_Pct": "Margin (%)"},
    )
    fig_reg.update_layout(height=400, template="plotly_white")
    st.plotly_chart(fig_reg, use_container_width=True)

# Row 2: Subcategory Profit & Discount Tier Margin
col3, col4 = st.columns(2)

with col3:
    sub_df = (
        filtered.groupby(["Category", "Subcategory"], as_index=False)
        .agg(Gross_Profit=("Gross_Profit", "sum"), Net_Sales=("Net_Sales", "sum"))
        .sort_values("Gross_Profit", ascending=True)
    )
    fig_sub = px.bar(
        sub_df,
        x="Gross_Profit",
        y="Subcategory",
        color="Category",
        orientation="h",
        title="Gross Profit by Subcategory (INR)",
        labels={"Gross_Profit": "Gross Profit (INR)"},
    )
    fig_sub.update_layout(height=400, template="plotly_white")
    st.plotly_chart(fig_sub, use_container_width=True)

with col4:
    band_order = ["0% (No Discount)", "1%-10% (Low)", "11%-20% (Medium)", ">20% (High)"]
    disc_df = filtered.groupby("Discount_Band", as_index=False).agg(
        Net_Sales=("Net_Sales", "sum"),
        Gross_Profit=("Gross_Profit", "sum"),
        Orders=("Order_ID", "nunique"),
    )
    disc_df["Margin_Pct"] = (disc_df["Gross_Profit"] / disc_df["Net_Sales"] * 100).round(2)
    disc_df["Discount_Band"] = pd.Categorical(disc_df["Discount_Band"], categories=band_order, ordered=True)
    disc_df = disc_df.sort_values("Discount_Band")

    fig_disc = px.bar(
        disc_df,
        x="Discount_Band",
        y="Margin_Pct",
        color="Margin_Pct",
        color_continuous_scale=["#DC2626", "#F59E0B", "#0F766E"],
        title="Gross Profit Margin (%) Across Discount Tiers",
        labels={"Discount_Band": "Discount Tier", "Margin_Pct": "Profit Margin (%)"},
    )
    fig_disc.add_hline(y=0, line_dash="dash", line_color="#334155")
    fig_disc.update_layout(height=400, template="plotly_white")
    st.plotly_chart(fig_disc, use_container_width=True)

# Filtered data table
with st.expander("View Filtered Transactions"):
    st.dataframe(
        filtered[
            [
                "Order_ID",
                "Order_Date",
                "Region",
                "Category",
                "Subcategory",
                "Customer_Segment",
                "Quantity",
                "Discount_Pct",
                "Net_Sales",
                "Gross_Profit",
                "Profit_Margin_Pct",
            ]
        ].sort_values("Order_Date", ascending=False),
        use_container_width=True,
    )
