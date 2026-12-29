"""
Did each small honest failure last at least 30 days after its first transfer?

Reads archived copies of the token page on BscScan or Etherscan and reports the last copy without a
migration notice and the first copy with one. Also reports the first capture of the project website
30 days or more after the first transfer. Needs Python 3 only; run from the repository root:

    python scripts/small_failures_end_dates.py

Writes results/small_failures_end_dates.csv. Finished projects are kept when it is started again.
"""
import csv
import datetime
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "results", "small_failures_end_dates.csv")
UA = {"User-Agent": "TM-RugPull dataset research (academic)"}
NOTICE = re.compile(r"old contract|old token|token (?:has )?migrat|migrated to|has been migrated|contract migration|swapped to a new|"
                    r"new (?:contract|token) address", re.I)
COLS = ["id", "project", "first_transfer", "day_30", "last_page_without_notice", "first_page_with_notice", "notice_text",
        "website_capture_after_day_30", "verdict", "evidence"]


def get(url, tries=6):
    for a in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                body = r.read(5_000_000).decode("utf-8", "replace")
            time.sleep(1)
            return body
        except urllib.error.HTTPError as e:
            if e.code in (403, 404):
                return ""
            time.sleep(20 * (a + 1))
        except Exception:
            time.sleep(10 * (a + 1))
    raise RuntimeError("no answer from the archive")


def captures(url, start=None):
    q = {"url": url, "fl": "timestamp", "collapse": "timestamp:8", "filter": "statuscode:200", "limit": "3000"}
    if start:
        q["from"] = start
    text = get("https://web.archive.org/cdx/search/cdx?" + urllib.parse.urlencode(q))
    return sorted({x.strip() for x in text.split("\n") if x.strip().isdigit()})


def notice(stamp, page):
    html = get(f"https://web.archive.org/web/{stamp}id_/https://{page}")
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<(script|style).*?</\1>", " ", html)))
    if "token" not in text.lower() or len(text) < 300:
        return None, ""
    m = NOTICE.search(text)
    return bool(m), text[max(0, m.start() - 60):m.end() + 80].strip() if m else ""


def main():
    def rows(*p):
        with open(os.path.join(ROOT, *p), newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))
    sites = {r["id"]: r["website"] for r in rows("data", "honest_failures_raw", "honest_failures_small_wayback.csv")}
    done = {r["id"]: r for r in rows("results", "small_failures_end_dates.csv")} if os.path.exists(OUT) else {}
    failed = 0
    for r in rows("data", "honest_failures_small.csv"):
        k = r["id"]
        if k in done:
            continue
        first = datetime.date.fromisoformat(r["first_transfer"])
        d30 = (first + datetime.timedelta(days=30)).strftime("%Y%m%d")
        host = "bscscan.com" if r["chain"] == "BSC" else "etherscan.io"
        try:
            pages = sorted((s, f"{host}/{kind}/{r['address']}") for kind in ("token", "address")
                           for s in captures(f"{host}/{kind}/{r['address']}"))
            if len(pages) > 24:      # keep the first 16 and spread the rest
                rest = pages[16:]
                pages = pages[:16] + rest[::max(1, len(rest) // 8)]
            clean, tagged, words, where = "", "", "", ""
            for s, page in pages:
                hit, text = notice(s, page)
                if hit:
                    tagged, words, where = s[:8], text, f"https://web.archive.org/web/{s}/https://{page}"
                    break
                if hit is False:
                    clean, where = s[:8], f"https://web.archive.org/web/{s}/https://{page}"
            later = captures(sites.get(k, ""), d30) if sites.get(k) else []
        except RuntimeError as exc:
            failed += 1
            print(f"{k} {r['project']}: {exc}")
            continue
        verdict = ("ended before day 30" if tagged and tagged < d30 else
                   "alive at day 30" if clean and clean >= d30 else "check by hand")
        done[k] = dict(zip(COLS, [k, r["project"], first.strftime("%Y%m%d"), d30, clean, tagged, words,
                                  later[0][:8] if later else "", verdict, where]))
        print(f"{k} {r['project']}: {verdict} (day 30 {d30}, no notice until {clean or '-'}, notice from {tagged or '-'}, "
              f"website {done[k]['website_capture_after_day_30'] or '-'})", flush=True)
        with open(OUT, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, COLS)
            w.writeheader()
            w.writerows(done.values())
    print("Done. Send back results/small_failures_end_dates.csv" if not failed else f"{failed} without an answer: run it again.")


if __name__ == "__main__":
    main()
