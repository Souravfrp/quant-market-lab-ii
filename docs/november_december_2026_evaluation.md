# My completed November and December 2026 forecast evaluation

**Research record: 18 December 2026.** I evaluate previously frozen forecasts of the magnitude of SPY's daily movements, not market direction, trading returns or the whole month's volatility. I preserve the original October reconciliation, provisional November report and pre-window December record.

## What I found
| Window | Observed daily RMS | Closest original method | Smallest absolute error (pp) |
| --- | --- | --- | --- |
| October | 0.5263% | Rolling-20 | 0.0517 |
| November | 2.1650% | Constant | 1.2853 |
| December | 0.8835% | Constant | 0.0018 |

![My original three-window comparison](../results/figures/nov_dec_2026/original_three_window_comparison.png)

I found that November's observed RMS was about 4.11 times October's. All three original forecasts underestimated November. December was much closer: the constant baseline was only 0.0018 percentage points below the observed value. I compare errors on the same target and unit, and I retain negative results rather than selecting only the favorable ones. I use the three windows as descriptive evidence, not a general model ranking or evidence of trading profitability.

## What I measured and why I needed six prices

I use the first five scheduled US trading sessions of each target month. I take the preceding trading session as the return anchor. I do not add zero returns for weekends or holidays.

| Window | Anchor | Five sessions |
|---|---|---|
| October | September 30 | October 1, 2, 5, 6, 7 |
| November | October 30 | November 2, 3, 4, 5, 6 |
| December | November 30 | December 1, 2, 3, 4, 7 |

I denote the adjusted close on session $t$ by $A_t>0$. For the five consecutive session returns, I calculate

$$r_t=\ln(A_t/A_{t-1}),\qquad Y=\sqrt{\frac{1}{5}\sum_{t=1}^{5}r_t^2}.$$

I report $100Y$ as daily RMS in percent, without demeaning or annualizing it. I separately compute the population standard deviation $s=\sqrt{\frac15\sum_t(r_t-\bar r)^2}$, the mean log return $\bar r$, and the five-session simple return $A_5/A_0-1$. I can check the identity $Y^2=s^2+\bar r^2$. I calculate these measures for all eight ETFs; only SPY has archived forecasts.

For forecast $\widehat Y$, I use signed error $e=\widehat Y-Y$, absolute error $|e|$ and squared error $e^2$. I display $100e$ and $100|e|$ in **percentage points (pp)**; I retain decimal units in the CSVs. I summarize each method across matched windows with $\mathrm{MAE}=\frac1n\sum|e_i|$ and $\mathrm{RMSE}=\sqrt{\frac1n\sum e_i^2}$, where $n$ counts completed five-session windows, not individual daily returns.

## How I verified the data and prediction records

