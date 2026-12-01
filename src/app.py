import sqlite3
import pickle
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="D2C Jewelry Retail Analytics", layout="wide")
st.title("D2C Jewelry Retail Merchandising, Retention & Churn Engine")

@st.cache_data
def load_sql_data():
    conn = sqlite3.connect("jewelry.db")
    abc_query = """
    WITH monthly_sku AS (
        SELECT product_id, MAX(sub_category) AS category, MAX(metal) AS metal, MAX(gemstone) AS gemstone,
               order_month, SUM(quantity) AS monthly_qty, SUM(revenue) AS monthly_rev
        FROM purchases WHERE sub_category != 'uncategorized' GROUP BY product_id, order_month
    ),
    sku_stats AS (
        SELECT product_id, MAX(category) AS category, MAX(metal) AS metal, MAX(gemstone) AS gemstone,
               SUM(monthly_rev) AS total_revenue, AVG(monthly_qty) AS avg_qty,
               SQRT(MAX(0, AVG(monthly_qty * monthly_qty) - AVG(monthly_qty) * AVG(monthly_qty))) AS std_qty
        FROM monthly_sku GROUP BY product_id HAVING COUNT(order_month) >= 2
    ),
    ranked AS (
        SELECT *, SUM(total_revenue) OVER (ORDER BY total_revenue DESC) / SUM(total_revenue) OVER () AS cum_rev_share,
               CASE WHEN avg_qty > 0 THEN std_qty / avg_qty ELSE 999 END AS cv
        FROM sku_stats
    )
    SELECT product_id, category, metal, gemstone, ROUND(total_revenue, 2) AS total_revenue,
           CASE WHEN cum_rev_share <= 0.80 THEN 'A' WHEN cum_rev_share <= 0.95 THEN 'B' ELSE 'C' END AS abc_class,
           CASE WHEN cv <= 0.50 THEN 'X' WHEN cv <= 1.00 THEN 'Y' ELSE 'Z' END AS xyz_class
    FROM ranked ORDER BY total_revenue DESC;
    """
    abc_df = pd.read_sql(abc_query, conn)
    cat_df = pd.read_sql(
        "SELECT sub_category, metal, gemstone, COUNT(DISTINCT order_id) AS orders, ROUND(SUM(revenue), 2) AS revenue "
        "FROM purchases WHERE sub_category != 'uncategorized' GROUP BY sub_category, metal, gemstone ORDER BY revenue DESC",
        conn,
    )
    conn.close()
    return abc_df, cat_df

abc_df, cat_df = load_sql_data()
rules_df = pd.read_csv("basket_rules.csv")
with open("model_artifacts.pkl", "rb") as f:
    artifacts = pickle.load(f)

tab1, tab2, tab3 = st.tabs(["1. ABC-XYZ Inventory Matrix", "2. Complete-the-Look Cross-Sell", "3. Churn & Margin Simulator"])

with tab1:
    st.subheader("SKU Revenue Contribution (ABC) vs. Demand Volatility (XYZ)")
    abc_df["segment"] = abc_df["abc_class"] + abc_df["xyz_class"]
    pivot_rev = abc_df.pivot_table(index="abc_class", columns="xyz_class", values="total_revenue", aggfunc="sum", fill_value=0)
    fig = px.imshow(pivot_rev, text_auto=".2s", color_continuous_scale="Blues", title="Total Revenue by ABC-XYZ Segment")
    st.plotly_chart(fig, use_container_width=True)

    selected_seg = st.selectbox("Inspect Segment SKUs (e.g., AX = Auto-Replenish, CZ = Clearance):", sorted(abc_df["segment"].unique()))
    st.dataframe(abc_df[abc_df["segment"] == selected_seg].head(25), use_container_width=True)

with tab2:
    st.subheader("FP-Growth Market Basket Association Rules")
    min_lift = st.slider("Minimum Lift Threshold", 1.2, 5.0, 1.5, 0.1)
    filtered_rules = rules_df[rules_df["lift"] >= min_lift]
    st.dataframe(filtered_rules.head(25), use_container_width=True)

with tab3:
    st.subheader("SHAP Feature Importance & Promotional Margin Simulator")
    X_test = artifacts["X_test"]
    shap_vals = artifacts["shap_values"]
    vals = shap_vals[1] if isinstance(shap_vals, list) else (shap_vals[:, :, 1] if shap_vals.ndim == 3 else shap_vals)
    imp_df = pd.DataFrame({"Feature": X_test.columns, "Mean_Abs_SHAP": np.abs(vals).mean(axis=0)}).sort_values("Mean_Abs_SHAP", ascending=True)
    st.plotly_chart(px.bar(imp_df, x="Mean_Abs_SHAP", y="Feature", orientation="h", title="SHAP Churn Drivers"), use_container_width=True)

    col1, col2, col3 = st.columns(3)
    base_margin = col1.slider("Gross Margin (%)", 30, 80, 55) / 100.0
    discount = col2.slider("Retention Coupon Discount (%)", 5, 35, 15) / 100.0
    conv_lift = col3.slider("Expected Retention Lift (%)", 5, 40, 18) / 100.0

    at_risk_rev = artifacts["data"][artifacts["data"]["churn"] == 1]["avg_item_price"].sum()
    net_delta = (at_risk_rev * conv_lift * (base_margin - discount))
    st.metric("Projected Incremental Net Profit from Targeted Campaign", f"${net_delta:,.2f}")