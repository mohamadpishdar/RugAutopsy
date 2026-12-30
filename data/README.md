# TM-RugPull, version 2

`TM-RugPull_v2.xlsx` is the dataset used in the RugAutopsy paper. The pipeline reads
the first sheet, `data`; the other sheets document it.

| Sheet | Content |
|---|---|
| `data` | 1059 projects, one per row: the 997 collected projects (596 rug pulls, 401 legitimate) followed by the 62 small legitimate projects described below (spreadsheet rows 999 to 1060). 954 of the 997 are used in the paper; the column `Use in training` says which and `Exclusion reason` why. |
| `README` | Short description of the workbook. |
| `Collection protocol` | How a new project should be collected, step by step. |
| `Column dictionary` | Every column, its name in the paper, when it is measured and its observation tier. |
| `Review list` | Every known issue, with the decision taken (see below). |
| `Change log` | Every cell changed relative to version 1. |
| `Horizon features` | Template for point-in-time on-chain features. The values used in the paper are in `results/onchain_source.csv`; `results/onchain_horizons.csv` holds an earlier collection. |
| `New projects (template)` | Template for adding projects, with one example row. |

## Changes from version 1

- 69 numeric values stored as text (thousand separators, non-breaking spaces)
  were converted to numbers.
- Cells holding a dash, a project name or a date in a numeric column were
  emptied.
- `FTM` and `FANTOM` were merged into `FANTOM`.
- A misspelled column header was corrected.
- Four columns were added: `Contract address` (filled in later, see On-chain checks below),
  `Label confirmation date` (end date plus 72 hours for rug pulls),
  `End date meaning` (collapse date for rug pulls; end of observation, i.e. the
  data collection date, for legitimate projects) and `Selection source`.

The team that collected the data confirmed that the end date of a legitimate
project is the end of observation. 294 of the 401 legitimate projects have an
end date between 1 November 2024 and 31 January 2025. The other 107 had end
dates outside that window (103 earlier, 4 later) and were reset to 8 December
2024, the median of the window. The original values are kept in the last column
of the `data` sheet (`project end date (original)`), and every change is listed
in `Change log`.

Three rows of version 1 were dropped while preparing version 2, because they
were errors rather than projects. FARM Reward Token and qiibeeToken each
appeared twice, once as a rug pull and once as legitimate. Their Etherscan
transfer histories (checked 6 November 2026) show that FARM never had a gap of
72 hours or more before November 2026 and that QBX faded gradually rather than
collapsing, so the rug-pull rows were dropped and the legitimate rows kept.
Kizuna AI had an end date before its start, and on chain the token still has
liquidity and daily trading, so it does not meet the rug-pull definition.
NOVAMIND's end date, which also preceded its start, was corrected to 3 May 2024
from its on-chain history. No other label was changed. Because of the reset,
results computed on version 2 are not identical to those on version 1.

## Rows excluded from the experiments (November 2026)

From this point on, no row was deleted. 43 of the 997 rows are kept but marked
`Use in training = no`, with the reason in `Exclusion reason`:

- 21 rug-pull rows that the source database lists as rug pulls, but whose
  contract shows no liquidity collapse on chain;
- 16 repeated collections of the same project (same website and X account or
  same contract, same chain and label). The copy with the latest collection
  is used;
- 2 contracts recorded once as a rug pull and once as legitimate;
- 3 rug-pull labels that a second review of public incident reports does not
  support, for example the official Contentos token, whose pool kept trading
  after the recorded end;
- 1 legitimate label judged doubtful: COS, which the review found likely to be
  the COSS exchange token, with rug-pull signs.

Four labels that the reviews disputed were decided by the authors: Frontfanz,
Arken and Nabox keep their rug-pull label, and COS is excluded as above.

Set `RUGAUTOPSY_USE_ALL_ROWS=1` to use every original row. The paper reports this
as a sensitivity analysis.

## Small legitimate projects (rows 999 to 1060)

The legitimate class leans toward large, well-known projects. To test whether
the models learned "obscure" rather than "fraudulent", 62 small-cap tokens
(37 on Ethereum, 25 on BNB Smart Chain) were sampled from CoinGecko in
November 2026. They have no search counts, so they are never used for
training (`Candidate suitability` is filled only for them, and the pipeline
drops them by that column). Two reviewers searched each one for scam and
rug-pull reports and agreed on a verdict, recorded in
`Manual review, two reviewers, consensus (Nov 2026)`:

| Verdict | Projects |
|---|---:|
| clean: no scam or rug-pull reports found | 40 |
| close to clean: almost no signs | 1 |
| unclear: a few warning signs | 15 |
| close to many reports: more signs than unclear | 1 |
| many scam or rug-pull reports | 5 |

The paper pools each "close to" verdict with its neighbor (41 clean, 15 with
a few signs, 6 with many reports) and reports how often the reproducible
models flag each group.

## Internet Archive captures

For every project, the number of days on which the Internet Archive captured
the website and the X profile was counted up to the recorded start date and
midpoint, and up to the on-chain start date (first transfer) and its midpoint.
The columns start with `Archived`, the date of collection is in
`Archive counts collected on`, and `Archive measurement note` explains
individual cases. Unlike search counts, these values can be measured again
(`scripts/wayback_collect.py`).

## On-chain checks

