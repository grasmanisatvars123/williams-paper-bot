"""QQQ "noise area" momentum on the Lucid PAPER account (added 2026-12-13). PAPER ONLY, no real money.

Source: Zarattini, Aziz, Barbon 2024 "Beat the Market: An Effective Intraday Momentum Strategy for S&P500 ETF (SPY)";
tested in the Trading Vault lab "2026-12-13 Profit Search" (pre-registered rules, part 1 and part 4 "P3"): on QQQ
+0.062R per trade 2016-2022 and +0.078R 2022-2026 after 2 bp costs; with the SPY Williams bot at half budget each,
the imagined Lucid 25K account made +1,219 EUR/yr on 2022-2026 vs +1,037 for SPY Williams alone.

Rule (exactly as the lab, research_bt.py "s_noise" v1):
  sigma(m) = mean over the previous 14 full sessions of |close at minute m / that day's open - 1|
  upper = max(today's open, yesterday's close) x (1 + sigma), lower = min(...) x (1 - sigma)
  at 10:00, 10:30, ... 15:30 (the close of the minute before): above upper -> long, below lower -> short, else flat;
  the order goes in at once at market. Everything is closed at 15:59. Half days (close before 16:00): no trades.
Size: MNQ (Micro Nasdaq, $2 x Nasdaq-100) ~ 80 QQQ shares. MNQ = floor(budget / (sigma x open x 80 + 2 bp)), budget
= half of the Lucid budget ($150 evaluation / $200 funded), together with today's Williams MES at most the Lucid cap.
The imagined Lucid book (lucid_bot.py) reads the day's fills from Alpaca: the MNQ count is in each order's client id.

Since 2026-12-14 the same file also runs on the WILLIAMS paper account (env NOISE_ACCOUNT=williams, workflow
noise-williams.yml; lab "2026-12-14 NOISE on Williams Account", pre-registered, passed): real QQQ shares, 2 x equity
per signal (Williams SPY then at most 2 x, together at most 95 % of the day-trading buying power), and the VWAP trail
of the paper (long only above max(upper, VWAP), short only below min(lower, VWAP); VWAP: see vwap_at).
A long-to-short change is sent as two orders (close, then open). Out with a market order at 15:57, so bot 3 (VOO)
finds the buying power free at 15:58:40.

Run:  python noise_bot.py auto | status      (keys: GitHub secrets LUCID_ALPACA_API_KEY / _SECRET_KEY, or for
      NOISE_ACCOUNT=williams the Williams ALPACA_API_KEY / _SECRET_KEY)
"""
import json, logging, os, sys, time
import numpy as np
import pandas as pd
import williams_bot as wb
from alpaca import Alpaca, ApiError

ACCOUNT = os.environ.get("NOISE_ACCOUNT", "lucid")        # "lucid" (imagined MNQ) or "williams" (real shares)
W = ACCOUNT == "williams"
if not W:
    import lucid_bot as lb                  # only on the Lucid account: importing it switches williams_bot to state_lucid
SYMBOL = "QQQ"
MNQ_SHARES = 80
UNIT_SH = 1 if W else MNQ_SHARES          # shares per unit of s["mnq"] (Williams account: the unit is one share)
LEV = 2.0                                  # Williams account: 2 x equity per signal
DTBP_SHARE = 0.475                         # ... and at most this share of the morning's day-trading buying power
VWAP_ON = W
COST_MNQ = 3.00            # commission + fees $2 per round trip, 1 tick ($0.50) slippage each side
SIZE_BP = 2.0              # the lab's cost in the size formula
LOOKBACK = 14
CHECK_MIN = list(range(29, 360, 30))       # minute index (0 = 09:30) whose close decides; act one minute later
EXIT_AT = "15:57" if W else "15:45"   # Lucid: market-on-close order (16:00 auction); Williams: market order
EXIT_LATE = "15:59"         # plain market order if Alpaca refuses the market-on-close order
RUN_MINUTES = float(os.environ.get("RUN_MINUTES", "330"))   # a GitHub job lasts at most 350 minutes here
PREFIX = "WN" if W else "LN"
log = logging.getLogger("noise")


