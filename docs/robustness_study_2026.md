# My historical robustness study | December 2026

I use this study to examine whether my earlier conclusions survive a larger matched historical sample, rather than judging a method on three prospective windows. I preserve every original forecast, input and evaluation. The historical replay below is **not** a new frozen prospective forecast or a trading experiment.

## My study design and source evidence

| Component | My recorded choice |
| --- | --- |
| Original daily adjusted closes | [Verified original snapshot](../data/raw/original_august_verified/adjusted_close.csv), [provenance](../data/raw/original_august_verified/provenance.json) |
| Session calendar | [Saved NYSE sessions](../data/raw/yahoo_2026-10-08/nyse_sessions.csv) |
| Price span | 2 January 2015 through 31 August 2026; 2,932 matched sessions, eight ETFs |
| Universe | SPY, QQQ, IWM, TLT, GLD, USO, EEM, VNQ |
| Calibration | 36 monthly windows, January 2019 through December 2021 |
| Assessment | 56 monthly windows, January 2022 through August 2026 |
| Target | First five sessions per month, immediately after the preceding close |
| Matched observations | 448 asset-window observations, 2,240 assessment method scores |
| Fixed settings | [My machine-readable experiment configuration](../configs/robustness_2026.json) |

I verify both input files by SHA-256 before calculating anything. I use the snapshot downloaded from Yahoo Finance using adjusted closes, not a fresh series that could have revised the historical inputs. I do not have an original retrieval timestamp or a complete vintage history, so this replay is not proof of point-in-time data availability. I retain [the earlier input verification](original_august_verification.md).

## My mathematical method

I define the daily log return as r(t) = log(P(t)/P(t-1)). My target at origin t is the square root of the mean of the next five squared daily log returns. I report percentage points (pp) by multiplying decimal RMS errors by 100; 0.01 in decimal equals 1 pp.

At every historical origin, I build trailing features using the known prefix only. My expanding training set includes daily feature/label pairs only after the label's fifth return has occurred. I require at least 504 complete rows. I fit scalers and Ridge coefficients on that training set, never on the assessment target.

- **Constant:** mean of completed training labels.
- **Rolling-20:** square root of the previous 20 squared daily returns' mean.
- **Ridge:** standardized current signed return, trailing 20-return sample SD and cross-sectional daily return dispersion; fixed L2 coefficient 1.
- **EWMA:** square root of weighted squared-return variance; fixed decay 0.94, with a 20-return seed.
- **Ridge + EWMA:** Ridge with the additional EWMA RMS feature.

I truncate negative Ridge predictions to zero. I fix the settings for this extension rather than optimize them against the assessment outcomes. The daily training labels overlap; my 56 monthly assessment targets do not. Non-overlapping outcomes are not necessarily independent. My original August-cutoff forecasts had a longer horizon before the target; this immediate-origin design does not replicate that prospective task. I compare methods only within this matched design.

I calculate MAE as the average absolute prediction error and RMSE as the square root of the mean squared prediction error. My full calculation tables retain method, asset, origin, target dates, last completed training label, prediction, realization, errors and calibration evidence.

## My uncertainty and dependence checks

I use the previous 36 completed monthly absolute residuals for each asset and method. I take the 34th smallest residual, using ceil((36+1) × 0.90). The interval is the point estimate plus or minus this radius, with the lower bound truncated at zero. I calculate empirical coverage, mean width and the interval score: width plus 2/0.10 times any distance outside the bounds. I do not claim finite-sample distribution-free coverage under market dependence; I use the residual order statistic as an empirical calibration rule.

For each candidate I subtract the matched Rolling-20 absolute error, month by month. I calculate the mean difference and resample 5,000 circular blocks of three and six months with a fixed seed. For the pooled comparison I average the eight assets within each month before resampling; I keep shared month effects together instead of treating 448 observations as independent. I report empirical 2.5th and 97.5th percentile limits. These are exploratory intervals, not simultaneous tests or proof of model superiority. The small sample, block-length sensitivity, changes in the return distribution and multiple comparisons limit inference.

