"""
Date-only baseline and archive-count sensitivity for the main configuration (C day 30).

Writes to out_dir:
    date_baseline.csv             AUC of the first-transfer date alone, and of every model with and
                                  without that date as a feature, on the whole test window and halves
    small_failures_x_sensitivity.csv
                                  small honest failures flagged when their X-profile capture count is
                                  as released, or set to a fixed value (an assumption, not a measurement)

Usage (place this file in scripts/)
    [export TABPFN_TOKEN=...]     adds Real-TabPFN; without it only the five classical models run
    python scripts/date_baseline.py data/TM-RugPull_v2.xlsx results/onchain_source.csv results data/honest_failures_small.csv
"""
import os
import sys

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "src")]
import eval_variants as E  # noqa: E402
import rugautopsy_pipeline as L  # noqa: E402

DATE = "First transfer (days)"


class _Captured(Exception):
    pass


def partitions(data, src, out, hf):
    """Reuse eval_variants.main up to the main configuration, so rows and split are identical."""
    got = {}

    def capture(X, y, tr, te, extra, name, cols, fac, hf=None):
        if name.startswith("C day 30"):
            got.update(X=X, y=y, tr=tr, te=te, cols=cols, hf=hf, fac=fac, ft=sys._getframe(1).f_locals["ft"])
            raise _Captured
        return [], {}

    original, E.evaluate = E.evaluate, capture
    try:
        E.main(data, src, out, hf)
    except _Captured:
        pass
    finally:
        E.evaluate = original
    return got


def main(data, src, out, hf_path):
    g = partitions(data, src, out, hf_path)
    X, y, tr, te, cols, hf, fac = (g[k] for k in ("X", "y", "tr", "te", "cols", "hf", "fac"))
    day = (g["ft"] - pd.Timestamp("2015-01-01")).dt.days.astype(float).values

    def probs(frame, use, idx):
        drop = [c for c in frame.columns if c not in use]
        return L.run_experiment(frame, y, tr, idx, "x", drop, fac, tune=False, log=lambda *a, **k: None)["probs"]

    half = (len(te) + 1) // 2
    early, late = slice(0, half), slice(half, None)

    def auc(p, s=slice(None)):
        return roc_auc_score(y[te][s], p[s])

    raw = auc(day[te])
    lr = make_pipeline(StandardScaler(), LogisticRegression()).fit(day[tr][:, None], y[tr])
    rows = [{"Input": "date alone, rank", "AUC": max(raw, 1 - raw)},
            {"Input": "date alone, logistic regression", "AUC": auc(lr.predict_proba(day[te][:, None])[:, 1])}]
    Xd = X.copy()
    Xd[DATE] = day
    plain, dated = probs(X, cols, te), probs(Xd, cols + [DATE], te)
    for m, p in plain.items():
        rows.append({"Input": f"C day 30, {m}", "AUC": auc(p), "AUC with date": auc(dated[m]),
                     "AUC earlier half": auc(p, early), "AUC later half": auc(p, late)})
    res = pd.DataFrame(rows)
    res.to_csv(os.path.join(out, "date_baseline.csv"), index=False)
    print(f"\nrug pull share: earlier half {y[te][early].mean():.3f}, later half {y[te][late].mean():.3f}")
    print(res.round(3).to_string(index=False))

    xcol = E.ARCH["start_oc"][1]
    sens = []
    for v in ("as released", 0, 1, 2, 5, 10):
        Xs = X.copy()
        if v != "as released":
            Xs.loc[Xs.index[hf], xcol] = v
        sens.append({"X capture days": v, "projects": len(hf),
                     **{m: int((p >= 0.5).sum()) for m, p in probs(Xs, cols, hf).items()}})
    sens = pd.DataFrame(sens)
    sens.to_csv(os.path.join(out, "small_failures_x_sensitivity.csv"), index=False)
    print(f"\nX count missing for {int(X[xcol].iloc[hf].isna().sum())} of {len(hf)} small honest failures")
    print(sens.to_string(index=False))


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    main(*sys.argv[1:])