def hhmm(c):
    m = 570 + c + 1
    return f"{m // 60:02d}:{m % 60:02d}"


def path(day):
    os.makedirs(wb.STATE_DIR, exist_ok=True)
    return os.path.join(wb.STATE_DIR, f"{day}.noise.json")


def load(day):
    s = dict(day=day, sig=None, open_px=None, prev_close=None, mnq=0, pos=0, checks={}, orders=[], notes=[], done=False,
             eq=None, dtbp=None)
    if os.path.exists(path(day)):
        s.update(json.load(open(path(day), encoding="utf-8")))
    return s


def save(s):
    json.dump(s, open(path(s["day"]) + ".tmp", "w", encoding="utf-8"), indent=1)
    os.replace(path(s["day"]) + ".tmp", path(s["day"]))


def note(s, text):
    log.info(text)
    s["notes"].append(f"{wb.now():%H:%M} {text}")


# ---------------------------------------------------------------- market data
def full_days_before(api, day, n):
    d = pd.Timestamp(day)
    cal = api.calendar_range((d - pd.Timedelta(days=45)).date(), (d - pd.Timedelta(days=1)).date())
    cal = [c for c in cal if c["date"] < day]
    return [c["date"] for c in cal if c["close"] == "16:00"][-n:], cal[-1]


