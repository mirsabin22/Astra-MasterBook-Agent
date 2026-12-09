import _env 
import argparse, json, os, re
from datetime import datetime, timedelta, timezone
from pathlib import Path
import pandas as pd

DATA = Path(os.environ["DASH_DATA_DIR"])
CUR = DATA / "current"
WITA = timezone(timedelta(hours=8))  # WITA tanpa DST, tidak perlu paket tzdata di Windows

EXCLUDED_STATUS = {"draft", "rejected", "cancelled"}
APTANA = re.compile(r"aptana", re.I)   # VERIFIKASI: samakan dengan cara backend mengenali Aptana
ACTUAL_EXCLUDE_APTANA = True           # VERIFIKASI: samakan dengan backend
SALES_ORDER = ["Indra", "Lenny", "Ardi", "Widya", "Kusraniansyah"]
SALES_MAP = {  # salin isi SALES_NAME_MAP dari utils.py agar identik
    "indra": "Indra", "lenny": "Lenny", "ardi": "Ardi", "widya": "Widya",
    "kus": "Kusraniansyah", "kusraniansyah": "Kusraniansyah",
}

def canon_sales(name):
    n = (name or "").strip()
    for tok in re.findall(r"\w+", n.lower()):
        if tok in SALES_MAP:
            return SALES_MAP[tok]
    return n

def read(fname):
    p = CUR / fname
    if not p.exists():
        return None
    return pd.read_csv(p, dtype=str, keep_default_na=False, encoding="utf-8-sig")

def num(s):
    return pd.to_numeric(s, errors="coerce").fillna(0)

def prev_month(m):
    d = datetime.strptime(m + "-01", "%Y-%m-%d") - timedelta(days=1)
    return d.strftime("%Y-%m")

def r(x):
    return round(float(x), 2)

# ---------- Revenue Invoice ----------
def load_revenue():
    df = read("revenue_invoice.csv")
    for c in ["dpp", "ppn", "total_amount"]:
        df[c] = num(df[c])
    df["month"] = pd.to_datetime(df["invoice_date"], errors="coerce").dt.strftime("%Y-%m")
    df["status_n"] = df["status"].str.strip().str.lower()
    df["is_aptana"] = df["brand"].str.contains(APTANA)
    df["sales"] = df["sales_name"].map(canon_sales)
    return df[~df["status_n"].isin(EXCLUDED_STATUS)]  # base: Aptana masih ikut

def revenue_summary(df, month, sales=None):
    m = df[df["month"] == month]
    if sales:
        m = m[m["sales"] == sales]
    no_apt = m[~m["is_aptana"]]
    appr = no_apt[no_apt["status_n"] == "approved"]
    return {
        "total_invoice": r(appr["dpp"].sum()),      # Approved, tanpa Aptana
        "jumlah_invoice": int(len(appr)),
        "total_dpp": r(no_apt["dpp"].sum()),        # tanpa Aptana
        "total_ppn": r(no_apt["ppn"].sum()),
        "total_amount": r(m["total_amount"].sum()), # Aptana ikut
    }

def dpp_monthly(df, month, n=12, sales=None):
    d = df[~df["is_aptana"]]
    if sales:
        d = d[d["sales"] == sales]
    g = d.groupby("month")["dpp"].sum()
    months = sorted(x for x in g.index if isinstance(x, str) and x <= month)[-n:]
    return [{"month": x, "dpp": r(g[x])} for x in months]

def pct_change(now, before):
    return None if not before else r((now - before) / before * 100)

# ---------- Actual vs Target ----------
def load_targets():
    t = read("sales_target.csv")
    if t is None or t.empty:
        return pd.DataFrame(columns=["month", "sales", "target"])
    t["month"] = t["month"].str[:7]
    t["sales"] = t["sales_name"].map(canon_sales)
    t["target"] = num(t["target_amount"])
    return t

def target_for(t, sales, month):
    rows = t[(t["sales"] == sales) & (t["month"] <= month)].sort_values("month")
    if rows.empty:
        return None, "belum_diset"
    last = rows.iloc[-1]
    return float(last["target"]), ("manual" if last["month"] == month else f"ikut_{last['month']}")

