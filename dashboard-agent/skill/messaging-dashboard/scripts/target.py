import _env 
import argparse, os, re
from datetime import date
from pathlib import Path
import pandas as pd
from metrics import canon_sales, load_targets, target_for

P = Path(os.environ["DASH_DATA_DIR"]) / "current" / "sales_target.csv"
COLS = ["sales_name", "month", "target_amount", "updated_at", "updated_by"]

def read_targets():
    if P.exists():
        return pd.read_csv(P, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    return pd.DataFrame(columns=COLS)

def save(df):
    tmp = P.with_suffix(".tmp")
    df[COLS].to_csv(tmp, index=False, encoding="utf-8-sig")
    os.replace(tmp, P)

ap = argparse.ArgumentParser()
sub = ap.add_subparsers(dest="cmd", required=True)
s = sub.add_parser("set")
s.add_argument("--month", required=True)   # YYYY-MM
s.add_argument("--sales", required=True)
s.add_argument("--target", required=True, type=float)
s.add_argument("--by", default="hermes")
l = sub.add_parser("list")
l.add_argument("--month", required=True)
a = ap.parse_args()

if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", a.month):
    raise SystemExit("Format bulan harus YYYY-MM, contoh 2026-12")

if a.cmd == "set":
    if a.target < 0:
        raise SystemExit("Target tidak boleh negatif")
    df = read_targets()
    sales = canon_sales(a.sales)
    canon = df["sales_name"].map(canon_sales)
    existing = df.loc[canon == sales, "sales_name"]
    full_name = existing.iloc[0] if len(existing) else sales   # pertahankan nama lengkap yang sudah ada
    same = (df["month"].str[:7] == a.month) & (canon == sales)
    old = df.loc[same, "target_amount"]
    df = df[~same]
    row = {"sales_name": full_name, "month": a.month + "-01", "target_amount": f"{a.target:.1f}",
           "updated_at": date.today().isoformat(), "updated_by": a.by}
    out = pd.concat([df, pd.DataFrame([row])], ignore_index=True).sort_values(["month", "sales_name"])
    save(out)
    prev = f" (sebelumnya {float(old.iloc[0]):,.0f})" if len(old) else ""
    print(f"Target {full_name} {a.month} = {a.target:,.0f}{prev}")
else:
    t = load_targets()
    for name in sorted(set(t["sales"])):
        tgt, src = target_for(t, name, a.month)
        print(f"{name}: {tgt:,.0f} ({src})" if tgt is not None else f"{name}: belum diset")