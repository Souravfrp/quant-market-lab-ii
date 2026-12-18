# My Yahoo Finance historical evaluation inputs — 18 December 2026

I preserve the exact Yahoo Finance chart-API responses for my November and December five-session SPY RMS evaluations. I use daily USD adjusted closes from the provider's `chart.result[0].indicators.adjclose[0].adjclose` field, rather than raw closing prices.

## My archived inputs

- [November six-date price panel](november_2026/adjusted_close.csv): October 30 anchor and November 2–6, six dates × eight symbols.
- [December six-date price panel](december_2026/adjusted_close.csv): November 30 anchor and December 1, 2, 3, 4, 7, six dates × eight symbols.
- I preserve eight original JSON responses in each month’s `raw/` directory.
- I record the precise request URLs, retrieval timestamps, currencies, dates, counts and SHA-256 hashes in [my data manifest](manifest.json).

I verify all 16 responses and all 96 adjusted-close values, preserving the provider's numerical precision and exchange-local dates. I compare six prior rounded SPY prices and six prior rounded USO prices for November; all 12 match to cents. I do not claim a historical rounded-price match for the other six assets because their earlier values are not archived.

I use this new download vintage for my [completed November and December evaluation](../../../docs/november_december_2026_evaluation.md). I keep previously frozen model predictions and the earlier October evaluation unchanged. I note that adjusted historical prices can vary between provider download vintages.
