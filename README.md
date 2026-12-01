# D2C Jewelry Retail Merchandising, Retention & Churn Engine

**Live Interactive App:** [Launch Dashboard](YOUR_LIVE_APP_URL)

An end-to-end D2C jewelry retail analytics and predictive modeling platform built on **95,911 e-commerce jewelry transactions** across **18,989 customers**. Designed to solve core D2C merchandising and CRM challenges: SKU replenishment vs. clearance allocation, cross-sell bundling, and margin-aware churn intervention.

## Key Capabilities & Results
1. **ABC-XYZ Inventory Matrix (SQL):** Combines Pareto revenue ranking (ABC) with monthly demand volatility (XYZ) across metal, gemstone, and sub-category hierarchies to separate stable core SKUs (`AX`/`AY`) from erratic tail inventory (`CZ`).
2. **Complete-the-Look Cross-Sell Engine (FP-Growth):** Mines multi-item orders to uncover **58 association rules** (up to **51.98x lift**) for product-page bundling and cart upsells.
3. **Temporal Churn Prediction & Margin Simulator (Scikit-learn + SHAP):** Predicts customer churn across **18,989 users** using strict temporal cutoffs to prevent data leakage, surfaces SHAP feature drivers, and simulates net profit impact across gross margin and coupon discount scenarios.

## Tech Stack
* **Data Engineering & Analytics:** Python (Pandas, NumPy), SQLite (Window Functions, CTEs)
* **Machine Learning & Mining:** Scikit-learn, SHAP, MLxtend (FP-Growth)
* **Visualization & Deployment:** Streamlit, Plotly, Streamlit Community Cloud