---
tags: [trade]
date: 2026-12-22
symbol: SPY
account: paper
strategy: "[[Overnight Report 2026-11-18|Williams]]"
trades: 1
result_R: -0.99
---
# 2026-12-22 Williams Paper Bot

Rakstījis bots. Noteikums (kopš 2026-12-13): pārrāvums no atvēršanas ± 0,6 × vakardienas diapazons, ieeja līdz 12:00 NY, stops pie dienas atvēršanas cenas, mērķis 2R, citādi ārā pie slēguma. Papīra konts, nav īsta nauda.

## Līmeņi
- Vakardienas diapazons: 728.35 – 733.45 (5.10 $)
- Atvēršana: 728.86
- Pirkt virs: **731.92**, pārdot zem: **725.80**
- Daudzums: 258 akcijas (risks ~1579 $ no 99402 $)

## Darījums
| Virziens | Ieeja | Laiks | Stops | Izeja | Laiks | Kā | P&L $ | R |
|---|---|---|---|---|---|---|---|---|
| pārdot | 725.78 | 11:24 | 728.86 | 728.84 | 15:56 | stops | -790.34 | -0.99 |

## Piezīmes
- 09:31 Līmeņi: pirkt virs 731.92, pārdot zem 725.80, 258 akcijas. Bots vēro cenu līdz 12:00.
- 11:24 Ieeja pārdot 258 pie 725.78 (līmenis 725.80).
- 11:24 Brokerī stops 728.86 un mērķis 719.62 (OCO).

## Pārskats (Claude)
*Salīdzinājums ar nākotnes testu (05 Bot/forward) un mācības.*
