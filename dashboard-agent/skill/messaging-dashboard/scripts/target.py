import argparse, os
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
from metrics import canon_sales, load_targets, target_for

P = Path(os.environ["DASH_DATA_DIR"]) / "current/sales_target.csv"
COLS = ["month", "sales_name", "target", "updated_at", "updated_by"]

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

if a.cmd == "set":
    if a.target < 0:
        raise SystemExit("Target tidak boleh negatif")
    df = pd.read_csv(P, dtype=str, keep_default_na=False, encoding="utf-8-sig") if P.exists() \
        else pd.DataFrame(columns=COLS)
    df["month"] = df["month"].str[:7]
    sales = canon_sales(a.sales)
    df = df[~((df["month"] == a.month) & (df["sales_name"].map(canon_sales) == sales))]
    row = {"month": a.month, "sales_name": sales, "target": f"{a.target:.0f}",
           "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "updated_by": a.by}
    save(pd.concat([df, pd.DataFrame([row])], ignore_index=True).sort_values(["month", "sales_name"]))
    print(f"Target {sales} {a.month} = {a.target:,.0f}")
else:
    t = load_targets()
    for s in sorted(set(t["sales"])):
        tgt, src = target_for(t, s, a.month)
        print(f"{s}: {tgt:,.0f} ({src})" if tgt is not None else f"{s}: belum diset")