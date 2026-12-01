import sqlite3
import pickle
import pandas as pd
import shap
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score, average_precision_score

def train_model():
    conn = sqlite3.connect("jewelry.db")
    df = pd.read_sql("SELECT * FROM purchases WHERE user_id != -1", conn)
    conn.close()

    df["order_date"] = pd.to_datetime(df["order_date"])
    cutoff = pd.Timestamp("2021-06-01", tz="UTC")

    obs = df[df["order_date"] < cutoff]
    fut = df[df["order_date"] >= cutoff]

    feats = obs.groupby("user_id").agg(
        recency_days=("order_date", lambda x: (cutoff - x.max()).days),
        frequency=("order_id", "nunique"),
        monetary_total=("revenue", "sum"),
        avg_item_price=("price", "mean"),
        max_item_price=("price", "max"),
        category_diversity=("sub_category", "nunique"),
        gemstone_ratio=("gemstone", lambda x: (x != "none").mean()),
        tenure_days=("order_date", lambda x: (x.max() - x.min()).days + 1),
        first_buy=("order_date", "min"),
    ).reset_index()

    feats["purchase_velocity"] = feats["frequency"] / (feats["tenure_days"] / 30.0)
    retained = set(fut["user_id"].unique())
    feats["churn"] = (~feats["user_id"].isin(retained)).astype(int)

    feats = feats.sort_values("first_buy")
    split = int(len(feats) * 0.8)
    feature_cols = [
        "recency_days", "frequency", "monetary_total", "avg_item_price",
        "max_item_price", "category_diversity", "gemstone_ratio", "tenure_days", "purchase_velocity"
    ]

    X_train, y_train = feats.iloc[:split][feature_cols], feats.iloc[:split]["churn"]
    X_test, y_test = feats.iloc[split:][feature_cols], feats.iloc[split:]["churn"]

    clf = RandomForestClassifier(n_estimators=250, max_depth=8, class_weight="balanced", random_state=42)
    clf.fit(X_train, y_train)

    probs = clf.predict_proba(X_test)[:, 1]
    print(f"Churn Model Complete | Users: {len(feats):,} | ROC-AUC: {roc_auc_score(y_test, probs):.3f} | PR-AUC: {average_precision_score(y_test, probs):.3f}")

    explainer = shap.TreeExplainer(clf)
    shap_vals = explainer.shap_values(X_test)

    with open("model_artifacts.pkl", "wb") as f:
        pickle.dump({"model": clf, "X_test": X_test, "shap_values": shap_vals, "data": feats}, f)

if __name__ == "__main__":
    train_model()