I use [Yahoo Finance's saved chart-API adjusted-close data](../data/raw/yahoo_2026-12-18/README.md), not a new model fit. I preserve the exact 16 responses, exchange-local dates, daily USD adjusted closes, request URLs, retrieval timestamps and SHA-256 hashes in [the source manifest](../data/raw/yahoo_2026-12-18/manifest.json). I verify all six expected dates and eight assets in each window, finite positive prices and an exact numeric match between raw JSON and CSV (48/48 per window). The files are a new download vintage; future distribution adjustments or provider revisions can change historical adjusted prices.

I compare the November SPY and USO series with the [previous SPY input](../results/november_2026/adjusted_close.csv) and [USO recovery](../results/november_2026/uso_adjusted_close_displayed_2026-11-23.csv): all 12 earlier archived displayed prices match to cents. I cannot reproduce a comparison against the other six ETFs' earlier rounded prices because their 36 values are not archived in the repository. I keep those comparison cells blank rather than fabricate them. I complete the source-to-panel check for all 48 November prices and all 48 December prices; I do not claim an independent cross-vendor audit for all eight ETFs.

I verify each frozen CSV against its manifest and check the asset, cutoff, anchor, window, horizon, gap and method set before scoring. I also compare the stored CSVs to their original dated Git commits, which contain identical forecasts:

| Archive | Information cutoff | Dated Git commit | Eligible windows in this report |
|---|---|---|---|
| [Original three models](../forecasts/2026-09-30-v0.1/forecasts.csv) | Aug 31 | [Sep 30](https://github.com/Souravfrp/quant-market-lab-ii/commit/d25b13a24f4c6ce3c75cfba2aa5aff20c3ef40ac) | Oct, Nov, Dec |
| [Verified original-data EWMA experiment](../forecasts/2026-10-08-ewma-august-original-verified/forecasts.csv) | Aug 31 | [Oct 8](https://github.com/Souravfrp/quant-market-lab-ii/commit/26116f5cb2af3939b90ae5ffb2b8e991c22b8024) | Nov, Dec |
| [Later-cutoff EWMA experiment](../forecasts/2026-10-08-ewma-october/forecasts.csv) | Oct 7 | [Oct 8](https://github.com/Souravfrp/quant-market-lab-ii/commit/4d6c8efdc3a3739f645e654e1acd701f48de90b2) | Nov, Dec |

I treat the dated Git history as the archived record, not independent proof of exact upload time. The two five-method releases are separate experiments. Their original three August-cutoff values duplicate the corresponding v0.1 values, so I do not count them as independent evidence. I exclude the October EWMA retrospective rows and all September retrospective rows from the prospective comparison.

## November: what I observed

I use the [six-price panel](../results/november_2026_yahoo_reconciliation/adjusted_close.csv), calculate five daily log returns and obtain **2.1650%** as the observed SPY RMS. The largest squared-return contribution is 86.8% on 2026-11-05.

| Date (2026) | SPY adjusted close (USD, displayed) | Daily log return (%) |
| --- | --- | --- |
| 2026-10-30 | 755.72 | Anchor |
| 2026-11-02 | 752.10 | -0.4802 |
| 2026-11-03 | 754.35 | 0.2987 |
| 2026-11-04 | 766.81 | 1.6383 |
| 2026-11-05 | 733.00 | -4.5093 |
| 2026-11-06 | 735.29 | 0.3119 |

I display prices to cents in this table for readability; I calculate from the full raw precision in the CSV.

| Original model | Frozen RMS (%) | Observed RMS (%) | Signed error (pp) | Absolute error (pp) |
| --- | --- | --- | --- | --- |
| Ridge | 0.8418 | 2.1650 | -1.3232 | 1.3232 |
| Constant | 0.8797 | 2.1650 | -1.2853 | 1.2853 |
| Rolling-20 | 0.5780 | 2.1650 | -1.5870 | 1.5870 |

I obtain 2.1649522255% from Yahoo, compared with 2.1649520304% from the earlier rounded SPY prices. The change is approximately 0.000000195 percentage points, so the conclusion is unchanged. The constant baseline is closest but still misses substantially. I attribute the elevated RMS mathematically to the large November 5 squared return, not to a causal explanation of the market.

![My November evaluation panels](../results/figures/nov_dec_2026/november_2026_evaluation.png)

I use identical axes for the two monthly figures: signed daily log returns by session (−5.3% to 2.35%), frozen and observed daily RMS (0% to 2.55%), absolute errors (0 to 1.85 pp), and descriptive ETF daily RMS (0% to 5.8%). The observed reference line is the same target as every forecast in that panel; the fourth panel describes assets, not forecast accuracy. I label each bar and keep both months on the same scale to avoid magnifying December's very small errors.

I preserve [daily returns](../results/november_2026_yahoo_reconciliation/daily_log_returns.csv), [ETF profile](../results/november_2026_yahoo_reconciliation/etf_observed_profile.csv), [all archive scores](../results/november_2026_yahoo_reconciliation/forecast_errors.csv), [raw-to-panel audit](../results/november_2026_yahoo_reconciliation/source_audit.csv) and [fingerprinted summary](../results/november_2026_yahoo_reconciliation/summary.json).

I also preserve the [earlier rounded-source comparison](../results/november_2026_yahoo_reconciliation/source_comparison.csv).

## December: what I observed

I use the [six-price panel](../results/december_2026_yahoo_evaluation/adjusted_close.csv), calculate five daily log returns and obtain **0.8835%** as the observed SPY RMS. The largest squared-return contribution is 58.7% on 2026-12-04.

| Date (2026) | SPY adjusted close (USD, displayed) | Daily log return (%) |
| --- | --- | --- |
| 2026-11-30 | 732.92 | Anchor |
| 2026-12-01 | 739.05 | 0.8329 |
| 2026-12-02 | 738.86 | -0.0257 |
| 2026-12-03 | 739.18 | 0.0433 |
| 2026-12-04 | 728.08 | -1.5130 |
| 2026-12-07 | 721.14 | -0.9578 |

I display prices to cents in this table for readability; I calculate from the full raw precision in the CSV.

| Original model | Frozen RMS (%) | Observed RMS (%) | Signed error (pp) | Absolute error (pp) |
| --- | --- | --- | --- | --- |
| Ridge | 0.8701 | 0.8835 | -0.0134 | 0.0134 |
| Constant | 0.8817 | 0.8835 | -0.0018 | 0.0018 |
| Rolling-20 | 0.5780 | 0.8835 | -0.3055 | 0.3055 |

I find that all three original forecasts slightly or materially underestimate this window's RMS. The constant baseline is closest (0.0018 pp), followed by Ridge (0.0134 pp). Rolling-20 is farther away (0.3055 pp). I report the small constant-baseline error as one window-specific result.

![My December evaluation panels](../results/figures/nov_dec_2026/december_2026_evaluation.png)

I use identical axes for the two monthly figures: signed daily log returns by session (−5.3% to 2.35%), frozen and observed daily RMS (0% to 2.55%), absolute errors (0 to 1.85 pp), and descriptive ETF daily RMS (0% to 5.8%). The observed reference line is the same target as every forecast in that panel; the fourth panel describes assets, not forecast accuracy. I label each bar and keep both months on the same scale to avoid magnifying December's very small errors.

I preserve [daily returns](../results/december_2026_yahoo_evaluation/daily_log_returns.csv), [ETF profile](../results/december_2026_yahoo_evaluation/etf_observed_profile.csv), [all archive scores](../results/december_2026_yahoo_evaluation/forecast_errors.csv), [raw-to-panel audit](../results/december_2026_yahoo_evaluation/source_audit.csv) and [fingerprinted summary](../results/december_2026_yahoo_evaluation/summary.json).

## How the frozen models compare across the three original windows

| Method | October error (pp) | November error (pp) | December error (pp) | Three-window MAE (pp) | Three-window RMSE (pp) |
| --- | --- | --- | --- | --- | --- |
| Ridge | 0.2855 | 1.3232 | 0.0134 | 0.5407 | 0.7816 |
| Constant | 0.3529 | 1.2853 | 0.0018 | 0.5466 | 0.7695 |
| Rolling-20 | 0.0517 | 1.5870 | 0.3055 | 0.6481 | 0.9335 |

I find that Ridge has the smallest three-window MAE (0.5407 pp), while Constant has the smallest three-window RMSE (0.7695 pp). These metrics answer different questions: RMSE penalizes larger errors more. Constant is closest in two windows and Rolling-20 in one. I do not infer a consistent winner from three observations, particularly because November dominates the errors and the windows use different lead times. The matched [original error table](../results/october_december_2026_comparison/original_forecast_errors.csv) and [descriptive aggregates](../results/october_december_2026_comparison/descriptive_aggregate_errors.csv) contain the exact values.

## Did a later information cutoff help?

I score each frozen five-method archive separately in the same two target windows. I give forecast values and absolute errors together so I do not confuse forecast magnitude with accuracy.

### November

| Method | Aug 31 forecast (%) | Aug 31 error (pp) | Oct 7 forecast (%) | Oct 7 error (pp) |
| --- | --- | --- | --- | --- |
| Ridge | 0.8418 | 1.3232 | 0.7879 | 1.3770 |
| Constant | 0.8797 | 1.2853 | 0.8766 | 1.2884 |
| Rolling-20 | 0.5780 | 1.5870 | 0.6398 | 1.5252 |
| EWMA | 0.4319 | 1.7331 | 0.5287 | 1.6362 |
| Ridge + EWMA | 0.8389 | 1.3260 | 0.7430 | 1.4219 |

### December

| Method | Aug 31 forecast (%) | Aug 31 error (pp) | Oct 7 forecast (%) | Oct 7 error (pp) |
| --- | --- | --- | --- | --- |
| Ridge | 0.8701 | 0.0134 | 0.8325 | 0.0510 |
| Constant | 0.8817 | 0.0018 | 0.8767 | 0.0068 |
| Rolling-20 | 0.5780 | 0.3055 | 0.6398 | 0.2437 |
| EWMA | 0.4319 | 0.4516 | 0.5287 | 0.3548 |
| Ridge + EWMA | 0.8567 | 0.0268 | 0.8169 | 0.0666 |


![My matched-window EWMA cutoff comparison](../results/figures/nov_dec_2026/ewma_cutoff_comparison.png)

I find that Rolling-20 and standalone EWMA are closer with the later cutoff in both months. Ridge, Constant and Ridge + EWMA have larger errors in both months with the later cutoff. Constant remains closest within each archive in each window. I do not attribute the differences solely to EWMA because both the information set and forecast lead time change. I retain the [29 scored archive rows](../results/october_december_2026_comparison/all_forecast_errors.csv), including the repeated original baseline values as labeled archive rows rather than extra independent observations.

## What I observed across the eight ETFs

| ETF | October RMS (%) | November RMS (%) | December RMS (%) |
| --- | --- | --- | --- |
| SPY | 0.5263 | 2.1650 | 0.8835 |
| QQQ | 0.6579 | 3.1665 | 1.6695 |
| IWM | 0.8499 | 2.2528 | 0.8272 |
| TLT | 0.3134 | 0.5180 | 0.8128 |
| GLD | 0.9056 | 1.8692 | 1.3029 |
| USO | 1.9049 | 5.0808 | 2.8502 |
| EEM | 1.1193 | 2.8673 | 1.5432 |
| VNQ | 0.8052 | 1.7265 | 0.5334 |

I find heterogeneous realized move magnitudes: USO has the largest measured RMS in these windows and the eight-ETF profile is descriptive rather than a forecast ranking. I provide the [combined full profiles](../results/october_december_2026_comparison/etf_observed_profiles.csv), including mean log return, population standard deviation and simple return, with common dates and definitions. I make no inference about future ETF returns or risk from these three short windows.

## How I reproduce and test the calculations

I run the following commands from the repository root (Python 3.12.16, NumPy 2.3.5, pandas 2.2.3, Matplotlib 3.10.8 for the figure environment). I write reconstruction outputs into new directories and refuse to overwrite existing archives.

```bash
python -m pip install -r requirements-figures.txt
python -m unittest discover -s tests -v
python -m src.evaluate_november_december_2026
python -m src.plot_november_december_2026
```

I ran all 34 tests (25 existing, 9 new). I test raw-to-panel equality, dates, invalid prices, the RMS identity, constant price rescaling, frozen cutoff and anchor guards, exact archive counts, signed and absolute errors, source hashes, prior rounded comparison and refusal to overwrite results. I also reproduce the original October reference and compare its original errors to the archived results.

For $T$ returns, $A$ assets and $M$ forecast rows per window, I calculate the returns, descriptive measures and errors in $O(TA+M)$ arithmetic and store $O(TA+M)$ values. I additionally verify source file hashes in $O(B)$ time for $B$ input bytes. My code performs no training, optimization or model selection during evaluation.

I preserve the [evaluation code](../src/evaluate_november_december_2026.py), [plotting code](../src/plot_november_december_2026.py), [dedicated tests](../tests/test_november_december_evaluation.py), [combined summary](../results/october_december_2026_comparison/summary.json) and [figure manifest](../results/figures/nov_dec_2026/manifest.json).

## My sources and limitations

- I retrieve adjusted closes from the [Yahoo Finance SPY historical listing](https://finance.yahoo.com/quote/SPY/history/) provider's [chart API](https://query1.finance.yahoo.com/v8/finance/chart/SPY). I preserve each response, exact request parameters and hashes in the [18 December manifest](../data/raw/yahoo_2026-12-18/manifest.json); I use the same adjustment field as the [October reconciliation](october_2026_baseline_evaluation.md#full-precision-yahoo-reconciliation).
- I use the [NYSE trading calendar](https://www.nyse.com/markets/hours-calendars) and the dated target definitions in my [original forecast specification](forecast_freeze_v0_1.md). My [EWMA experiment specification](ewma_experiment.md) and [freeze report](ewma_freeze_2026-10-08.md) document weighting, historical selection and separate information sets.
- I retain the [original November provisional record](november_2026_evaluation.md), [December freeze](december_2026_forecast_freeze.md), and prior [Stock Analysis USO table](https://stockanalysis.com/etf/uso/history/) as evidence of what was recorded previously. I do not treat cents displayed on a website as full-precision provider data.

I cannot establish general model superiority, calibrated uncertainty, causal market drivers, a forecast for the other seven ETFs, or profitability from these results. I would need additional genuinely prospective windows and a pre-specified validation protocol to assess stability. I preserve all original forecasts, their manifests and the October source snapshot unchanged.
