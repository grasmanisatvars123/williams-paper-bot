---
tags: [trade]
date: 2026-12-10
symbol: SPY
account: paper
strategy: "[[Overnight Report 2026-11-18|Williams]]"
trades: 1
result_R: -1.01
---
# 2026-12-10 Williams Paper Bot

Rakstījis bots. Noteikums: pārrāvums no atvēršanas ± puse no vakardienas diapazona, līdz 12:00 NY, stops otrā līnijā, ārā pie slēguma. Papīra konts, nav īsta nauda.

## Līmeņi
- Vakardienas diapazons: 714.55 – 727.64 (13.09 $)
- Atvēršana: 718.06
- Pirkt virs: **724.61**, pārdot zem: **711.52**
- Daudzums: 568 akcijas (risks ~7435 $ no 103047 $)

## Darījums
| Virziens | Ieeja | Laiks | Stops | Izeja | Laiks | Kā | P&L $ | R |
|---|---|---|---|---|---|---|---|---|
| pirkt | 724.91 | 09:40 | 711.52 | 711.42 | 11:00 | stops | -7659.07 | -1.01 |

## Piezīmes
- 09:31 Līmeņi: pirkt virs 724.61, pārdot zem 711.52, 568 akcijas. Bots vēro cenu līdz 12:00.
- 09:40 Ieeja pirkt 568 pie 724.91 (līmenis 724.61).
- 09:40 Stops brokerī pie 711.52.

## Pārskats (Claude)
*Salīdzinājums ar nākotnes testu (05 Bot/forward) un mācības.*