Contract addresses were searched on DexScreener and CoinGecko and confirmed
from each token's transfer history (symbol, launch time, and a transfer count
that fits the row). Many rug pulls copy the name of a famous token; the count
check rejected matches with the original token. The confirmed addresses, the
first on-chain transfer and the gap between it and the recorded start date are
in the `data` sheet; 95% of the contracts were confirmed from their own transfer
history. Transfer, holder and concentration features 7, 14 and 30 days after the
first transfer are in `results/onchain_source.csv`. The file
`external/coingecko_coins_list.json` is the CoinGecko coin list used by
`scripts/find_addresses_dex.py` to match project names to contract addresses.

For confirmed rug pulls, `results/collapse_audit_*.csv` compares transfers in the
month before and after the recorded end date, and `results/liquidity_check.csv`
measures the token's main V2 pool. The verdicts are hints, not labels; rows
whose activity continued are flagged in `Quality flags` and left out in a
sensitivity analysis. `results/label_review.csv` lists them.

## Known issues

The `Review list` sheet records every known issue and what was done about it:

- 4 projects whose end date preceded their start date. All are resolved: two
  legitimate projects through the end-date reset, NOVAMIND corrected and
  Kizuna AI removed.
- 27 projects whose start date precedes the launch of the chain they are
  recorded on. 21 are on BNB Smart Chain, and about a third of those are
  Binance-Peg tokens whose start date refers to the original token on
  Ethereum. These dates are left as recorded. They do not affect the
  reproducible configuration, which takes the first on-chain transfer as the
  start.
- 29 rows whose transaction count is 25, the explorer's default page size
  rather than a count. The value is left in the workbook, and the pipeline
  reads it as missing. The transaction count is an end-tier feature and is
  used only in the reference configurations.
- The repeated projects and contested labels described above, which are
  excluded from the experiments.

The search counts cannot be collected again in the same form, because search
indexes change. They were collected in 2024 and 2025 with a date filter set to
the launch day and to the midpoint. The name and website counts are Google
results. The two X-account columns are named "Google results for project x
profile" for historical reasons, but they hold the number of posts by the
project's X account, counted with X's own date-restricted search. The
launch-day column says "first days", but the search covered the launch day
only, like the other launch-day columns. Because every search was answered from
what the search engine held at collection time, the counts may reflect how well
known a project was then rather than on the chosen day. The paper therefore
treats them as an upper reference only; see `docs/leakage.md`.

## Observation tiers

| Tier | Features |
|---|---|
| launch | Archive counts up to the start; blockchain; consensus mechanism; nominally also the launch-day search hits (collected in 2024 and 2025, see above) |
| day 30 | On-chain statistics 30 days after the first transfer (transfers, holders, top-10 share, HHI, Gini) |
| midpoint | Max price in quarters 1 and 2; archive counts up to the midpoint; nominally also the midpoint search hits |
| end | Project duration; max price in quarters 3 and 4; transaction count; token concentration; holder variances; initial supply; initial deposits |

End-tier values were read from block-explorer pages at collection time and,
for rug pulls, describe the token after its collapse. They are used only in
the reference configurations of the paper.

## Honest failures (December 2026)

The legitimate projects in the dataset were still alive at collection, so the
dataset alone cannot show whether the models separate rug pulls from projects
that died without fraud. We therefore collected 27 Ethereum token projects that
ended in an announced shutdown, a merger or migration, a regulatory closure or
a bankruptcy, each with the source of the announcement. Their contracts were
checked on Etherscan (token name and symbol). They are used only as a test set,
never for training, and only with the reproducible feature sets (archive counts
and on-chain statistics 30 days after the first transfer). Search counts for
them would have the same problem as for the rest of the data.

`honest_failures.csv` is the only file the experiments read. The other four
are the inputs of the collection steps and let anyone rebuild it:

| File | Content |
|---|---|
| `honest_failures.csv` | everything merged, as read by `scripts/eval_variants.py` (built by `scripts/hpc/build_honest_failures.py`) |
| `honest_failures_list.csv` | the reviewed list, with sources |
| `honest_failures_onchain.csv` | on-chain statistics 7, 14 and 30 days after the first transfer, and main-pool liquidity in December 2026 (`scripts/hpc/honest_failures_onchain.py`) |
| `honest_failures_wayback_targets.csv` | website and X handle queried in the Internet Archive |
| `honest_failures_wayback_counts.csv` | the archive counts (`scripts/wayback_collect.py`) |

## Small honest failures (December 2026)

The honest failures above are all well-known Ethereum projects. To repeat the
test on smaller and less visible tokens, we collected a second set of 14
projects that ended without fraud, 12 on BNB Smart Chain and 2 on Ethereum,
with no venture backing and little press. All moved to a new contract. Two
reviewers confirmed each one by consensus.

An earlier version listed 18. Openfabric was removed because the same contract
is a legitimate project in the main dataset. Bamboo, Bored Token and CryptoUnity
were removed because we could not show that they had not yet been replaced or
closed 30 days after the first transfer. The last three are kept in
`honest_failures_raw/honest_failures_small_excluded.csv`.

The `source` column links to the project's announcement where we found one, and
otherwise to the token page on the block explorer, which carries the migration
notice. `event year` is given only where the year is known.

`honest_failures_raw/honest_failures_small_wayback.csv` lists the website and X
handle queried, where the handle was found, both counts (successful captures
only, as for the main dataset) and the evidence that the project had not yet
been replaced at day 30.

Real-TabPFN flags 10 of the 14. Its probabilities come from the Prior Labs
client, except for Drone, whose value was computed with the open weights. The
swap test that the paper reports for Real-TabPFN on these 14 projects was also
run with the open weights.

`honest_failures_small.csv` has the same 37 columns as `honest_failures.csv`
and is read the same way by `scripts/eval_variants.py`, as a test set only.
