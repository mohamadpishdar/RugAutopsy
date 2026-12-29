"""
Archive counts limited to the 12 months before the first transfer (main configuration, C day 30).

    [export TABPFN_TOKEN=...]
    python scripts/window_sensitivity.py [out_dir]

Reads results/wayback/capture_days_12m.csv (capture days of every project whose first capture is
older than the window). For all other measured projects the 12-month count equals the released count:
it is zero, or every capture already lies inside the window. Counts are replaced in training, test and
the documented honest failures alike. Writes window_sensitivity.csv.
Needs date_baseline.py in scripts/.
"""
import os
import sys

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ROOT, "src")]
import date_baseline as D  # noqa: E402
import eval_variants as E  # noqa: E402
import rugautopsy_pipeline as L  # noqa: E402


def P(*a):
    return os.path.join(ROOT, *a)


def main(out):
    data = P("data", "TM-RugPull_v2.xlsx")
    g = D.partitions(data, P("results", "onchain_source.csv"), out, P("data", "honest_failures.csv"))
    X, y, tr, te, cols, hf, fac = (g[k] for k in ("X", "y", "tr", "te", "cols", "hf", "fac"))

    raw = pd.read_excel(data, sheet_name="data")
    raw.columns = [" ".join(str(c).split()) for c in raw.columns]
    keys = {i: str(r + 2) for i, r in enumerate(raw.index[raw["Use in training"].astype(str).str.lower() != "no"])}
    keys.update(zip(hf, "HF" + pd.read_csv(P("data", "honest_failures.csv"))["id"].astype(str).str.replace("HF", "")))
    c1 = pd.read_csv(P("results", "wayback", "wayback_counts.csv"), dtype={"row": str}).drop_duplicates("row")
    c2 = pd.read_csv(P("data", "honest_failures_raw", "honest_failures_wayback_counts.csv"), dtype={"row": str})
    counts = pd.concat([c1, c2]).set_index("row")
    days = pd.read_csv(P("results", "wayback", "capture_days_12m.csv"), dtype={"row": str}).set_index(["row", "kind"])

    X12, changed, missing = X.copy(), 0, []
    scored = np.concatenate([tr, te, hf])
    for pos in scored:
        k = keys.get(pos)
        if k not in counts.index or pd.isna(counts.start_oc[k]):
            continue
        lo = int((pd.Timestamp(str(int(counts.start_oc[k]))) - pd.DateOffset(months=12)).strftime("%Y%m%d"))
        for kind, col, f in (("site", E.ARCH["start_oc"][0], "wb_site"), ("x", E.ARCH["start_oc"][1], "wb_x")):
            n, first = counts[f + "_start_oc"][k], counts[f + "_first"][k]
            if not n > 0 or first >= lo:
                continue
            if (k, kind) not in days.index:
                missing.append((k, kind))
                continue
            v = float(days.count_12m[(k, kind)])
            changed += v != X.iloc[pos][col]
            X12.iloc[pos, X12.columns.get_loc(col)] = v
    print(f"\nscored projects {len(scored)}; counts changed by the window {changed}; not collected {missing}")

    idx, res = np.concatenate([te, hf]), {}
    for label, frame in (("all", X), ("12m", X12)):
        res[label] = L.run_experiment(frame, y, tr, idx, "x", [c for c in frame.columns if c not in cols], fac,
                                      tune=False, log=lambda *a, **k: None)["probs"]
    n, rows = len(te), []
    leg = y[te] == 0
    for m in res["all"]:
        a, b = res["all"][m], res["12m"][m]
        rows.append({"Model": m, "AUC all captures": roc_auc_score(y[te], a[:n]), "AUC 12 months": roc_auc_score(y[te], b[:n]),
                     "legitimate flagged, all": int((a[:n][leg] >= .5).sum()), "legitimate flagged, 12 months": int((b[:n][leg] >= .5).sum()),
                     "honest failures flagged, all": int((a[n:] >= .5).sum()), "honest failures flagged, 12 months": int((b[n:] >= .5).sum()),
                     "legitimate": int(leg.sum()), "honest failures": len(hf)})
        if hasattr(L, "delong_test"):
            r = L.delong_test(y[te], a[:n], b[:n])
            rows[-1]["DeLong p"] = float(r[3])
    t = pd.DataFrame(rows)
    t.to_csv(os.path.join(out, "window_sensitivity.csv"), index=False)
    print(t.round(3).to_string(index=False))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else P("results"))
