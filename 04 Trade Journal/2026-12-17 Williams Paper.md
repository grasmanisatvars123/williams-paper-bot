---
tags: [trade]
date: 2026-12-17
symbol: SPY
account: paper
strategy: "[[Overnight Report 2026-11-18|Williams]]"
trades: 1
result_R: 1.05
---
# 2026-12-17 Williams Paper Bot

Rakstījis bots. Noteikums (kopš 2026-12-13): pārrāvums no atvēršanas ± 0,6 × vakardienas diapazons, ieeja līdz 12:00 NY, stops pie dienas atvēršanas cenas, mērķis 2R, citādi ārā pie slēguma. Papīra konts, nav īsta nauda.

## Līmeņi
- Vakardienas diapazons: 687.76 – 698.62 (10.86 $)
- Atvēršana: 704.89
- Pirkt virs: **711.41**, pārdot zem: **698.37**
- Daudzums: 254 akcijas (risks ~3312 $ no 95379 $)

## Darījums
| Virziens | Ieeja | Laiks | Stops | Izeja | Laiks | Kā | P&L $ | R |
|---|---|---|---|---|---|---|---|---|
| pirkt | 711.46 | 10:02 | 704.89 | 718.37 | 15:58 | slēgums | 1754.82 | 1.05 |

## Piezīmes
- 10:01 Līmeņi: pirkt virs 711.41, pārdot zem 698.37, 254 akcijas. Bots vēro cenu līdz 12:00.
- 10:02 Ieeja pirkt 254 pie 711.46 (līmenis 711.41).
- 10:02 Brokerī stops 704.89 un mērķis 724.60 (OCO).

## Pārskats (Claude)
*Salīdzinājums ar nākotnes testu (05 Bot/forward) un mācības.*
