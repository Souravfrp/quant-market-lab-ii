# My historical robustness dashboard

I evaluate 56 disjoint five-session target windows (2022-01–2026-08), after 36 earlier monthly calibration windows. I use the original verified adjusted-close history and evaluate five methods across eight assets. This is a separate **retrospective** experiment, not a new prospective forecast archive.

## My SPY results

| Method | MAE (pp) | RMSE (pp) | Coverage | Mean interval width (pp) | Interval score (pp) |
| --- | --- | --- | --- | --- | --- |
| Constant | 0.3632 | 0.5541 | 96.4% | 1.8573 | 2.4965 |
| Rolling-20 | 0.3836 | 0.5929 | 94.6% | 1.9145 | 3.0434 |
| Ridge | 0.3265 | 0.5075 | 92.9% | 1.5270 | 2.5111 |
| EWMA | 0.3695 | 0.5483 | 94.6% | 1.8759 | 2.7537 |
| Ridge + EWMA | 0.3237 | 0.4996 | 94.6% | 1.7655 | 2.6660 |

I interpret intervals using both coverage and width rather than rewarding an arbitrarily wide interval.

![My historical SPY uncertainty audit](spy_interval_audit.png)

## My cross-asset results

![My cross-asset metrics](cross_asset_metrics.png)

I see heterogeneity across assets; I do not interpret low forecasting error as a reason to buy or sell an asset.

## My paired statistical comparisons

![My two-block-length comparison](paired_bootstrap_intervals.png)

I interpret negative differences as lower mean absolute error on matched historical windows. I do not infer general superiority from exploratory percentile intervals.

## My SPY regime diagnostics

| Regime | Method | Windows | MAE (pp) | Coverage |
| --- | --- | --- | --- | --- |
| ordinary | Constant | 41 | 0.2835 | 100.0% |
| ordinary | Rolling-20 | 41 | 0.2566 | 97.6% |
| ordinary | Ridge | 41 | 0.2362 | 97.6% |
| ordinary | EWMA | 41 | 0.2614 | 97.6% |
| ordinary | Ridge + EWMA | 41 | 0.2377 | 97.6% |
| elevated | Constant | 15 | 0.5812 | 86.7% |
| elevated | Rolling-20 | 15 | 0.7307 | 86.7% |
| elevated | Ridge | 15 | 0.5732 | 80.0% |
| elevated | EWMA | 15 | 0.6651 | 86.7% |
| elevated | Ridge + EWMA | 15 | 0.5588 | 86.7% |

I define elevated regimes from the prior SPY 20-session RMS and an expanding historical 75th percentile, not the realized target. I retain the counts because the groups can be small.

I preserve [asset metrics](asset_metrics.csv), [regime metrics](regime_metrics.csv), [paired bootstrap estimates](paired_bootstrap.csv), [per-window SPY evidence](windows_SPY.csv), [all source hashes](manifest.json), and [the research method and limitations](../../docs/robustness_study_2026.md).