def actual_vs_target(df, t, month):
    a = df[(df["month"] == month) & (df["status_n"] == "approved")]
    if ACTUAL_EXCLUDE_APTANA:
        a = a[~a["is_aptana"]]
    actual = a.groupby("sales")["dpp"].sum()
    names = SALES_ORDER + sorted(set(actual.index) | set(t["sales"]) - set(SALES_ORDER))
    out = []
    for s in names:
        act = float(actual.get(s, 0))
        tgt, src = target_for(t, s, month)
        if tgt is None and act == 0:
            continue
        out.append({
            "sales": s, "actual": r(act), "target": tgt, "target_source": src,
            "progress_pct": r(act / tgt * 100) if tgt else None,
            "gap": r(tgt - act) if tgt is not None else None,
        })
    return out

# ---------- OS Invoice ----------
def os_overdue(today, min_days=30, top=5):
    df = read("os_invoice.csv")
    if df is None or df.empty:
        return {"count": 0, "amount": 0, "top": []}
    df["amount"] = num(df["amount"])
    df["overdue_days"] = (pd.Timestamp(today) - pd.to_datetime(df["due_date"], errors="coerce")).dt.days
    o = df[df["overdue_days"] > min_days].sort_values("amount", ascending=False)
    cols = ["invoice_number", "brand", "sales_name", "amount", "due_date", "overdue_days"]
    return {"count": int(len(o)), "amount": r(o["amount"].sum()),
            "top": o[cols].head(top).to_dict(orient="records")}

# ---------- Number of Account ----------
def accounts(month):
    df = read("client_account.csv")
    if df is None or df.empty:
        return None
    df["m"] = df["month"].str[:7]
    df["sales_c"] = df["sales_name"].map(canon_sales)
    now, before = df[df["m"] == month], df[df["m"] == prev_month(month)]
    a_now, a_before = set(now["account_number"]), set(before["account_number"])
    return {
        "total": len(a_now),
        "per_sales": now.groupby("sales_c")["account_number"].nunique().to_dict(),
        "baru": len(a_now - a_before),
        "hilang": len(a_before - a_now),
    }

# ---------- Kesegaran data ----------
def freshness(now):
    p = DATA / "logs/sync_log.csv"
    if not p.exists():
        return {}, ["Belum ada riwayat sync"]
    log = pd.read_csv(p, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    ok = log[log["status"] == "success"].groupby("dataset")["finished_at"].max()
    warn = []
    for ds, ts in ok.items():
        age = now - datetime.fromisoformat(ts)
        if age > timedelta(days=1):
            warn.append(f"Data {ds} terakhir disync {age.days} hari lalu")
    return ok.to_dict(), warn

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--month")
    ap.add_argument("--sales")
    a = ap.parse_args()
    now = datetime.now(WITA)
    month = a.month or now.strftime("%Y-%m")
    sales = canon_sales(a.sales) if a.sales else None

    df, t = load_revenue(), load_targets()
    cur, prev = revenue_summary(df, month, sales), revenue_summary(df, prev_month(month), sales)
    avt = actual_vs_target(df, t, month)
    if sales:
        avt = [x for x in avt if x["sales"] == sales]
    synced, warnings = freshness(now.astimezone(timezone.utc))
    warnings += [f"Target {x['sales']} belum diset" for x in avt if x["target_source"] == "belum_diset"]

    print(json.dumps({
        "generated_at": now.isoformat(timespec="minutes"),
        "month": month, "sales_filter": sales,
        "revenue": cur, "revenue_prev_month": prev,
        "revenue_change_pct": {k: pct_change(cur[k], prev[k]) for k in cur},
        "dpp_monthly": dpp_monthly(df, month, sales=sales),
        "actual_vs_target": avt,
        "os_overdue_30": os_overdue(now.date()),
        "accounts": accounts(month),
        "hot_prospek": None,  # TODO: port match_brand + pencocokan 2 tahap dari utils.py
        "last_sync": synced, "warnings": warnings,
    }, ensure_ascii=False, indent=2, default=str))

if __name__ == "__main__":
    main()