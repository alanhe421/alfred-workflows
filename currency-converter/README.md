# Currency Converter

Type an amount and a currency code in Alfred’s ordinary search bar. With Alfred 5 or 6 Powerpack on macOS, double-click **Currency Converter.alfredworkflow** and choose **Import**. The workflow uses the system Ruby and curl. Version 0.1.2 was script-tested on macOS 26.6.2 with Alfred 6.0.6 installed.

If you installed trial 0.1.0, disable or remove its Currency Converter entry in Alfred Preferences → Workflows before importing 0.1.2. The bundle ID changed, so both copies could otherwise respond to the same input. Reapply any custom target order in the new copy.

| Type in Alfred | Result |
| --- | --- |
| `1000CNY` or `1000 usd to ` | Show common target currencies in configured order, skipping the source |
| `1000CNY to J` | Narrow targets by currency-code prefix |
| `1000CNY to JPY` | Show a single result rounded to whole yen |
| `1000usd to cny` | Show a single result with two decimal places |
| `1,234.56 GBP to CHF` | Convert to a currency outside the default list |

Press **Return** on a conversion to copy the ungrouped number, including its currency-specific decimal places. In **Configure Workflow → Target currencies**, enter codes separated by spaces or commas. Defaults are CNY, USD, HKD, JPY, EUR, GBP and SGD. An explicit target can be any supported code.

![Preview rendered from actual script output, not a native Alfred screenshot](screenshots/preview.png)

## Rates and privacy

The workflow fetches one [Frankfurter v2 snapshot from the European Central Bank](https://api.frankfurter.dev/v2/rates?base=EUR&providers=ECB). Every request uses the same URL. Amounts, queries and currency selections stay on the Mac. Conversion uses exact rational cross-rates and half-up rounding. The date on each row is the source’s publication date. Holidays and weekends may show the previous business day.

A validated snapshot is cached for six hours in Alfred’s workflow cache. If a refresh fails, results display the last valid rates with an offline label and their original date. With no usable snapshot, an unselectable error appears. A failed refresh is retried on a subsequent valid query after one minute. Network requests time out in four seconds.

Supported ECB currencies (30): AUD, BRL, CAD, CHF, CNY, CZK, DKK, EUR, GBP, HKD, HUF, IDR, ILS, INR, ISK, JPY, KRW, MXN, MYR, NOK, NZD, PHP, PLN, RON, SEK, SGD, THB, TRY, USD, ZAR. Use a leading digit, a period for decimals and optional comma groups of three for thousands. JPY, KRW and ISK use whole units. Other supported currencies use two decimal places.

## Trying the native interaction

Compare Alfred’s results before and after import for `1000`, `1000+20`, `2026-12-28` and a regular search. Watch the first digit as well as the settled results. Then try the examples above and press Return on a conversion. Pasting manually into a text field should produce just the number.

Each of ten Script Filters matches a leading digit without requiring a space and restores that digit exactly once. Placeholder strings are empty and the script emits zero items for unrelated input. This design intentionally uses shorter keywords than the [Gallery’s general recommendation](https://alfred.app/submit/). Other installed workflows may also match numbers. Native first-keystroke appearance, combined result ordering and clipboard behaviour await interactive testing. The preview above uses actual output and illustrates this new workflow, which has no earlier screen.

## Build and verify

From this directory, run `python3 build.py` and `python3 test.py`. Python is used only during development. The reproducible archive contains the four runtime files from `src/` at the root. Tests execute the packaged commands in a temporary directory, check clipboard wiring without touching the clipboard, and exercise invalid input, all digit entries, configuration, currency precision, damaged caches and offline fallback.
