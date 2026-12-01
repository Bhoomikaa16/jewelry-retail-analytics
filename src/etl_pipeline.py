import sqlite3
import pandas as pd

COLUMNS = [
    "order_date",
    "order_id",
    "product_id",
    "quantity",
    "category_id",
    "category_code",
    "brand_id",
    "price",
    "user_id",
    "gender",
    "color",
    "metal",
    "gemstone",
]


def run_etl():
    df = pd.read_csv("data/jewelry.csv", header=None, names=COLUMNS)

    # Parse timestamps and drop invalid prices/quantities
    df["order_date"] = pd.to_datetime(df["order_date"], utc=True)
    df = df[(df["price"] > 0) & (df["quantity"] > 0)].copy()

    # Safely extract clean sub_category (e.g., 'jewelry.ring' -> 'ring')
    def parse_category(val):
        if pd.isna(val):
            return "uncategorized"
        s = str(val).strip()
        if "." in s:
            last_part = s.split(".")[-1]
            if not last_part.isdigit():
                return last_part.lower()
        return "uncategorized"

    df["sub_category"] = df["category_code"].apply(parse_category)

    df["revenue"] = df["price"] * df["quantity"]
    df["order_month"] = df["order_date"].dt.strftime("%Y-%m")
    df["user_id"] = df["user_id"].fillna(-1).astype(int)
    df["metal"] = df["metal"].fillna("unknown").astype(str).str.lower()
    df["gemstone"] = df["gemstone"].fillna("none").astype(str).str.lower()
    df["gender"] = df["gender"].fillna("unknown").astype(str).str.lower()

    conn = sqlite3.connect("jewelry.db")
    df.to_sql("purchases", conn, if_exists="replace", index=False)
    conn.close()
    print(f"ETL Complete: {len(df):,} cleaned rows loaded into jewelry.db")


if __name__ == "__main__":
    run_etl()