"""On-chain features of the honest-failure projects (Ethereum), as for the dataset projects.

For every token in data/honest_failures_list.csv: transfers, holders, top-10 share, HHI and Gini
7, 14 and 30 days after the first transfer (same code as scripts/onchain_horizons.py), and the
quote-token balance of its main Uniswap V2 or SushiSwap pool today (liquidity_check.py).

    export ETHERSCAN_API_KEY=...
    python scripts/hpc/honest_failures_onchain.py data/honest_failures_list.csv data/honest_failures_onchain.csv

Resumable: tokens already in the output file are skipped. The key is read from the environment only.
"""
import csv
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import liquidity_check as Q  # noqa: E402
import onchain_horizons as H  # noqa: E402

src, out = sys.argv[1], sys.argv[2]
rows = list(csv.DictReader(open(src)))
done = {r["address"] for r in csv.DictReader(open(out))} if os.path.exists(out) else set()
cols = ["id", "project", "symbol", "address", "first_transfer", "capped"] + H.FEAT_COLS + \
       ["pool", "dex", "quote", "quote_balance_now"]
f = open(out, "a", newline="")
w = csv.DictWriter(f, fieldnames=cols)
if not done:
    w.writeheader()
for r in rows:
    addr = r["address"].lower()
    if addr in done:
        continue
    tr, capped = H.escan_transfers(1, addr, 30)
    d = {"id": r["id"], "project": r["project"], "symbol": r["symbol"], "address": addr, "capped": capped}
    if tr:
        t0 = tr[0]["ts"]
        d["first_transfer"] = time.strftime("%Y-%m-%d", time.gmtime(t0))
        for h in H.HORIZONS:
            for k, v in H.features(tr, t0 + h * 86400).items():
                d[f"{k}_d{h}"] = v
    best = (-1, "", "", "", "")
    for dex, fac in Q.ETH_FACTORIES.items():
        for qn, (qa, dec) in Q.ETH_QUOTES.items():
            p = Q.get_pair("ETH", fac, addr, qa)
            if p:
                b = Q.balance_now("ETH", qa, p) / 10 ** dec
                usd = b * (3000 if qn == "WETH" else 1)          # rough ranking only
                if usd > best[0]:
                    best = (usd, p, dex, qn, b)
    d.update(pool=best[1], dex=best[2], quote=best[3], quote_balance_now=best[4])
    w.writerow(d)
    f.flush()
    print(r["id"], r["project"], d.get("transfers_d30"), best[2], best[3], best[4], flush=True)
