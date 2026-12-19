"""Builds data/honest_failures.csv, the projects that ended without fraud, for scripts/eval_variants.py.

Inputs (all in data/):
  honest_failures_list.csv            the reviewed list: id, project, symbol, address, event, source
  honest_failures_onchain.csv         transfers, holders and concentration 7, 14 and 30 days after the
                                      first transfer (scripts/hpc/honest_failures_onchain.py)
  honest_failures_wayback_counts.csv  Internet Archive capture days up to the first transfer
                                      (scripts/wayback_collect.py with WAYBACK_TARGETS/WAYBACK_OUT)
"""
import os

import pandas as pd

D = os.path.join(os.path.dirname(__file__), "..", "..", "data")
lst = pd.read_csv(os.path.join(D, "honest_failures_list.csv"))
oc = pd.read_csv(os.path.join(D, "honest_failures_onchain.csv"))
wb = pd.read_csv(os.path.join(D, "honest_failures_wayback_counts.csv"))
wb["id"] = wb["row"].str.replace("HF", "").astype(int)
# the first transfer is taken from the on-chain file (computed from the token's own transfers)
out = lst.drop(columns=["first_transfer"]).merge(oc.drop(columns=["project", "symbol"], errors="ignore"),
                                                 on=["id", "address"], how="left", validate="one_to_one")
out = out.merge(wb[["id", "wb_site_start_oc", "wb_x_start_oc"]], on="id", how="left", validate="one_to_one")
out["Archived website days (on-chain start)"] = out.pop("wb_site_start_oc")
out["Archived X profile days (on-chain start)"] = out.pop("wb_x_start_oc")
out["Blockchain"], out["Consensus Mechanism"] = "ETH", "POS"     # same coding as the dataset
missing_oc = out["transfers_d30"].isna().sum()
missing_wb = out["Archived website days (on-chain start)"].isna().sum() + out["Archived X profile days (on-chain start)"].isna().sum()
assert len(out) == len(lst) and out["first_transfer"].notna().all(), "on-chain file incomplete"
if missing_oc or len(wb) < len(lst):
    print(f"warning: {missing_oc} projects without day-30 statistics, {len(lst) - len(wb)} without archive counts")
print(f"{missing_wb} empty archive cells (no website/handle, or host excluded from the archive)")
out.to_csv(os.path.join(D, "honest_failures.csv"), index=False)
print(f"{len(out)} projects written to data/honest_failures.csv")
