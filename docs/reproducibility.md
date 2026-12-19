# Reproducing the results

## Environment

The results in `results/` were produced with Python 3.13 and the package
versions pinned in `requirements.txt` (scikit-learn 1.9.0, XGBoost 3.4.1,
LightGBM 4.7.0, imbalanced-learn 0.14.2, tabpfn-client 0.7.1). The random seed
is 42 for every stochastic step: SMOTE, the models, the bootstrap, permutation
importance and the matched-subsample draws.

## Steps

```bash
pip install -r requirements.txt

# 1. Main experiments without TabPFN (about 30 minutes on a laptop)
python src/rugautopsy_pipeline.py data/TM-RugPull_v2.xlsx results_local

# 2. The same with Real-TabPFN. The key is read from the environment only.
export TABPFN_TOKEN=...            # from https://ux.priorlabs.ai
python scripts/run_with_tabpfn.py data/TM-RugPull_v2.xlsx results

# 3. Leakage audit (single-feature AUCs, matched-subsample control)
python scripts/leakage_audit.py data/TM-RugPull_v2.xlsx results

# 3b. Sensitivity checks: without the rows flagged for review, with the original
#     end dates of legitimate projects, and with every row of the file
#     (TabPFN runs here if the key is set)
python scripts/sensitivity_flagged.py data/TM-RugPull_v2.xlsx results

# 3c. Reproducible feature sets (the main configuration of the paper): Internet
#     Archive counts and day-30 on-chain statistics for projects that lasted at
#     least 30 days after their first transfer, with the rolling origin, flag
#     rates on the 62 small legitimate projects and scores for the 27 honest
#     failures
python scripts/eval_variants.py data/TM-RugPull_v2.xlsx results/onchain_source.csv results data/honest_failures.csv

# 4. Figures, tables and the numbers quoted in the paper
python scripts/make_paper_assets.py data/TM-RugPull_v2.xlsx results paper
python scripts/make_audit_assets.py data/TM-RugPull_v2.xlsx results paper

# 5. The paper
cd paper && latexmk -pdf main.tex
```

## Without an API key: the open TabPFN checkpoint

The same model is available as open weights
(`tabpfn-v2.5-classifier-v2.5_real.ckpt`). `scripts/hpc/tabpfn_client/` is a
small stand-in for the `tabpfn-client` package that runs this checkpoint
locally, so the scripts above work unchanged:

```bash
pip install tabpfn torch
export TABPFN_MODEL_PATH=/path/to/tabpfn-v2.5-classifier-v2.5_real.ckpt
SKIP_ARCHIVE=1 bash scripts/hpc/run_all.sh     # steps 1 to 4, about 2 to 3 hours on one GPU
```

An independent rerun of an earlier version of the results in this way, on
the KU Leuven wICE cluster, matched every TabPFN AUC to within 0.001 and every
other result exactly. Without `SKIP_ARCHIVE=1` the script first collects the
archive counts of the honest-failure projects, which needs access to
web.archive.org.

## Notes on the API

Step 2 sends the training and test features (never the project names) to the
Prior Labs API. Permutation importance with TabPFN needs more API tokens than a monthly free
quota allows, so `scripts/run_with_tabpfn.py` computes it for the local models
only. With the open checkpoint, set `TABPFN_PERMUTATION=1` to include TabPFN. The
sensitivity checks include TabPFN for both feature sets.

## Rows used

The data sheet has a `Use in training` column. Rows marked `no` stay in the file
with their `Exclusion reason` and are skipped by the pipeline; set
`RUGAUTOPSY_USE_ALL_ROWS=1` to use every row. A transaction count of exactly 25 is
the explorer's default page size, not a count, and is read as missing.

## Rebuilding the on-chain evidence (optional)

The files `results/onchain_source.csv`, `results/onchain_horizons.csv`, `results/collapse_audit_*.csv`, `results/wayback/` and
`results/liquidity_check.csv` are released, so the steps above do not need any
blockchain access. To rebuild them you need an Etherscan key (Ethereum,
Polygon, Arbitrum) and a NodeReal endpoint (BNB Smart Chain, archive access),
both read from the environment only:

```bash
export ETHERSCAN_API_KEY=...  NODEREAL_URL=...
# candidate addresses from DexScreener and CoinGecko
python scripts/find_addresses_dex.py data/TM-RugPull_v2.xlsx results/address_candidates.csv
# confirm each candidate from its transfer history and compute day-7/14/30 features
python scripts/onchain_horizons.py data/TM-RugPull_v2.xlsx results/address_candidates.csv results/hz_raw.csv
# merge and apply the transfer-count identity check
python scripts/finalize_horizons.py data/TM-RugPull_v2.xlsx results/onchain_horizons.csv results/hz_raw.csv
# transfer activity and pool liquidity around the recorded end date
python scripts/audit_collapse.py data/TM-RugPull_v2.xlsx results/onchain_horizons.csv results/collapse_audit_eth.csv
python scripts/liquidity_check.py data/TM-RugPull_v2.xlsx results/onchain_horizons.csv results/liquidity_check.csv
# integrity checks
python scripts/verify_dataset.py data/TM-RugPull_v2.xlsx results/onchain_horizons.csv
```

`onchain_horizons.py` can be split across workers with `SHARD=i/n` and
restricted to chains with `ONLY_CHAINS`. Free API tiers make the full run take
several hours, mostly for large legitimate tokens.

## Honest failures (optional rebuild)

`data/honest_failures.csv` is released. To rebuild it, set `ETHERSCAN_API_KEY`
and run `python scripts/hpc/honest_failures_onchain.py` (day-30 statistics and
pool liquidity), then `python scripts/hpc/collect_honest_failure_archive.py`
(archive counts and the merged file). Both scripts can be stopped and
restarted.

## Portability

`admissible_train()` copies its mask before writing to it, so the pipeline
runs on pandas 2 and 3, and the paper scripts avoid platform-specific date
formats, so they also run on Windows.

## Determinism

The local models are deterministic for a fixed seed and package versions.
TabPFN is called with a fixed `random_state`, and repeated calls during our
runs returned identical probabilities, but the hosted service may change the
model behind a checkpoint name. `results/tabpfn_info.json` records the client
version and parameters used.

## Google Colab

`notebooks/RugAutopsy_colab.ipynb` clones the repository and first runs the
main configuration of the paper (C day 30) together with the honest failures.
A comparison cell then prints the AUC of each model next to the released value.
The search-based reference sets and the leakage audit follow. TabPFN is
optional: the notebook asks for a Prior Labs API key at run time, and pressing
Enter without a key runs the other five models. The key is hidden while it is
typed, is kept only in the environment of the session, and is never printed or
written to a file.