# RugAutopsy

Code, data and results for the paper *RugAutopsy: Time-Consistent and
Reproducible Forensic Triage of Rug Pulls from On-Chain and Web-Archive Evidence*
by Mohammad Pishdar, Fatemeh Shoaei, Mozafar Bag-Mohammadi and Bert Lagaisse
(KU Leuven and Ilam University). Corresponding author: Mohammad Pishdar
(mohammad.pishdar@kuleuven.be).

## What the project does

When a token project stops trading, an investigator wants to know whether the
collapse was a rug pull or an honest ending, such as a shutdown, a merger or a
migration. RugAutopsy ranks collapsed projects by how likely the collapse was
deliberate, so that analysts can decide which ones to trace first.

Two principles shape the evaluation. First, every feature carries the time at
which it becomes observable, and a model is trained only on projects whose
features and labels were known at the cutoff date. Second, the main
configuration uses only data that anyone can recompute from public sources,
with fixed dates.

## Main results

The main configuration combines two kinds of evidence: the number of days on
which the Internet Archive captured a project's website and X profile before
its first on-chain transfer, and transfer and holder statistics read from the
chain 30 days after that transfer. All numbers are ROC AUC with time-consistent
training.

| | Real-TabPFN | XGBoost | LightGBM | SVM | Logistic regression |
|---|---|---|---|---|---|
| Hold-out, 165 most recent projects | **0.761** [0.683, 0.839] | 0.724 | 0.717 | 0.737 | 0.697 |
| Rolling origin, mean over four yearly cutoffs | **0.716** | 0.689 | 0.698 | 0.694 | 0.690 |

**Honest failures.** We collected 27 Ethereum projects that ended without
fraud and never used them for training. Real-TabPFN flags 5 of them (19%),
close to its 18% false alarm rate on legitimate test projects and far below
the rate at which it flags rug pulls. This holds for well-known projects only;
see the next set.

**Small honest failures.** The 27 projects above are all well known. We added
a second set of 14 small projects, 12 on BNB Smart Chain and 2 on Ethereum,
that ended without fraud and drew little attention, each confirmed by two
reviewers. Real-TabPFN flags 10 of them (71%, 95% CI 42% to 92%), no less often
than rug pulls. The main reason is the web archive: in XGBoost, LightGBM and the
SVM, which flag 8 each, archive counts taken from legitimate test projects lower
the number to between 3.2 and 4.0 on average, while on-chain statistics taken
from them do not lower it (`scripts/small_failures_check.py`). Real-TabPFN
shows a similar pattern: 10 flagged, 3.5 with the archive counts replaced and
8.1 with the on-chain statistics replaced. A high score for
a project with little archive trace should be read with caution.

**Small legitimate projects.** Of the 24 small living projects that two reviewers
found clean and that the model can score, it flags 3.

**Search counts serve only as an upper reference.** The original collection
measured web attention with date-restricted search counts: Google results for
a project's name and website, and the number of posts by its X account. These
counts give an AUC of 0.888, but the counts alone reach 0.880 (DeLong
p = 0.65), and the launch-day X count alone reaches 0.826 on the hold-out and
0.865 over the rolling cutoffs. The searches were run in 2024 and 2025, and
several checks in the paper indicate that the counts reflect how visible a
project was at collection time rather than at launch.

**End-of-project features** read from explorer pages push the AUC to 0.965,
but the end date alone separates the test classes perfectly. These features
measure the collapse itself and are shown only as an upper bound.

## Repository layout

```
data/          TM-RugPull v2 (Excel workbook), honest failures, data README
src/           rugautopsy_pipeline.py, the main experiment pipeline
scripts/       TabPFN runner, leakage audit, reproducible feature sets,
               on-chain and archive collection, paper tables and figures
scripts/hpc/   one-command rerun with the open TabPFN checkpoint
notebooks/     Google Colab notebook
results/       every result table, prediction file and run log used in the paper
docs/          datasheet, notes on leakage, reproducibility guide
```

