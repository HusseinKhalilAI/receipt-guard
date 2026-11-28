# Receipt Guard – Line Labeling Guideline

## Labels
| Label | What it is | Example |
|---|---|---|
| MERCHANT | The line with the shop's name | SPAR Markt Wiener Neustadt |
| HEADER | Other lines above the items: address, phone, VAT ID (ATU…), legal entity, "EUR" heading | ATU12345678 |
| META | Anything identifying this receipt/transaction: date, time, receipt or transaction number, register, cashier or server (even if empty), copy markers | Bon 4711  21.10.26 14:02 / Rechnungskopie |
| ITEM | The line that carries an item's price | Vollmilch 1L   1,49 A |
| ITEM_INFO | Any other line of that item: quantity, weight, unit price, wrapped name | 2 x 1,29 / 0,512 kg x 2,99 €/kg |
| DISCOUNT | Negative adjustment that changes the amount owed | jö Rabatt -25%   -0,37 |
| DEPOSIT | Pfand (+) and returned empties (−) | Pfand Einweg   0,25 |
| SUBTOTAL | Any sum before the final one | Zwischensumme   12,40 |
| TOTAL | The amount owed, exactly one per receipt | SUMME EUR   12,03 |
| TAX | Every row of the VAT table, including its header row | A 20%  8,00  1,60  9,60 |
| PAYMENT | Payment method, amount given, card info, tip | Bar   20,00 |
| CHANGE | Change returned | Rückgeld   7,97 |
| OTHER | Thanks, loyalty points, ads, the RKSV code line, anything else | Danke für Ihren Einkauf |

## Rules
1. One printed line = one label. Label by function, not by the words on it.
2. Within an item, the line with the price is ITEM; all other lines of that item are ITEM_INFO.
3. A discount stays DISCOUNT even when it sits inside an item block.
4. TOTAL is the final amount owed. Any earlier "Summe" is SUBTOTAL.
5. Everything from the payment method down to the change is PAYMENT or CHANGE.
6. If the shop's name exists only as a logo, there is no MERCHANT line.
7. When unsure, use OTHER.
8. Check: ITEM + DISCOUNT + DEPOSIT must equal TOTAL.
9. The card-terminal slip (terminal ID, card type, Betrag, approval code) is entirely PAYMENT.
10. Info-only discount lines that don't change the total (e.g. "Aktionsersparnis", "20% von 8,75 -> 7,00") are ITEM_INFO, not DISCOUNT.
11. Empties returns (Leergut) are DEPOSIT with a negative amount.
12. Only the shop-name line is MERCHANT; legal entity line, VAT ID and "EUR" heading are HEADER.
13. Cashier/server lines are META even when they hold only a name ("Magdalena K1") or no value ("Bedienung keine Angabe").
14. Inside the card-terminal slip, rule 9 wins: its receipt numbers ("Beleg-Nr.") and headings ("Kundenbeleg") stay PAYMENT.