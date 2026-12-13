"""Lucid paper bot (from 2026-12-14): the Williams rules on a SECOND Alpaca paper account, sized and scored as if it
were a LucidFlex $25K futures account (the user's request on 2026-12-13). PAPER ONLY, nothing here is real money.

Trades: exactly the Williams rule (williams_bot.py): SPY breakout of open +/- 0.5 x yesterday's range until 12:00,
stop at the other level, out at 15:58. Size: 50 SPY shares = about 1 Micro E-mini S&P (MES, $5 per S&P point; 1 SPY
dollar ~ 10 S&P points); a day is skipped when the stop is more than $500 away for that size (sizing rule S1 in
05 Bot/backtest/lucid_flex_sim.py of the Trading Vault, the best of three in the 2016-2026 what-if).

The bot keeps two virtual books in state_lucid/ledger.json, updated once per finished day:
  1. "Lucid 25K Flex": balance from $25,000, P&L per MES minus $4.50 (commission+fees $2.00 assumed, slippage 1 tick
     each side), evaluation target +$1,250 with the 40 % consistency rule, max loss $1,000 trailing on end-of-day
     highs and locked at $25,100, fee $76 for an evaluation (rules and prices read on lucidtrading.com and
     support.lucidtrading.com on 2026-12-13). Funded: payout after 5 days >= $100, 50 % of profit up to $1,000
     (min $500), trader keeps 90 %. A breached account buys a new evaluation.
  2. "20 000 EUR": the same trades as if made with the user's own 20,000 EUR (same costs), shown before and after
     Latvian 25.5 % tax on profit, at EUR/USD 1.0791 (2026-12-13).
The Alpaca account balance itself is not used for size: it should be 30,000 USD or more, because Alpaca blocks day
trading under 25,000 USD (pattern day trader rule).

Run:  python lucid_bot.py auto | scan | status      (keys: GitHub secrets LUCID_ALPACA_API_KEY / _SECRET_KEY)
"""
import json, logging, os, sys
import pandas as pd
import williams_bot as wb
from alpaca import Alpaca

MES_SHARES = 50
MAX_RISK_MES = 500.0
COST_MES = 4.50
EURUSD = 1.0791
TAX = 0.255
EVAL_FEE, START, TARGET, MLL, TRAIL_LOCK, LOCKED_FLOOR = 76.0, 25000.0, 1250.0, 1000.0, 26100.0, 25100.0
EUR_START = 20000.0

wb.NAME = "Lucid Paper"
wb.MSG_HEAD = "Lucid bots (iedomāts Lucid 25K konts)"
wb.ORDER_PREFIX = "L"
wb.STATE_DIR = os.path.join(wb.HERE, "state_lucid")
wb.size_shares = lambda eq, cap, up, dn, o: MES_SHARES if (up - dn) * MES_SHARES <= MAX_RISK_MES and up * MES_SHARES <= cap else 0
wb.skip_text = lambda up, dn: (f"Stops pārāk tālu ({(up - dn) * MES_SHARES:.0f} $ uz 1 MES, robeža {MAX_RISK_MES:.0f} $) "
                               f"vai līmeņi pārāk tuvu, darījuma nebūs.")
LEDGER = os.path.join(wb.STATE_DIR, "ledger.json")
log = logging.getLogger("lucid")


def n(x, sign=False):
    """1 234 style (Latvian), no decimals."""
    return (f"{x:+,.0f}" if sign else f"{x:,.0f}").replace(",", " ")


# ---------------------------------------------------------------- the two virtual books
def new_book():
    return dict(phase="eval", attempt=1, fees=EVAL_FEE, bal=START, hi=START, best=0.0, good=0, since=START,
                locked=False, payouts=[], paid=0.0, history=[], eur=EUR_START, eur_year={}, days={})


def load_book():
    b = new_book()
    if os.path.exists(LEDGER):
        b.update(json.load(open(LEDGER, encoding="utf-8")))
    return b


def save_book(b):
    os.makedirs(wb.STATE_DIR, exist_ok=True)
    json.dump(b, open(LEDGER + ".tmp", "w", encoding="utf-8"), indent=1)
    os.replace(LEDGER + ".tmp", LEDGER)


def day_pnl(s):
    """Lucid dollars for the day: SPY P&L of 50 shares ~ 1 MES, minus costs."""
    t = s.get("trade")
    if not t or not t.get("exit"):
        return 0.0
    return float(t["pnl"]) - COST_MES * t["qty"] / MES_SHARES