I classify the origin as elevated when SPY's trailing 20-return RMS meets or exceeds the expanding 75th percentile of its strictly earlier trailing RMS values. This creates a shared, origin-known regime for all assets (41 ordinary and 15 elevated assessment windows). I use only origin-known features rather than grouping by the realized target.

## My measured results

I present the complete results in [my historical dashboard](../results/robustness_2026/dashboard.md).

| SPY method | MAE (pp) | RMSE (pp) | Empirical 90% interval coverage | Mean interval width (pp) |
| --- | ---: | ---: | ---: | ---: |
| Constant | 0.3632 | 0.5541 | 96.4% | 1.8573 |
| Rolling-20 | 0.3836 | 0.5929 | 94.6% | 1.9145 |
| Ridge | 0.3265 | 0.5075 | 92.9% | 1.5270 |
| EWMA | 0.3695 | 0.5483 | 94.6% | 1.8759 |
| Ridge + EWMA | 0.3237 | 0.4996 | 94.6% | 1.7655 |

I observe a 15.6% smaller retrospective SPY MAE for Ridge + EWMA relative to Rolling-20. Its matched mean error difference is -0.0599 pp, with empirical 95% intervals of [-0.1240, -0.0015] pp and [-0.1183, -0.0075] pp for three- and six-month blocks. The upper limits are close to zero. I cannot infer reliable future superiority from these exploratory comparisons. I also observe larger errors in elevated regimes and variation across the eight assets.

![My cross-asset metrics](../results/robustness_2026/cross_asset_metrics.png)

I keep the [full per-asset metrics](../results/robustness_2026/asset_metrics.csv), [regime tables](../results/robustness_2026/regime_metrics.csv), [paired bootstrap tables](../results/robustness_2026/paired_bootstrap.csv), and [window-level records for every asset](../results/robustness_2026/). I measure risk magnitude and forecasting error, not prices, return direction, investment returns or trading performance.

## My reproducibility checks

I run the experiment offline against the archived files. I pin the core numerical-library versions; I do not overwrite an existing output directory. I log input checks, window counts and output completion as structured events. I record configuration, source-code and output SHA-256 hashes in [my manifest](../results/robustness_2026/manifest.json).

```bash
python -m pip install -r requirements-research.txt
python -m unittest discover -s tests -v
python -m src.robustness_study --verify --output results/robustness_2026
python -m src.robustness_study --output results/rebuilt_robustness
python -m src.verify_robustness_rebuild results/robustness_2026 results/rebuilt_robustness
```

I include [45 automated tests](../tests/) (34 existing and 11 added). My added checks verify source integrity, dates, target separation, hand-computed targets, future-data and prefix invariance, chronology, interval scores, calibration rank, bootstrap reproduction and saved outputs. I rebuild and compare all 11 numerical CSV tables within a declared numerical tolerance; figures and files also have individual archive hashes.

I define a [GitHub Actions workflow](../.github/workflows/research-validation.yml) to run tests, regenerate the study and compare the numerical outputs on pushes and pull requests. I distinguish the local test result from a remotely completed workflow. I include a [container recipe](../Dockerfile.research) for another reproducibility route; I have not executed the Docker build in my local validation environment. The dependency pins cover core packages rather than a transitive lockfile.

## My limitations and next research question

I separate the historical analysis from the untouched [prospective forecast archives](../forecasts/) and [October–December evaluation](november_december_2026_evaluation.md). I have not demonstrated generalization to independent future windows or eliminated all possible retrospective design and data-vintage biases. Before claiming a stable improvement, I would pre-register a further untouched evaluation period and examine more independent outcomes, uncertainty and alternative specifications. This is an offline statistical research study, not a deployed market system.
