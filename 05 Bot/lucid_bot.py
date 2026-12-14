"""Lucid paper bot (from 2026-12-14): the Williams rules on a SECOND Alpaca paper account, sized and scored as if it
were a LucidFlex $25K futures account (the user's request on 2026-12-13). PAPER ONLY, nothing here is real money.

Trades: exactly the Williams rule (williams_bot.py): SPY breakout of open +/- K x yesterday's range until 12:00
(since 2026-12-13: K 0.6, stop at today's open, target 2R via an OCO order), out at 15:58. 1 Micro E-mini S&P (MES, $5 per S&P point) ~ 50 SPY shares (1 SPY dollar ~
10 S&P points). Size since 2026-12-13 (Trading Vault lab "2026-12-13 Lucid Optimizer", rule "W1 B300/B400", chosen
on 2016-2022 and checked on 2022-2026): MES = floor(budget / (stop distance per MES + $4.50)), at most 20, with the
budget $300 in the evaluation and $400 in the funded account, DOUBLED on NR4 days (yesterday's range narrower than
each of the 3 sessions before). Funded scaling plan: at most 10 MES while the profit is under $1,000. The imagined books use that MES count with the real fill prices; the Alpaca order
itself is capped by the account's buying power (a 100,000 USD paper account fits about 11 MES).

The bot keeps two virtual books in state_lucid/ledger.json, updated once per finished day:
  1. "Lucid 25K Flex": balance from $25,000, P&L per MES minus $4.50 (commission+fees $2.00 assumed, slippage 1 tick
     each side), evaluation target +$1,250 with the 40 % consistency rule, max loss $1,000 trailing on end-of-day
     highs and locked at $25,100, fee $76 for an evaluation (rules and prices read on lucidtrading.com and
     support.lucidtrading.com on 2026-12-13). Funded: payout after 5 days >= $100, 50 % of profit up to $1,000
     (min $500), trader keeps 90 %. A breached account buys a new evaluation.
  2. "20 000 EUR": the same trades as if made with the user's own 20,000 EUR (same costs), shown before and after
     Latvian 25.5 % tax on profit, at EUR/USD 1.0791 (2026-12-13).
The Alpaca account balance itself is not used for size: it must stay above 25,000 USD (Alpaca blocks day trading
under that, pattern day trader rule); the default 100,000 USD of a new paper account is best.

Run:  python lucid_bot.py auto | scan | status      (keys: GitHub secrets LUCID_ALPACA_API_KEY / _SECRET_KEY)
"""
import json, logging, os, sys
import pandas as pd
import williams_bot as wb
from alpaca import Alpaca

MES_SHARES = 50
BUDGET_EVAL, BUDGET_FUNDED, NR4_FACTOR, MAX_MES = 300.0, 400.0, 2.0, 20
COST_MES = 4.50
EURUSD = 1.0791
TAX = 0.255
RESET_FEE = 53.0
EVAL_FEE, START, TARGET, MLL, TRAIL_LOCK, LOCKED_FLOOR = 76.0, 25000.0, 1250.0, 1000.0, 26100.0, 25100.0
EUR_START = 20000.0
# Since 2026-12-13 (lab "2026-12-13 Profit Search", part 4 "P3"): QQQ NOISE (noise_bot.py, its own GitHub workflow)
# trades on the same paper account; each of the two signals gets HALF of the Lucid budget. False = Williams alone.
NOISE_ON = True
SPLIT = 0.5 if NOISE_ON else 1.0

wb.NAME = "Lucid Paper"
wb.MAX_NOTIONAL, wb.BP_SHARE = 4.0, 0.95     # the Lucid account's Alpaca order cap (its NOISE is sized in MNQ budgets)
wb.MSG_HEAD = "Lucid bots (iedomāts Lucid 25K konts)"
wb.ORDER_PREFIX = "L"
wb.STATE_DIR = os.path.join(wb.HERE, "state_lucid")
LEDGER = os.path.join(wb.STATE_DIR, "ledger.json")
log = logging.getLogger("lucid")
TODAY = dict(day=None, nr4=False)          # filled by auto() before the Williams phases run


