---
tags: [trade]
date: 2026-12-18
symbol: SPY
account: paper
strategy: "[[Overnight Report 2026-11-18|Williams]]"
trades: 1
result_R: 0.11
---
# 2026-12-18 Williams Paper Bot

Rakstījis bots. Noteikums (kopš 2026-12-13): pārrāvums no atvēršanas ± 0,6 × vakardienas diapazons, ieeja līdz 12:00 NY, stops pie dienas atvēršanas cenas, mērķis 2R, citādi ārā pie slēguma. Papīra konts, nav īsta nauda.

## Līmeņi
- Vakardienas diapazons: 704.86 – 719.24 (14.38 $)
- Atvēršana: 716.89
- Pirkt virs: **725.52**, pārdot zem: **708.26**
- Daudzums: 257 akcijas (risks ~4436 $ no 98384 $)

## Darījums
| Virziens | Ieeja | Laiks | Stops | Izeja | Laiks | Kā | P&L $ | R |
|---|---|---|---|---|---|---|---|---|
| pirkt | 725.52 | 11:09 | 716.89 | 726.43 | 15:58 | slēgums | 233.67 | 0.11 |

## Piezīmes
- 09:31 Līmeņi: pirkt virs 725.52, pārdot zem 708.26, 257 akcijas. Bots vēro cenu līdz 12:00.
- 11:09 Ieeja pirkt 257 pie 725.52 (līmenis 725.52).
- 11:09 Brokerī stops 716.89 un mērķis 742.78 (OCO).

## Pārskats (Claude)
*Salīdzinājums ar nākotnes testu (05 Bot/forward) un mācības.*
