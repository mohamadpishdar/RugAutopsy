"""
Archive capture days for the 12-month check of RugAutopsy.

    python collect_12_months.py

Needs only Python 3 and internet access: nothing to install, no key. Reads targets.csv and writes
capture_days_12m.csv. Same query as scripts/wayback_collect.py (successful captures only, one per day).
Projects whose 12-month count already follows from the released counts are not in targets.csv.
Stop and start again at any time: finished rows are kept.
"""
import csv
import datetime
import os
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SRC, OUT = os.path.join(HERE, "targets.csv"), os.path.join(HERE, "capture_days_12m.csv")
CDX = os.environ.get("CDX_URL", "https://web.archive.org/cdx/search/cdx")
PAUSE = float(os.environ.get("CDX_PAUSE", "1"))
COLS = ["row", "kind", "target", "start_oc", "window_start", "released", "recount", "count_12m", "days", "collected_at"]


def capture_days(url, match, to):
    q = {"url": url, "to": to, "fl": "timestamp", "collapse": "timestamp:8", "filter": "statuscode:200", "limit": "100000"}
    if match:
        q["matchType"] = match
    full, confirmed, last = CDX + "?" + urllib.parse.urlencode(q), False, None
    for attempt in range(6):
        try:
            req = urllib.request.Request(full, headers={"User-Agent": "TM-RugPull dataset research (academic)"})
            with urllib.request.urlopen(req, timeout=120) as r:
                text = r.read().decode("utf-8", "replace")
            time.sleep(PAUSE)
            days = sorted({ln[:8] for ln in text.split("\n") if ln[:8].isdigit()})
            if days or confirmed:
                return days
            confirmed = True                      # an empty answer can be a glitch: ask once more
            time.sleep(5 * PAUSE)
        except urllib.error.HTTPError as e:
            last = e
            time.sleep((30 if e.code in (429, 503, 504) else 10) * (attempt + 1) * PAUSE)
        except Exception as e:
            last = e
            time.sleep(10 * (attempt + 1) * PAUSE)
    raise RuntimeError(last)


def main():
    targets = list(csv.DictReader(open(SRC, newline="", encoding="utf-8")))
    done = set()
    if os.path.exists(OUT):
        done = {(r["row"], r["kind"]) for r in csv.DictReader(open(OUT, newline="", encoding="utf-8"))}
    todo = [t for t in targets if (t["row"], t["kind"]) not in done]
    print(f"{len(targets)} targets, {len(done)} already done", flush=True)
    new, fails, skipped = not os.path.exists(OUT), 0, 0
    with open(OUT, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, COLS)
        if new:
            w.writeheader()
            f.flush()
        for n, t in enumerate(todo, 1):
            try:
                if t["kind"] == "site":
                    days = capture_days(t["target"], "host", t["start_oc"])
                else:
                    days = set(capture_days("twitter.com/" + t["target"], None, t["start_oc"]))
                    if t["start_oc"] >= "20230701":       # X used the x.com domain from July 2023
                        days |= set(capture_days("x.com/" + t["target"], None, t["start_oc"]))
                    days = sorted(days)
                fails = 0
            except Exception as e:
                fails, skipped = fails + 1, skipped + 1
                print(f"[{n}/{len(todo)}] {t['target']}: no answer ({e})", flush=True)
                if fails >= 5:
                    print("\nThe archive does not answer now. Run the same file again later; finished rows are kept.")
                    return
                continue
            in_window = sum(t["window_start"] <= d <= t["start_oc"] for d in days)
            w.writerow({**t, "recount": len(days), "count_12m": in_window, "days": ";".join(days),
                        "collected_at": datetime.date.today().isoformat()})
            f.flush()
            print(f"[{n}/{len(todo)}] {t['target']}: all {len(days)} (released {t['released']}), last 12 months {in_window}", flush=True)
    if skipped:
        print(f"\n{skipped} rows are missing. Run the same file again to finish them.")
    else:
        print("\nALL DONE. Send this file:", OUT)


if __name__ == "__main__":
    main()