def day_minutes(m1, day):
    """390 closes (09:30..15:59) and the open of one session, gaps filled forward like the lab."""
    x = m1[(m1.index >= wb.at(day, "09:30")) & (m1.index < wb.at(day, "16:00"))]
    idx = ((x.index - wb.at(day, "09:30")).total_seconds() // 60).astype(int)
    c = pd.Series(np.nan, index=range(390)); c[idx] = x.close.values
    return float(x.open.iloc[0]), c.ffill().bfill().values, len(x)


def prepare(api, s):
    """sigma per check minute, yesterday's close and today's open."""
    day = s["day"]
    if W and s.get("eq") is None:
        a = api.account()
        s["eq"], s["dtbp"] = float(a["equity"]), float(a.get("daytrading_buying_power") or 0)
        note(s, f"Konts {s['eq']:,.0f} $, dienas pirkšanas spēja {s['dtbp']:,.0f} $.")
    if s["sig"] is None:
        days, last = full_days_before(api, day, LOOKBACK)
        m1 = api.bars(SYMBOL, "1Min", wb.at(days[0], "09:30"), wb.at(last["date"], "16:00"), feed="sip")
        moves = []
        for d in days:
            o, c, n = day_minutes(m1, d)
            if n >= 380:
                moves.append(np.abs(c / o - 1))
        sig = np.mean(moves, 0)
        s["sig"] = {str(c): float(sig[c]) for c in CHECK_MIN}
        y = m1[(m1.index >= wb.at(last["date"], "09:30")) & (m1.index < wb.at(last["date"], last["close"]))]
        s["prev_close"] = float(y.close.iloc[-1])
        note(s, f"{len(moves)} dienu troksnis: 10:00 {sig[29]:.3%}, 12:00 {sig[149]:.3%}, 15:30 {sig[359]:.3%}; "
                f"vakar slēgums {s['prev_close']:.2f}.")
    if s["open_px"] is None and wb.now() >= wb.at(day, "09:31"):
        feed = "sip" if wb.now() >= wb.at(day, "09:47") else "iex"   # free data: SIP only 15+ minutes back
        m1 = api.bars(SYMBOL, "1Min", wb.at(day, "09:30"), wb.at(day, "09:31"), feed=feed)
        m1 = m1[m1.index >= wb.at(day, "09:30")]
        s["open_px"] = float(m1.open.iloc[0]) if len(m1) else api.latest_price(SYMBOL)
        note(s, f"Atvēršana {s['open_px']:.2f} ({feed}).")


def close_at(api, day, c):
    """Close of the minute bar c (IEX, the free real-time feed); the last trade if that bar is missing."""
    t0 = wb.at(day, "09:30") + pd.Timedelta(minutes=c)
    m1 = api.bars(SYMBOL, "1Min", t0 - pd.Timedelta(minutes=5), t0 + pd.Timedelta(minutes=1), feed="iex")
    m1 = m1[m1.index <= t0]
    return float(m1.close.iloc[-1]) if len(m1) else api.latest_price(SYMBOL)


def vwap_at(api, day, c):
    """VWAP 09:30 .. minute c, typical price (H+L+C)/3 like the lab. Free data: the full-market SIP minutes up to
    16 minutes back, the newest minutes from IEX with their volume scaled by the SIP/IEX volume ratio of the earlier
    part (checked on 14 days in 2026-11/12: side of price vs VWAP equal to the full SIP VWAP at 168 of 168 checks;
    IEX alone differed at 3). IEX alone if SIP fails. None without volume."""
    t0 = wb.at(day, "09:30") + pd.Timedelta(minutes=c)
    cut = t0 - pd.Timedelta(minutes=16)
    iex = api.bars(SYMBOL, "1Min", wb.at(day, "09:30"), t0 + pd.Timedelta(minutes=1), feed="iex", volume=True)
    iex = iex[iex.index <= t0]
    sip = iex.iloc[:0]
    if cut >= wb.at(day, "09:30"):
        try:
            sip = api.bars(SYMBOL, "1Min", wb.at(day, "09:30"), cut + pd.Timedelta(minutes=1), feed="sip", volume=True)
            sip = sip[sip.index <= cut]
        except ApiError:
            sip = iex.iloc[:0]
    if len(sip):
        i1 = iex[iex.index <= cut]
        k = sip.volume.sum() / i1.volume.sum() if i1.volume.sum() > 0 else 1.0
        rest = iex[iex.index > cut]
        x = pd.concat([sip, rest.assign(volume=rest.volume * k)])
    else:
        x = iex
    v = x.volume.sum() if len(x) else 0
    if v <= 0:
        return None
    return float((((x.high + x.low + x.close) / 3) * x.volume).sum() / v)


# ---------------------------------------------------------------- orders
def broker_qty(api):
    p = api.position(SYMBOL)
    return int(float(p["qty"])) if p else 0


def go_to(api, s, target_mnq, when, tif="day"):
    """Move the paper position to target_mnq x UNIT_SH shares (buying power permitting) with a market order;
    a change of side goes in two orders (Alpaca does not promise to take one order across zero)."""
    have = broker_qty(api)
    if target_mnq != 0 and (np.sign(target_mnq) * np.sign(s["mnq"]) < 0 or np.sign(target_mnq) * np.sign(have) < 0):
        go_to(api, s, 0, when, tif)
        have = broker_qty(api)
    want_sh = target_mnq * UNIT_SH
    if want_sh != 0 and abs(want_sh) > abs(have):
        a = api.account()
        bp = float(a.get("daytrading_buying_power") or 0) if W else float(a["buying_power"])
        room = bp * 0.95 / api.latest_price(SYMBOL)
        want_sh = int(np.sign(want_sh)) * int(min(abs(want_sh), abs(have) + room))
    q = want_sh - have
    prev = s["mnq"]
    s["mnq"] = target_mnq
    if q == 0 and target_mnq == prev:
        return
    cid = f"{PREFIX}-{s['day']}-{when.replace(':', '')}_{target_mnq}_{prev}_{int(time.time())}"   # MNQ now / before
    if q == 0:                     # nothing to send (e.g. capped to zero shares): still record the imagined change
        s["orders"].append(dict(cid=cid, id=None, price=api.latest_price(SYMBOL), mnq=target_mnq, prev=prev, shares=0))
        return
    o = api.market_order(SYMBOL, "buy" if q > 0 else "sell", abs(q), cid, tif)
    if tif == "cls":
        s["orders"].append(dict(cid=cid, id=o["id"], price=None, mnq=target_mnq, prev=prev, shares=q))
        note(s, f"{when}: slēguma orderis {abs(q)} QQQ akcijām (izpildīsies 16:00).")
        return
    for _ in range(30):
        o = api.order(o["id"])
        if wb.fill(o): break
        time.sleep(1)
    f = wb.fill(o)
    price = f[0] if f else api.latest_price(SYMBOL)
    s["orders"].append(dict(cid=cid, id=o["id"], price=price, mnq=target_mnq, prev=prev, shares=q))
    side = {1: "pirkts", -1: "pārdots", 0: "bez pozīcijas"}[int(np.sign(target_mnq))]
    if W:
        note(s, f"{when}: {side}, {abs(q)} QQQ akcijas pie {price:.2f} (tagad {target_mnq:+d}).")
    else:
        note(s, f"{when}: {side} {abs(target_mnq)} MNQ ({abs(q)} QQQ akcijas pie {price:.2f}).")


def size(s, c, price):
    if W:
        cap = LEV * s["eq"]
        if s.get("dtbp"):
            cap = min(cap, DTBP_SHARE * s["dtbp"])
        return int(max(0, cap // price))
    b = lb.load_book()
    budget = (lb.BUDGET_EVAL if b["phase"] == "eval" else lb.BUDGET_FUNDED) * lb.SPLIT
    cap = lb.MAX_MES if b["phase"] == "eval" or b["bal"] - lb.START >= 1000 else 10
    mf = lb.mes_file(s["day"])
    used = json.load(open(mf)).get("mes", 0) if os.path.exists(mf) else 0
    risk = s["sig"][str(c)] * s["open_px"] * MNQ_SHARES + SIZE_BP * 1e-4 * price * MNQ_SHARES
    return int(max(0, min(cap - used, budget // risk)))


def decide(s, c, x, vw=None):
    sig = s["sig"][str(c)]
    up = max(s["open_px"], s["prev_close"]) * (1 + sig)
    lo = min(s["open_px"], s["prev_close"]) * (1 - sig)
    if vw is not None:                       # the VWAP trail (Williams account)
        up, lo = max(up, vw), min(lo, vw)
    return (1 if x > up else -1 if x < lo else 0), up, lo


# ---------------------------------------------------------------- run
def auto(api):
    if not W:
        lb.check_account(api)
    started = wb.now()
    day = started.date().isoformat()
    s = load(day)
    if s["done"]:
        print(f"{day}: NOISE jau pabeigts"); return
    if W and day < "2026-12-15":            # today (2026-12-14) Williams already trades at 4 x: start tomorrow
        print(f"{day}: NOISE Williams kontā sāk 2026-12-15"); return
    sess = wb.session(api, day)
    if not sess or sess[1] != "16:00":
        s["done"] = True; note(s, "Birža slēgta vai saīsināta diena: NOISE netirgo."); save(s); return
    if started < wb.at(day, "06:40") or started >= wb.at(day, "16:00"):          # same night guard as Williams
        print(f"{day}: ārpus darba laika ({started:%H:%M} New York)"); return
    deadline = started + pd.Timedelta(minutes=RUN_MINUTES)
    try:
        prepare(api, s); save(s)
        for c in CHECK_MIN:
            key, t = str(c), wb.at(day, hhmm(c))
            if key in s["checks"]:
                continue
            nxt = [x for x in CHECK_MIN if x > c]
            if nxt and wb.now() >= wb.at(day, hhmm(nxt[0])):     # a later check is also past: this one was missed
                s["checks"][key] = "nokavēts"; continue
            if t > deadline:
                note(s, "Šī palaišana beidz darbu, nākamā turpinās."); return
            wb.sleep_until(t + pd.Timedelta(seconds=3))
            prepare(api, s)
            x = close_at(api, day, c)
            vw = vwap_at(api, day, c) if VWAP_ON else None
            want, up, lo = decide(s, c, x, vw)
            cur = s["pos"]                           # the signal's side (a size of 0 MNQ still counts, like the lab)
            s["checks"][key] = f"{x:.2f} josla {lo:.2f}-{up:.2f}" + (f" (VWAP {vw:.2f})" if vw else "") + f" -> {want:+d}"
            if want != cur:
                s["pos"] = want
                go_to(api, s, want * size(s, c, x) if want else 0, hhmm(c))
            save(s)
        t = wb.at(day, EXIT_AT)
        if t > deadline:
            note(s, "Šī palaišana beidz darbu, nākamā aizvērs pozīciju."); return
        wb.sleep_until(t)
        if W and (s["mnq"] != 0 or broker_qty(api) != 0):
            try:
                go_to(api, s, 0, EXIT_AT)
            except ApiError as e:
                note(s, f"Alpaca nepieņēma izejas orderi ({str(e)[:80]}); vēlreiz 15:59.")
                wb.sleep_until(wb.at(day, EXIT_LATE))
                go_to(api, s, 0, EXIT_LATE)
        elif s["mnq"] != 0 or broker_qty(api) != 0:
            m = s["mnq"]
            try:
                go_to(api, s, 0, EXIT_AT, "cls")
            except ApiError as e:
                note(s, f"Alpaca nepieņēma slēguma orderi ({str(e)[:80]}); ārā 15:59 ar tirgus orderi.")
                s["mnq"] = m
                wb.sleep_until(wb.at(day, EXIT_LATE))
                go_to(api, s, 0, EXIT_LATE)
        s["done"] = True
        if W:
            pnl = shares_pnl(s)
            s["pnl"] = pnl
            note(s, f"NOISE dienas darbs pabeigts: QQQ rezultāts {pnl:+,.0f} $.")
            if os.environ.get("MSG_FILE") and any(o["shares"] for o in s["orders"]):
                open(os.environ["MSG_FILE"], "w", encoding="utf-8").write(
                    f"Williams konts, QQQ NOISE {day}: {pnl:+,.0f} $ ({sum(1 for o in s['orders'] if o['shares'])} orderi). "
                    "Papīra konts, ne īsta nauda.")
        else:
            note(s, "NOISE dienas darbs pabeigts; rezultātu Lucid grāmatā ieraksta lucid_bot.py pēc 16:00.")
    finally:
        save(s)


def shares_pnl(s):
    """Williams account: dollars of the day's QQQ orders from their fill prices (a flat day ends at zero shares)."""
    return float(-sum(o["shares"] * o["price"] for o in s["orders"] if o["shares"] and o["price"] is not None))


def day_pnl(api, day):
    """Imagined Lucid dollars of the day's NOISE trades, from the filled orders at Alpaca (MNQ counts in the ids)."""
    after = (pd.Timestamp(day) - pd.Timedelta(days=1)).strftime("%Y-%m-%dT20:00:00Z")
    rows = api._t(f"/v2/orders?status=closed&symbols={SYMBOL}&limit=200&after={after}&direction=asc")
    cash, cost, last = 0.0, 0.0, None
    for o in rows:
        cid = o.get("client_order_id") or ""
        if not cid.startswith(f"{PREFIX}-{day}-") or not wb.fill(o):
            continue
        parts = cid.split("_")
        mnq, prev = int(parts[1]), int(parts[2])
        d = mnq - prev
        cash -= d * float(o["filled_avg_price"]) * MNQ_SHARES
        cost += abs(d) * COST_MNQ / 2
        last = mnq
    if last not in (None, 0):            # still open (should not happen after 15:59): value it at the last price
        cash += last * api.latest_price(SYMBOL) * MNQ_SHARES
    return cash - cost


def status(api):
    p = api.position(SYMBOL)
    print("QQQ position:", {k: p.get(k) for k in ("qty", "avg_entry_price", "unrealized_pl")} if p else None)
    day = wb.now().date().isoformat()
    print(json.dumps(load(day), indent=1, ensure_ascii=False)[:3000])


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    mode = sys.argv[1] if len(sys.argv) > 1 else "auto"
    api = Alpaca(env_file=os.path.join(os.path.expanduser("~"), "alpaca-paper.env" if W else "alpaca-lucid.env"))
    {"auto": auto, "status": status}[mode](api)
