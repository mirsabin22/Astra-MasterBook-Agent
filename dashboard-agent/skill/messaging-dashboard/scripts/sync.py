import _env 
import json, os, sys, time, shutil
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd, requests, yaml

ROOT = Path(__file__).resolve().parent.parent
CFG = yaml.safe_load((ROOT / "config/datasets.yaml").read_text(encoding="utf-8"))
DATA = Path(os.environ["DASH_DATA_DIR"])
COOLDOWN, STALE_LOCK = 60, 900

class SyncError(Exception):
    pass

def login(base):
    r = requests.post(f"{base}/api/v1/security/login", timeout=60, json={
        "username": os.environ["SUPERSET_USER"], "password": os.environ["SUPERSET_PASSWORD"],
        "provider": "db", "refresh": False})
    if r.status_code != 200:
        raise SyncError(f"Login Superset gagal (HTTP {r.status_code})")
    return r.json()["access_token"]

def fetch(base, token, ds, c):
    payload = json.loads((ROOT / "config/payloads" / f"{ds}.json").read_text(encoding="utf-8"))
    limit = CFG["superset"]["row_limit"]
    for q in payload["queries"]:
        q["row_limit"] = limit
    payload.update(force=True, result_format="json", result_type="full")
    r = requests.post(f"{base}/api/v1/chart/data", timeout=60,
        params={"form_data": json.dumps({"slice_id": c["slice_id"]}), "dashboard_id": c["dashboard_id"]},
        headers={"Authorization": f"Bearer {token}"}, json=payload)
    r.raise_for_status()
    res = r.json()["result"][0]
    if res.get("error") or res.get("status") != "success":
        raise SyncError(f"Superset error: {res.get('error')}")
    rows = res["data"]
    if not rows:
        raise SyncError("Superset mengembalikan data kosong. Sync dibatalkan.")
    if len(rows) >= limit:
        raise SyncError(f"{len(rows)} baris menyentuh row_limit, kemungkinan terpotong. Sync dibatalkan.")
    return rows

def to_frame(rows, c):
    df = pd.DataFrame(rows)
    missing = set(c["columns"]) - set(df.columns)
    if missing:
        raise SyncError(f"Kolom response Superset tidak lengkap: {sorted(missing)}")
    df = df[list(c["columns"])].rename(columns=c["columns"])
    for col in c.get("date_cols", []):
        df[col] = pd.to_datetime(df[col], unit="ms", utc=True).dt.strftime("%Y-%m-%d")
    for col in c.get("required", []):
        if df[col].isna().any():
            raise SyncError(f"Kolom wajib {col} kosong di {int(df[col].isna().sum())} baris")
    for col in c.get("num_cols", []):
        bad = pd.to_numeric(df[col], errors="coerce").isna() & df[col].notna()
        if bad.any():
            raise SyncError(f"Kolom {col} berisi nilai non angka")
    for col in c.get("month_end_cols", []):
        df[col] = (pd.to_datetime(df[col]) + pd.offsets.MonthEnd(0)).dt.strftime("%Y-%m-%d")
    if c.get("sum_cols"):
        sums = c["sum_cols"]
        for s in sums:
            df[s] = pd.to_numeric(df[s], errors="coerce").fillna(0)
        group_cols = [x for x in df.columns if x not in sums]
        df = df.groupby(group_cols, dropna=False, as_index=False)[sums].sum()
    if c.get("auto_key"):
        k = df["invoice_number"].isna() | (df["invoice_number"].astype(str).str.strip() == "")
        base = (df.loc[k, "invoice_date"].astype(str) + "-" + df.loc[k, "brand"].astype(str)
                + "-" + df.loc[k, "dpp"].astype(str))
        seq = base.groupby(base).cumcount()
        df.loc[k, "invoice_number"] = "AUTO-" + base + "-" + seq.astype(str)
    return df.where(df.notna(), "").astype(str)

def read_csv(path):
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")

def merge_and_write(ds, new, c):
    path = DATA / "current" / c["file"]
    key = c["key"]
    new = new.drop_duplicates(subset=key, keep="last")
    old = read_csv(path) if path.exists() else new.iloc[0:0]
    ok, nk = set(map(tuple, old[key].values)), set(map(tuple, new[key].values))
    if c["mode"] == "full_sync":
        if len(old) and len(new) < 0.5 * len(old):
            raise SyncError(f"Baris turun dari {len(old)} ke {len(new)}. Full sync dibatalkan.")
        out, deleted = new, len(ok - nk)
    else:
        out, deleted = pd.concat([old, new]).drop_duplicates(subset=key, keep="last"), 0
    if path.exists():
        snap = DATA / "snapshots" / ds
        snap.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, snap / f"{datetime.now():%Y%m%d_%H%M%S}.csv")
        for f in sorted(snap.glob("*.csv"))[:-30]:
            f.unlink()
    tmp = path.with_suffix(".tmp")
    out.to_csv(tmp, index=False, encoding="utf-8-sig")
    os.replace(tmp, path)  # gagal di Windows bila file sedang dibuka di Excel
    return {"inserted": len(nk - ok), "updated": len(nk & ok), "deleted": deleted, "rows": len(out)}

def acquire(ds):
    d = DATA / "locks"; d.mkdir(parents=True, exist_ok=True)
    lock, last = d / f"{ds}.lock", d / f"{ds}.last"
    if last.exists() and time.time() - float(last.read_text()) < COOLDOWN:
        raise SyncError("Masih dalam cooldown 60 detik")
    try:
        os.close(os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
    except FileExistsError:
        if time.time() - lock.stat().st_mtime < STALE_LOCK:
            raise SyncError("Sync dataset ini masih berjalan")
        lock.unlink()
        return acquire(ds)
    last.write_text(str(time.time()))
    return lock

LOG_COLS = ["dataset", "started_at", "finished_at", "status",
            "inserted", "updated", "deleted", "rows", "error"]

def log(entry):
    p = DATA / "logs/sync_log.csv"
    p.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([entry]).reindex(columns=LOG_COLS).to_csv(
        p, mode="a", header=not p.exists(), index=False, encoding="utf-8-sig")

def main(datasets, quiet):
    base = os.environ.get("SUPERSET_URL") or "https://superset-big-data.aptana.co.id"
    token, results, failed = None, {}, False
    for ds in datasets:
        c, started, lock = CFG["datasets"][ds], datetime.now(timezone.utc).isoformat(), None
        try:
            lock = acquire(ds)
            token = token or login(base)
            res = merge_and_write(ds, to_frame(fetch(base, token, ds, c), c), c)
            results[ds] = {"status": "success", **res}
        except Exception as e:
            failed = True
            results[ds] = {"status": "failed", "error": str(e)[:2000]}
        finally:
            if lock: lock.unlink(missing_ok=True)
            log({"dataset": ds, "started_at": started,
                 "finished_at": datetime.now(timezone.utc).isoformat(), **results[ds]})
    if failed or not quiet:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    sys.exit(1 if failed else 0)

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    main(args or list(CFG["datasets"]), "--quiet" in sys.argv)