# Yahoo Finance historical evaluation inputs — 18 December 2026

Repository: Souravfrp/quant-market-lab-ii

Data-only archive for the educational historical forecast evaluation. No forecast or model files have been modified, and no forecast evaluation has been performed.

## Source
Yahoo Finance Chart API (query1.finance.yahoo.com/v8/finance/chart/{symbol}), daily interval, USD, adjusted-close field:
chart.result[0].indicators.adjclose[0].adjclose

The JSON files are exact response bytes. The CSV panels preserve provider numeric precision without rounding to cents. Date labels use the exchange time zone.

## Files
- november_2026/adjusted_close.csv: Oct 30 anchor and Nov 2–6; 6 dates × 8 symbols.
- december_2026/adjusted_close.csv: Nov 30 anchor and Dec 1, 2, 3, 4, 7; 6 dates × 8 symbols.
- Each raw/ directory contains eight original provider responses.
- manifest.json records the exact request URLs, response times, currencies, dates, SHA-256 checksums, and CSV hashes.

## Verification
All 16 response files downloaded successfully and contained their six exact required dates. There are no missing or non-positive values. All 96 adjusted close values in the CSV panels are equal to their raw response numbers. All response and CSV hashes were rechecked.
All six November SPY adjusted prices match the previous rounded SPY values to the cent. All six USO adjusted prices match the previously recorded rounded recovery to the cent. No claim of reconciliation with earlier rounded prices for the remaining six symbols is made yet.

## Limitations
This is a new vendor snapshot; adjusted historical prices can change between retrieval vintages. Provider precision is preserved, not inferred. This directory is an additive data-only snapshot. The existing October evaluation and frozen forecast archives are untouched.
