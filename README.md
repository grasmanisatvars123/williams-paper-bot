# Williams paper bot

A small bot that trades one rule on SPY on an **Alpaca paper account** (simulated money, no real orders).
It runs on GitHub Actions; this repository is public only so the Actions minutes are free.

**Rule** (Larry Williams-style volatility breakout, fixed before the forward test):
- levels = today's 09:30 New York open ± 0.5 × yesterday's 09:30–16:00 range
- the first level reached before 12:00 is the entry (up = buy, down = sell), one trade a day
- the other level is the stop; no target; out at 15:58
- size: 10 % of equity between entry and stop (since 2026-11-21), position at most 4 × equity and 95 % of the buying power; the 4 × cap decides the size on almost every day

Alpaca refuses a buy stop and a sell stop on the same symbol at once, so the bot watches the price from 09:31 to
12:00, enters at market and then places the stop. Every run first checks the account and makes sure any SPY
position has its stop.

Files:
- `05 Bot/williams_bot.py` the bot (`auto`, `scan`, `status`)
- `05 Bot/alpaca.py` a minimal Alpaca REST client that refuses anything but a paper account
- `05 Bot/state_williams/` one state file a day, `04 Trade Journal/` one journal note a day (Latvian)
- `.github/workflows/williams-bot.yml` the schedule

Nothing here is investment advice.

## Lucid paper bot (from 2026-12-13)
`05 Bot/lucid_bot.py` and `.github/workflows/lucid-bot.yml`: the same Williams rules on a **second** Alpaca paper
account. Size (since the 2026-12-13 lab "Lucid Optimizer"): MES = risk budget / (stop per MES + $4.50), budget $300 in
the evaluation and $400 funded, doubled on NR4 days; 1 MES ~ 50 SPY shares. It keeps two
imagined books in `05 Bot/state_lucid/ledger.json`: a LucidFlex 25K account (evaluation $76, target +$1,250, 40 %
consistency, $1,000 end-of-day trailing max loss locked at $25,100, $4.50 costs per MES round trip, payouts 90 %)
and the same trades on 20,000 EUR of own money before and after Latvian 25.5 % tax. Journal pages "Lucid Paper".
Secrets `LUCID_ALPACA_API_KEY` / `LUCID_ALPACA_SECRET_KEY` (Desktop script "Lucid konts.bat"); without them each
run stops at once. The Alpaca account should keep the default 100,000 USD (never under 25,000 USD: pattern day trader rule).

## Rule change 2026-12-13
Both bots (Williams and Lucid) now use levels at open +/- **0.6** x yesterday's range, the stop at **today's open**
and a **2R target**; entry with one stop order at the nearer level (no more price polling); exits with one OCO order
(take-profit + stop). Source: Trading Vault `03 Strategies/Strategy Lab/2026-12-13 Profit Search.md` (pre-registered,
chosen on 2016-2022, better on 2022-2026 and with double costs). The Lucid bot also follows Lucid's funded scaling
plan (max 10 micros while the profit is under $1,000).

## QQQ NOISE on the Lucid account (2026-12-13)
`05 Bot/noise_bot.py`, workflow `noise-bot.yml` (own concurrency group). Noise-area momentum on QQQ: checks at
10:00, 10:30 ... 15:30, long above / short below the band, flat inside, out in the closing auction (market-on-close
order at 15:45). Size in MNQ (~80 QQQ shares) from half of the Lucid budget; the SPY Williams part of the Lucid bot
gets the other half (`NOISE_ON` / `SPLIT` in `lucid_bot.py`). The Lucid book reads the day's QQQ fills from Alpaca
(the MNQ count is in each order's client id) and books Williams + NOISE together after 16:00.
Offline check: 40 random 2023-2026 days replayed through the bot with the real minutes gave the same P&L as the lab
on 40/40 days; three runs handing over gave the same result as one run on 39/40 (the other was a check run 20 minutes
late, as designed).

## QQQ NOISE on the Williams account (from 2026-12-15)
Trading Vault lab "2026-12-14 NOISE on Williams Account" (pre-registered, passed): on 2022-11..2026-11 Williams
alone at 4 x made +21 %/yr with a worst fall of -26 %; Williams at 2 x plus QQQ NOISE with the VWAP trail at 2 x made
+29 %/yr with -24 % (2012-2015: +7 % vs +2 %). With double costs both are much weaker (+14 % vs +12 %), and 2016-2022
both fell about -46 % to -55 % at some point: this is a very risky paper set-up.
- `noise_bot.py` with `NOISE_ACCOUNT=williams`, workflow `noise-williams.yml` (own concurrency group, Williams keys):
  real QQQ shares, 2 x equity per signal (at most 47.5 % of the morning's buying power), checks at
  10:00 ... 15:30, long only above max(upper band, VWAP), short only below min(lower band, VWAP), out at 15:57 with a
  market order (bot 3 buys VOO at 15:46 / 15:58:40). A change of side is sent as two orders.
- VWAP: full-market SIP minutes up to 16 minutes back plus the newest IEX minutes (free data).
- `williams_bot.py`: `NOISE_ON = True` gives Williams at most 2 x equity and 47.5 % of the buying power; `False`
  restores 4 x / 95 % (then also remove noise-williams.yml from trigger.ps1).
- Tested: replay on 60 random 2023-2026 days with a fake broker equals the lab on 60/60; the Lucid NOISE replay
  still equals its lab on 40/40.

## Laptop first, GitHub as backup (since 2026-12-17)

The Williams (SPY) and NOISE (QQQ) bots normally run on the user's laptop (`C:\Users\User\trading-bots-runner\runner.py`,
Windows task "Trading bots runner"), because GitHub's own schedule starts hours late. The laptop writes
`05 Bot/lease/<day>.json` and renews it every 10 minutes; the two workflows here stop at once while that file is younger
than 25 minutes and names their bot. When the laptop is off or asleep, GitHub runs the bots as before.
