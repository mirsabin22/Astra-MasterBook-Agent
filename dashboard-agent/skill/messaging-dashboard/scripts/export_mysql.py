# pip install sqlalchemy pymysql pandas
import _env 
import os, sys
from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine

TABLES = {  # tabel MySQL -> file CSV. Sesuaikan nama tabel target/credit limit dengan skema aslinya.
    "revenue_invoice": "revenue_invoice.csv",
    "os_invoice": "os_invoice.csv",
    "client_account": "client_account.csv",
    "sales_target": "sales_target.csv",
    "hot_prospek_projection": "hot_prospek.csv",
    "credit_limit": "credit_limit.csv",
}
DROP = {"id", "upload_id", "created_at"}  # kolom teknis yang tidak perlu ikut

engine = create_engine(os.environ["DATABASE_URL"])
out = Path(os.environ["DASH_DATA_DIR"]) / "current"
out.mkdir(parents=True, exist_ok=True)

for table, fname in TABLES.items():
    try:
        df = pd.read_sql_table(table, engine)
    except Exception as e:
        print(f"LEWAT {table}: {e}")
        continue
    df = df.drop(columns=[c for c in df.columns if c in DROP])
    for c in df.select_dtypes(include=["datetime64[ns]"]).columns:
        df[c] = df[c].dt.strftime("%Y-%m-%d")
    df.to_csv(out / fname, index=False, encoding="utf-8-sig")
    print(f"{table}: {len(df)} baris -> {fname}")