---
tags: [trade]
date: 2026-12-01
symbol: SPY
account: paper
strategy: "[[Overnight Report 2026-11-18|Williams]]"
trades: 1
result_R: -0.04
---
# 2026-12-01 Williams Paper Bot

Rakstījis bots. Noteikums: pārrāvums no atvēršanas ± puse no vakardienas diapazona, līdz 12:00 NY, stops otrā līnijā, ārā pie slēguma. Papīra konts, nav īsta nauda.

## Līmeņi
- Vakardienas diapazons: 728.83 – 735.74 (6.91 $)
- Atvēršana: 735.55
- Pirkt virs: **739.01**, pārdot zem: **732.10**
- Daudzums: 547 akcijas (risks ~3780 $ no 101241 $)

## Darījums
| Virziens | Ieeja | Laiks | Stops | Izeja | Laiks | Kā | P&L $ | R |
|---|---|---|---|---|---|---|---|---|
| pirkt | 739.12 | 10:55 | 732.10 | 738.81 | 15:58 | slēgums | -169.41 | -0.04 |

## Piezīmes
- 10:47 Līmeņi: pirkt virs 739.01, pārdot zem 732.10, 547 akcijas. Bots vēro cenu līdz 12:00.
- 10:55 Ieeja pirkt 547 pie 739.12 (līmenis 739.01).
- 10:56 Stops brokerī pie 732.10.

## Pārskats (Claude)
*Salīdzinājums ar nākotnes testu (05 Bot/forward) un mācības.*
