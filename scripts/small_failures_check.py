"""
Small honest failures under the main configuration (C day 30), and the gain over the date.

Run from the repository root:

    python scripts/small_failures_check.py

It asks for a Prior Labs token (hidden input) to include Real-TabPFN; press Enter to run the five
classical models only. Writes to results/:

    honest_failures_small_predictions.csv   probability per project and model
    small_failures_swap.csv                 mean number flagged when the on-chain statistics or the
                                            archive counts are replaced by those of a legitimate test
                                            project, averaged over all legitimate test projects
    date_gain.csv                           AUC gain over the first-transfer date, bootstrap 95% CI
    small_failures_swap_by_project.csv      the same, as the share of replacements that is flagged per project
    small_failures_check.txt                everything printed
"""
import getpass
import os
import sys

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ROOT, "src")]
P = lambda *a: os.path.join(ROOT, *a)  # noqa: E731
LINES = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    LINES.append(s)


def main():
    if "TABPFN_TOKEN" not in os.environ:
        token = getpass.getpass("Prior Labs token (hidden, Enter to skip Real-TabPFN): ").strip()
        if token:
            os.environ["TABPFN_TOKEN"] = token
    import date_baseline as D
    import eval_variants as E
    import rugautopsy_pipeline as L

    small = pd.read_csv(P("data", "honest_failures_small.csv"))
    g = D.partitions(P("data", "TM-RugPull_v2.xlsx"), P("results", "onchain_source.csv"), P("results"),
                     P("data", "honest_failures_small.csv"))
    X, y, tr, te, cols, hf, fac = (g[k] for k in ("X", "y", "tr", "te", "cols", "hf", "fac"))
    te, hf = np.asarray(te), np.asarray(hf)
    if len(hf) != len(small):
        sys.exit(f"{len(small)} projects in the file but {len(hf)} scored: stop and check")
    archive = list(E.ARCH["start_oc"])
    onchain = [c for c in cols if c.startswith("On-chain")]
    legit = te[y[te] == 0]

    # one frame: test set, small failures, then every small failure combined with every legitimate project
    blocks, base = {}, len(X)
    pairs = [(h, k) for k in legit for h in hf]
    extra = []
    for name, swap in (("on-chain statistics", onchain), ("archive counts", archive), ("website count", archive[:1]),
                       ("X count", archive[1:])):
        b = X.iloc[[h for h, _ in pairs]].reset_index(drop=True)
        b[swap] = X.iloc[[k for _, k in pairs]][swap].values
        blocks[name] = np.arange(base, base + len(b))
        base += len(b)
        extra.append(b)
    Z = pd.concat([X.reset_index(drop=True)] + extra, ignore_index=True)
    yz = np.concatenate([np.asarray(y), np.zeros(len(Z) - len(y), dtype=int)])
    idx = np.concatenate([te, hf] + list(blocks.values()))
    say(f"training {len(tr)}, test {len(te)}, small failures {len(hf)}, swapped rows {len(idx) - len(te) - len(hf)}")
    probs = L.run_experiment(Z, yz, tr, idx, "x", [c for c in Z.columns if c not in cols], fac, tune=False,
                             log=lambda *a, **k: print(*a) if a and "fail" in str(a[0]).lower() else None)["probs"]
    if "TABPFN_TOKEN" in os.environ and "TabPFN" not in probs:
        sys.exit("Real-TabPFN did not answer (token or quota?). Nothing was written.")

    n, m = len(te), len(hf)
    pred = small[["id", "project", "first_transfer"]].copy()
    say("\n== Flagged at 0.5")
    for name, p in probs.items():
        s = p[n:n + m]
        pred["C day 30 (archive + on-chain) | " + name] = s
        t = p[:n] >= .5
        say(f"{name:20s} small failures {int((s >= .5).sum())}/{m} "
            f"   legitimate test {t[y[te] == 0].mean():.0%}   rug pulls {t[y[te] == 1].mean():.0%}")
    pred.to_csv(P("results", "honest_failures_small_predictions.csv"), index=False)
    show = pred.drop(columns=["id", "first_transfer"]).rename(columns=lambda c: c.split("| ")[-1])
    show["site"], show["X"] = X.iloc[hf][archive[0]].values, X.iloc[hf][archive[1]].values
    show["holders"] = small["holders_d30"].values
    say("\n" + show.round(2).to_string(index=False))

    say("\n== Mean number flagged when a feature group comes from a legitimate test project")
    rows = [{"Replaced": "nothing", **{k: float((p[n:n + m] >= .5).sum()) for k, p in probs.items()}}]
    at, per = n + m, []
    for name, rowsidx in blocks.items():
        rows.append({"Replaced": name, **{k: (p[at:at + len(rowsidx)] >= .5).sum() / len(legit) for k, p in probs.items()}})
        for k, p in probs.items():
            share = (p[at:at + len(rowsidx)].reshape(len(legit), m) >= .5).mean(axis=0)
            per += [{"Model": k, "Replaced": name, "id": i, "share flagged": v} for i, v in zip(small["id"], share)]
        at += len(rowsidx)
    pd.DataFrame(per).to_csv(P("results", "small_failures_swap_by_project.csv"), index=False)
    sw = pd.DataFrame(rows)
    sw.to_csv(P("results", "small_failures_swap.csv"), index=False)
    say(sw.round(1).to_string(index=False))

    say("\n== AUC gain over the first-transfer date")
    day = (g["ft"] - pd.Timestamp("2015-01-01")).dt.days.astype(float).values[te]
    yt = np.asarray(y)[te]
    if roc_auc_score(yt, day) < .5:
        day = -day
    rng, draws = np.random.default_rng(42), []
    while len(draws) < 10000:
        i = rng.integers(0, n, n)
        if 0 < yt[i].sum() < n:
            draws.append(i)
    ref = np.array([roc_auc_score(yt[i], day[i]) for i in draws])
    rows = []
    for name, p in probs.items():
        d = np.array([roc_auc_score(yt[i], p[:n][i]) for i in draws]) - ref
        lo, hi = np.percentile(d, [2.5, 97.5])
        rows.append({"Model": name, "AUC": roc_auc_score(yt, p[:n]), "AUC date": roc_auc_score(yt, day),
                     "gain": roc_auc_score(yt, p[:n]) - roc_auc_score(yt, day), "CI low": lo, "CI high": hi,
                     "p DeLong": float(L.delong_test(yt, p[:n], day)[3])})
    dg = pd.DataFrame(rows)
    dg.to_csv(P("results", "date_gain.csv"), index=False)
    say(dg.round(3).to_string(index=False))
    with open(P("results", "small_failures_check.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(LINES) + "\n")
    print("\nDone. Send back results/small_failures_check.txt")


if __name__ == "__main__":
    main()