## Getting started

```bash
pip install -r requirements.txt

# Main pipeline with all models except TabPFN
python src/rugautopsy_pipeline.py data/TM-RugPull_v2.xlsx results_local

# Reproducible configuration, rolling origin and honest failures
python scripts/eval_variants.py data/TM-RugPull_v2.xlsx results/onchain_source.csv \
    results_local data/honest_failures.csv

# Same command on the small honest failures, scored as a test set only
python scripts/eval_variants.py data/TM-RugPull_v2.xlsx results/onchain_source.csv \
    results_local data/honest_failures_small.csv

# Small honest failures: swap test, and the AUC gain over the date with its interval
python scripts/small_failures_check.py
```

TabPFN can be run in two ways. With the Prior Labs API, set `TABPFN_TOKEN` in
the environment and run `scripts/run_with_tabpfn.py`. Without an API key,
download the open checkpoint `tabpfn-v2.5-classifier-v2.5_real.ckpt` and
rerun everything in one command:

```bash
pip install tabpfn torch
export TABPFN_MODEL_PATH=/path/to/tabpfn-v2.5-classifier-v2.5_real.ckpt
SKIP_ARCHIVE=1 bash scripts/hpc/run_all.sh
```

An independent rerun of an earlier version of these results with the open
checkpoint, on a separate GPU cluster, matched every TabPFN AUC to within
0.001 and every other result exactly. Package versions, run times and notes on
determinism are in [docs/reproducibility.md](docs/reproducibility.md).

## The dataset

TM-RugPull v2 contains 997 collected projects on eight EVM chains, mostly
Ethereum and BNB Smart Chain. Of these, 954 are used in the experiments: 565
rug pulls and 389 legitimate projects. A project counts as a rug pull when
three conditions hold together for at least 72 hours: liquidity close to zero,
no meaningful on-chain activity, and a price that can no longer be determined.
Each label was checked against incident databases and confirmed by two
experts. For this release every label and contract address was audited on
chain, and 95% of the contracts were confirmed from their own transfer
history.

No row was deleted. The 43 rows excluded from training remain in the file
together with the reason for their exclusion, and every edit is recorded in a
change log. Because the legitimate projects are established tokens that were
still alive at collection, the release also includes outside test sets: 62
small legitimate projects reviewed by two people, 27 documented honest
failures, and a further 14 small honest failures collected in December 2026.
Details are in [data/README.md](data/README.md) and
[docs/DATASHEET.md](docs/DATASHEET.md).

## Scope

RugAutopsy is a forensic tool for projects that have already collapsed. It is
not an early-warning system. The reproducible features do not depend on the
end date and could in principle be computed 30 days after launch, but that
setting has not been evaluated.

## Citation

If you use the code or the data, please cite the paper and the dataset:

```bibtex
@misc{pishdar2026rugautopsy,
  title  = {{RugAutopsy}: Time-Consistent and Reproducible Forensic Triage of Rug Pulls from On-Chain and Web-Archive Evidence},
  author = {Pishdar, Mohammad and Shoaei, Fatemeh and Bag-Mohammadi, Mozafar and Lagaisse, Bert},
  year   = {2026},
  note   = {Under review}
}

@inproceedings{pishdar2026tmrugpull,
  title     = {{TMRugPull}: A Temporally Sound Multimodal Dataset for Early {RugPull} Detection},
  author    = {Pishdar, Mohammad and Lagaisse, Bert and Shoaei, Fatemeh and Bag-Mohammadi, Mozafar and Karami, Mojtaba},
  booktitle = {11th IEEE European Symposium on Security and Privacy (EuroS\&P)},
  address   = {Lisbon, Portugal},
  year      = {2026}
}
```

## License

The code is released under the MIT License (see [LICENSE](LICENSE)). The
dataset is released under CC BY 4.0.