def book_day(b, day, p):
    """Apply one finished day; returns a short Latvian line about what changed."""
    if day in b["days"]:
        return None
    b["days"][day] = round(p, 2)
    year = day[:4]
    b["eur_year"][year] = round(b["eur_year"].get(year, 0.0) + p / EURUSD, 2)
    b["eur"] = round(b["eur"] + p / EURUSD, 2)
    b["bal"] = round(b["bal"] + p, 2)
    event = None
    floor = LOCKED_FLOOR if (b["locked"] or b["hi"] >= TRAIL_LOCK) else b["hi"] - MLL
    if b["bal"] <= floor:
        b["history"].append(dict(attempt=b["attempt"], phase=b["phase"], end=day, result="zaudējumu robeža"))
        event = (f"{'Pārbaudījums' if b['phase'] == 'eval' else 'Finansētais konts'} beidzās: bilance {n(b['bal'])} $ "
                 f"aizsniedza zaudējumu robežu {n(floor)} $. Bots \"pērk\" jaunu pārbaudījumu par {EVAL_FEE:.0f} $.")
        keep = {k: b[k] for k in ("attempt", "fees", "payouts", "paid", "history", "eur", "eur_year", "days")}
        b.update(new_book()); b.update(keep)
        b["attempt"] += 1; b["fees"] += EVAL_FEE
        return event
    b["hi"] = max(b["hi"], b["bal"])
    b["locked"] = b["locked"] or b["hi"] >= TRAIL_LOCK
    prof = b["bal"] - START
    if b["phase"] == "eval":
        b["best"] = max(b["best"], p)
        if prof >= TARGET and b["best"] <= 0.40 * prof:
            b["history"].append(dict(attempt=b["attempt"], phase="eval", end=day, result="izturēts"))
            b.update(phase="funded", bal=START, hi=START, best=0.0, good=0, since=START, locked=False)
            event = "PĀRBAUDĪJUMS IZTURĒTS! No rītdienas iedomātais finansētais 25K konts."
        return event
    if p >= 100:
        b["good"] += 1
    if b["good"] >= 5 and b["bal"] > b["since"] and prof > 0:
        req = min(0.5 * prof, 1000.0)
        if req >= 500:
            b["bal"] = round(b["bal"] - req, 2); b["paid"] = round(b["paid"] + 0.9 * req, 2)
            b["payouts"].append(dict(day=day, request=round(req, 2), to_trader=round(0.9 * req, 2)))
            b.update(good=0, since=b["bal"], locked=True)
            event = f"IZMAKSA: pieprasīti {n(req)} $, tev 90 % = {n(0.9 * req)} $ (pirms nodokļa)."
    return event


def summary(b):
    """Two plain lines for the phone."""
    floor = LOCKED_FLOOR if (b["locked"] or b["hi"] >= TRAIL_LOCK) else b["hi"] - MLL
    if b["phase"] == "eval":
        need = START + TARGET - b["bal"]
        lucid = (f"Lucid pārbaudījums nr. {b['attempt']}: bilance {n(b['bal'])} $, līdz mērķim {n(max(need, 0))} $, "
                 f"zaudējumu robeža {n(floor)} $.")
    else:
        lucid = (f"Lucid finansētais konts: bilance {n(b['bal'])} $, zaudējumu robeža {n(floor)} $, "
                 f"labas dienas {min(b['good'], 5)}/5 līdz izmaksai.")
    net_usd = b["paid"] * (1 - TAX) - b["fees"]
    lucid += f" Kopā izmaksāts {n(b['paid'])} $, maksas {n(b['fees'])} $, pēc nodokļa tev {n(net_usd / EURUSD, True)} €."
    gain = b["eur"] - EUR_START
    tax = TAX * max(0.0, sum(v for v in b["eur_year"].values() if v > 0))
    eur = f"Ja tā būtu tava 20 000 € nauda: {n(b['eur'])} € ({n(gain, True)} €), pēc nodokļa {n(gain - tax, True)} €."
    return lucid + " " + eur


# ---------------------------------------------------------------- run
def check_account(api):
    """Refuse to trade on an account that holds anything but SPY (e.g. the Williams/bot 3 account with VOO)."""
    a = api.account()
    other = [p["symbol"] for p in api._t("/v2/positions") if p["symbol"] != wb.SYMBOL]
    if other:
        raise SystemExit(f"Account {a['account_number']} holds {other}: not an empty Lucid account. Refusing to start.")
    if float(a["equity"]) < 25500:
        print(f"Brīdinājums: kontā {n(float(a['equity']))} $, zem 25 000 $ Alpaca bloķē dienas tirdzniecību.")


def auto(api):
    check_account(api)
    wb.auto(api)
    day = wb.now().date().isoformat()
    s = wb.load(day)
    if not s["done"]:
        return
    b = load_book()
    event = book_day(b, day, day_pnl(s))
    if event is None and day in b["days"] and b.get("last_msg") == day:
        return
    b["last_msg"] = day
    save_book(b)
    with open(os.path.join(wb.JOURNAL_DIR, f"{day} {wb.NAME}.md"), "a", encoding="utf-8") as f:
        f.write(f"## Iedomātie konti (Claude bots)\n- Dienas rezultāts Lucid kontā (pēc 4,50 $ izmaksām uz 1 MES): "
                f"{day_pnl(s):+.2f} $\n" + (f"- {event}\n" if event else "") + f"- {summary(b)}\n")
    txt = " ".join(x for x in (event, summary(b)) if x)
    mf = os.environ.get("MSG_FILE")
    if mf:
        old = open(mf, encoding="utf-8").read().strip() if os.path.exists(mf) else ""
        open(mf, "w", encoding="utf-8").write((old + " " + txt).strip())
    print(txt)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    mode = sys.argv[1] if len(sys.argv) > 1 else "auto"
    api = Alpaca(env_file=os.path.join(os.path.expanduser("~"), "alpaca-lucid.env"))   # never the Williams keys file
    {"auto": auto, "scan": wb.scan, "status": wb.status}[mode](api)
