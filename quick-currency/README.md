Type `1000CNY` in Alfred to browse all other currencies. Add `to` and start typing a currency code or an English country or region name to filter the results.

• `1cny to s` shows SGD and SEK.
• `1000usd to china` and `1000usd to cny` both convert to Chinese yuan.
• `1000CNY to Japan` converts to Japanese yen.

Use the arrow keys to select a result and press Return to copy the converted amount and target currency code, such as `1234.50 CNY` or `2500 JPY`. The copied amount omits thousands separators.

Flags identify the target currencies. Rates come from the European Central Bank via Frankfurter. Each result shows the rate date.



[![](https://img.shields.io/badge/version-v0.1.5-green?style=for-the-badge)](https://img.shields.io/badge/version-v0.1.5-green?style=for-the-badge)
[![](https://img.shields.io/badge/download-click-blue?style=for-the-badge)](https://github.com/alanhe421/alfred-workflows/raw/master/quick-currency/Quick%20Currency.alfredworkflow)




# Quick Currency

Type an amount and a currency code directly into Alfred. No keyword, API key or setup is needed.

Double-click **Quick Currency.alfredworkflow** and choose **Import**. Requires Alfred Powerpack on macOS and uses the system Bash, Ruby and curl.

| Type in Alfred | Result |
| --- | --- |
| `1000CNY` or `1000CNY to` | Browse all 29 other currencies |
| `1cny to s` | See Singapore dollars and Swedish kronor |
| `1000CNY to Japan` or `1000CNY to JPY` | Convert to whole yen |
| `1000usd to china` or `1000usd to cny` | Convert to yuan with two decimal places |
| `1,234.56 GBP to CHF` | Convert a grouped amount with decimals |

Use the arrow keys to select a result and press **Return** to copy the converted amount and target currency code, such as `1234.50 CNY` or `2500 JPY`. The copied amount omits thousands separators. Each flag represents the target currency. CNY, USD, HKD, JPY, EUR, GBP and SGD appear first, followed by the other codes in alphabetical order. The list skips the source currency.

After `to`, type a currency code or an English country or region name. For example, `chi` finds China, `hong k` finds Hong Kong and `united` shows the US and UK. One letter prioritises currency codes. From two letters onwards, matching place names also appear. A complete code or recognised name selects that currency. Matching ignores case.

![Quick Currency preview rendered from script output](screenshots/preview.png)

*Preview of the first six results. Your Alfred theme and number of visible rows may differ.*

## Rates and privacy

Quick Currency fetches [ECB reference rates via Frankfurter](https://api.frankfurter.dev/v2/rates?base=EUR&providers=ECB). Every request uses the same URL. Amounts, queries and currency selections stay on your Mac. The date on each row is the rate publication date. On weekends and holidays you may see the previous business day.

Quick Currency stores validated rates in Alfred’s workflow cache for six hours. **Cached** indicates a saved rate. If a refresh fails, **Cached · Refresh failed** appears alongside the original date. Without usable rates, an error appears and copying is disabled. After a failed refresh, the next valid query after one minute retries the download. Requests time out after four seconds.

Supported codes (30) — AUD, BRL, CAD, CHF, CNY, CZK, DKK, EUR, GBP, HKD, HUF, IDR, ILS, INR, ISK, JPY, KRW, MXN, MYR, NOK, NZD, PHP, PLN, RON, SEK, SGD, THB, TRY, USD and ZAR.

Start with a digit. Use a period for decimals and optional commas for thousands. Conversion uses exact rational cross-rates and half-up rounding. JPY, KRW and ISK use whole units. Other supported currencies use two decimal places.

## How it works

Ten Script Filters match the first digit without requiring a space and restore that digit exactly once. Ordinary numbers, arithmetic and unrelated input return no workflow items. The single-digit triggers are shorter than the [Gallery’s general recommendation](https://alfred.app/submit/) and may overlap with other workflows that match numbers.

The [flag-icons](https://github.com/lipis/flag-icons/tree/800b69b1fdc022f14592d15ee4335d1db3b0f723/flags/4x3) images are bundled locally as rounded PNGs under the [MIT licence](https://github.com/lipis/flag-icons/blob/800b69b1fdc022f14592d15ee4335d1db3b0f723/LICENSE). EUR uses the European Union flag.

## Build and verify

Run `python3 build.py` and `python3 test.py` in this directory. Python is only needed for development. Tests execute packaged commands in a temporary directory, verify target order and flag paths for all 30 source currencies, and cover input validation, rounding, damaged caches, failed refreshes and clipboard wiring.

To check native interactions, compare Alfred results before and after importing the workflow for `1000`, `1000+20`, a date and a regular search. Then try the examples above, press Return and paste into a text field.
