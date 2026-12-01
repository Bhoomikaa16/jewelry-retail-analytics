import sqlite3
import pandas as pd
from mlxtend.frequent_patterns import fpgrowth, association_rules

def run_market_basket():
    conn = sqlite3.connect("jewelry.db")
    df = pd.read_sql(
        "SELECT order_id, sub_category, metal, gemstone FROM purchases WHERE sub_category != 'uncategorized'",
        conn,
    )
    conn.close()

    df["item_label"] = df["metal"] + "_" + df["gemstone"] + "_" + df["sub_category"]

    order_counts = df.groupby("order_id")["item_label"].nunique()
    multi_orders = df[df["order_id"].isin(order_counts[order_counts > 1].index)]

    basket = (
        multi_orders.groupby(["order_id", "item_label"])["item_label"]
        .count()
        .unstack()
        .fillna(0)
        > 0
    )

    frequent_itemsets = fpgrowth(basket, min_support=0.005, use_colnames=True)
    rules = association_rules(frequent_itemsets, metric="lift", min_threshold=1.2)
    rules = rules.sort_values("lift", ascending=False)

    rules["antecedents"] = rules["antecedents"].apply(lambda x: ", ".join(list(x)))
    rules["consequents"] = rules["consequents"].apply(lambda x: ", ".join(list(x)))
    rules[["antecedents", "consequents", "support", "confidence", "lift"]].to_csv(
        "basket_rules.csv", index=False
    )
    print(f"Market Basket Complete: Generated {len(rules)} cross-sell rules.")
    if not rules.empty:
        top = rules.iloc[0]
        print(f"Top Rule: {top['antecedents']} -> {top['consequents']} (Lift: {top['lift']:.2f}, Conf: {top['confidence']:.2f})")

if __name__ == "__main__":
    run_market_basket()