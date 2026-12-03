---
tags: [trade]
date: 2026-12-03
symbol: SPY
account: paper
strategy: "[[Overnight Report 2026-11-18|Williams]]"
trades: 1
result_R: 0.78
---
# 2026-12-03 Williams Paper Bot

Rakstījis bots. Noteikums: pārrāvums no atvēršanas ± puse no vakardienas diapazona, līdz 12:00 NY, stops otrā līnijā, ārā pie slēguma. Papīra konts, nav īsta nauda.

## Līmeņi
- Vakardienas diapazons: 736.75 – 741.32 (4.57 $)
- Atvēršana: 733.13
- Pirkt virs: **735.41**, pārdot zem: **730.85**
- Daudzums: 549 akcijas (risks ~2503 $ no 101070 $)

## Darījums
| Virziens | Ieeja | Laiks | Stops | Izeja | Laiks | Kā | P&L $ | R |
|---|---|---|---|---|---|---|---|---|
| pirkt | 735.48 | 09:42 | 730.85 | 739.10 | 15:58 | slēgums | 1985.57 | 0.78 |

## Piezīmes
- 09:31 Līmeņi: pirkt virs 735.41, pārdot zem 730.85, 549 akcijas. Bots vēro cenu līdz 12:00.
- 09:42 Ieeja pirkt 549 pie 735.48 (līmenis 735.41).
- 09:42 Stops brokerī pie 730.85.

## Pārskats (Claude)
*Salīdzinājums ar nākotnes testu (05 Bot/forward) un mācības.*