def mes_count(up, dn, o):
    b = load_book()
    budget = (BUDGET_EVAL if b["phase"] == "eval" else BUDGET_FUNDED) * SPLIT * (NR4_FACTOR if TODAY["nr4"] else 1.0)
    cap = MAX_MES if b["phase"] == "eval" or b["bal"] - START >= 1000 else 10    # Lucid funded scaling plan
    return int(min(cap, budget // (wb.risk_per_share(up, dn, o) * MES_SHARES + COST_MES))), budget


def size_shares(eq, cap, up, dn, o):
    k, budget = mes_count(up, dn, o)
    json.dump(dict(mes=k, budget=budget, nr4=TODAY["nr4"]), open(mes_file(TODAY["day"]), "w"))
    return int(min(k * MES_SHARES, cap / max(up, o))) if k > 0 else 0


def skip_text(up, dn):
    o = (up + dn) / 2
    k, budget = mes_count(up, dn, o)
    return (f"Stops pārāk tālu: 1 MES riskētu {wb.risk_per_share(up, dn, o) * MES_SHARES + COST_MES:.0f} $, šodienas riska budžets "
            f"{budget:.0f} $. Darījuma nebūs.")


def mes_file(day):
    os.makedirs(wb.STATE_DIR, exist_ok=True)
    return os.path.join(wb.STATE_DIR, f"{day}.mes.json")


def nr4_today(api, day):
    """Yesterday's 09:30-16:00 range narrower than each of the 3 sessions before (same as the lab)."""
    d = pd.Timestamp(day)
    cal = [c for c in api.calendar_range((d - pd.Timedelta(days=14)).date(), (d - pd.Timedelta(days=1)).date())
           if c["date"] < day][-4:]
    rg = []
    for c in cal:
        m1 = api.bars(wb.SYMBOL, "1Min", wb.at(c["date"], c["open"]), wb.at(c["date"], c["close"]) - pd.Timedelta(minutes=1), feed="sip")
        m1 = m1[(m1.index >= wb.at(c["date"], c["open"])) & (m1.index < wb.at(c["date"], c["close"]))]
        rg.append(float(m1.high.max() - m1.low.min()))
    return len(rg) == 4 and rg[-1] < min(rg[:3])


wb.size_shares = size_shares
wb.skip_text = skip_text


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
    """Lucid dollars for the day: the planned MES count x (SPY move per share x 50 - costs), real fill prices."""
    t = s.get("trade")
    if not t or not t.get("exit"):
        return 0.0
    f = mes_file(s["day"])
    k = json.load(open(f))["mes"] if os.path.exists(f) else t["qty"] / MES_SHARES
    return k * ((t["exit"] - t["entry"]) * t["side"] * MES_SHARES - COST_MES)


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
        fee = RESET_FEE if b["phase"] == "eval" else EVAL_FEE
        event = (f"{'Pārbaudījums' if b['phase'] == 'eval' else 'Finansētais konts'} beidzās: bilance {n(b['bal'])} $ "
                 f"aizsniedza zaudējumu robežu {n(floor)} $. Bots \"pērk\" jaunu pārbaudījumu par {fee:.0f} $.")
        keep = {k: b[k] for k in ("attempt", "fees", "payouts", "paid", "history", "eur", "eur_year", "days")}
        b.update(new_book()); b.update(keep)
        b["attempt"] += 1; b["fees"] += fee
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
            if len(b["payouts"]) % 5 == 0:             # Lucid moves the account live after 5 payouts: start again
                keep = {k: b[k] for k in ("attempt", "fees", "payouts", "paid", "history", "eur", "eur_year", "days")}
                b["history"].append(dict(attempt=b["attempt"], phase="funded", end=day, result="5 izmaksas"))
                b.update(new_book()); b.update(keep); b["attempt"] += 1; b["fees"] += EVAL_FEE
                event += f" Tā bija 5. izmaksa: konts beidzas, bots \"pērk\" jaunu pārbaudījumu par {EVAL_FEE:.0f} $."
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
    """Refuse to trade on an account that holds anything but SPY and QQQ (e.g. the Williams/bot 3 account with VOO)."""
    a = api.account()
    other = [p["symbol"] for p in api._t("/v2/positions") if p["symbol"] not in (wb.SYMBOL, "QQQ")]
    if other:
        raise SystemExit(f"Account {a['account_number']} holds {other}: not an empty Lucid account. Refusing to start.")
    if float(a["equity"]) < 25500:
        print(f"Brīdinājums: kontā {n(float(a['equity']))} $, zem 25 000 $ Alpaca bloķē dienas tirdzniecību.")


def auto(api):
    check_account(api)
    day = wb.now().date().isoformat()
    s0 = wb.load(day)
    if not s0["open_done"] and wb.session(api, day):
        try:
            TODAY.update(day=day, nr4=nr4_today(api, day))
        except Exception as e:                        # no NR4 data: normal budget
            log.info("NR4 check failed: %s", e); TODAY.update(day=day, nr4=False)
        if TODAY["nr4"]: print(f"{day}: NR4 diena, riska budžets divkāršs")
    TODAY["day"] = day
    wb.auto(api)
    s = wb.load(day)
    if not s["done"]:
        return
    noise = 0.0
    if NOISE_ON:
        import noise_bot as nb
        sess = wb.session(api, day)
        if sess and sess[1] == "16:00" and wb.now() < wb.at(day, "16:30"):
            wb.sleep_until(wb.at(day, "15:59:40"))        # noise_bot closes at 15:59; this is only the safety net
            if nb.broker_qty(api) != 0 and not api.open_orders("QQQ"):   # an open order = the closing-auction exit
                q = nb.broker_qty(api)
                api.market_order("QQQ", "sell" if q > 0 else "buy", abs(q), f"L-{day}-qqq-safety")
                print("QQQ pozīcija vēl bija atvērta 15:59:40, aizvērta.")
            wb.sleep_until(wb.at(day, "16:00:30"))
        noise = nb.day_pnl(api, day)
    b = load_book()
    event = book_day(b, day, day_pnl(s) + noise)
    if event is None and day in b["days"] and b.get("last_msg") == day:
        return
    b["last_msg"] = day
    save_book(b)
    with open(os.path.join(wb.JOURNAL_DIR, f"{day} {wb.NAME}.md"), "a", encoding="utf-8") as f:
        mf_ = mes_file(day)
        plan = json.load(open(mf_)) if os.path.exists(mf_) else {}
        f.write(f"## Iedomātie konti (Claude bots)\n- Plāns: {plan.get('mes', 0)} MES, riska budžets {plan.get('budget', 0):.0f} $"
                f"{' (NR4 diena, divkāršs)' if plan.get('nr4') else ''}\n- Dienas rezultāts Lucid kontā (pēc 4,50 $ izmaksām "
                f"uz MES): Williams {day_pnl(s):+.2f} $" + (f", QQQ NOISE {noise:+.2f} $" if NOISE_ON else "") + "\n" + (f"- {event}\n" if event else "") + f"- {summary(b)}\n")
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
