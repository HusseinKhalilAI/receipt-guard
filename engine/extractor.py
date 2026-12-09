from dataclasses import dataclass, field
from datetime import date, time
from decimal import Decimal
import re
from engine.rule_parser import (
    extract_amount,amount_pattern,
    date_pattern,
    time_pattern,
    header_patterns ,
    whole_word_payment_pattern,
    keywords_for_total,
    keywords_for_subtotal
    )



@dataclass
class VAT:
    rate: Decimal | None = None
    net: Decimal | None = None
    tax: Decimal | None = None
    gross: Decimal | None = None

@dataclass
class Item:
    name: str | None = None
    amount: Decimal | None = None


@dataclass
class ReceiptField:
    merchant: str | None = None
    total: Decimal | None = None
    subtotal: Decimal | None = None
    register_date: date | None = None
    register_time: time | None = None
    payment_method: str | None = None
    vat_id: str | None = None
    discounts: list[Decimal] = field(default_factory=list)
    deposits: list[Decimal] = field(default_factory=list)
    items: list[Item] = field(default_factory=list)
    vat: list[VAT] = field(default_factory=list)
    



def extract_date(line) -> date | None:
    date_match = re.search(date_pattern, line)
    if not date_match:
        return None
    date_text = date_match.group(0)
    date_parts = date_text.split(date_match.group(1))
    if len(date_parts[2]) == 2:
            year_part = f"20{date_parts[2]}" 
    else:
        year_part = date_parts[2]
    try: 
        date_output = date(int(year_part),int(date_parts[1]),int(date_parts[0]))
        return date_output
    except  ValueError:
        return None

def extract_time(line:str) -> time|None:
    time_match = re.search(time_pattern, line)
    if not time_match:
        return None
    time_text = time_match.group(0)
    time_parts = time_text.split(":")
    if len(time_parts) == 2:
        seconds = "00"
    else:
        seconds = time_parts[2]
    try: 
        time_output = time(int(time_parts[0]),int(time_parts[1]),int(seconds))
        return time_output
    except  ValueError:
        return None

def extract_vat_id(line:str) -> str|None:
    vat_id_pattern = header_patterns[0]
    vat_id_match = re.search(vat_id_pattern, line,re.IGNORECASE)
    if not vat_id_match:
        return None
    vat_id_text = vat_id_match.group(0).upper().split()
    vat_id = "".join(vat_id_text)
    return vat_id

def extract_payment_method(line:str) -> str | None:
    card_keywords = ("karte", "bankomat", "maestro", "visa", "mastercard", "debit",
        "kontaktlos", "eft", "nfc")
    cash_keywords = (whole_word_payment_pattern,"gegeben", "bargeld")
    if any(card_kw in line.lower() for card_kw in card_keywords):
        return  "Card"
    elif any(re.search(cash_kw, line.lower()) for cash_kw in cash_keywords):
        return  "Cash"
    else: 
        return None

def extract_item(line:str) -> Item:
    amount = extract_amount(line)
    if amount is  None:
        return Item(name=line.strip(), amount=None)
    last_amount_match = list(re.finditer(amount_pattern, line))[-1]
    item_name = line[:last_amount_match.start()].strip()
    return Item(name=item_name, amount=amount)

vat_rate_pattern = r"(\d{1,2}(?:[.,]\d{1,2})?)\s?%"

vat_slot_keywords = (
    ("netto", "net"),
    ("brutto", "gross"),
    ("umsatz", "gross"),
    ("inkl", "gross"),
    ("mwst", "tax"),
    ("ust", "tax"),
    ("steuer", "tax"),
)


def find_vat_slot(line: str) -> str | None:
    lowered_line = line.lower()
    for slot_keyword, slot_name in vat_slot_keywords:
        if slot_keyword in lowered_line:
            return slot_name
    return None

def extract_vat_rate(line: str) -> Decimal | None:
    rate_match = re.search(vat_rate_pattern, line)
    if rate_match is None:
        return None
    return Decimal(rate_match.group(1).replace(",", "."))

def extract_vat_row(line: str) -> VAT | None:
    rate_match = re.search(vat_rate_pattern, line)
    if rate_match is None:
        return None
    line_without_rate = line[:rate_match.start()] + " " + line[rate_match.end():]
    amounts = [extract_amount(amount_match.group(0)) for amount_match in re.finditer(amount_pattern, line_without_rate)]
    vat_row = VAT(rate=extract_vat_rate(line))
    if len(amounts) == 3:
        vat_row.tax, vat_row.net, vat_row.gross = sorted(amounts)
    elif len(amounts) == 1:
        vat_slot = find_vat_slot(line)
        if vat_slot is not None:
            setattr(vat_row, vat_slot, amounts[0])
    return vat_row

currency_words = ("eur", "€")


def is_bare_amount_line(line: str) -> bool:
    if extract_amount(line) is None:
        return False
    remaining_text = re.sub(amount_pattern, "", line.lower())
    for currency_word in currency_words:
        remaining_text = remaining_text.replace(currency_word, "")
    return remaining_text.strip(" :") == ""


def find_split_total(lines: list[str]) -> Decimal | None:
    for line_idx, line in enumerate(lines):
        lowered_line = line.lower()
        is_total_heading = (
            any(total_keyword in lowered_line for total_keyword in keywords_for_total)
            and not any(subtotal_keyword in lowered_line for subtotal_keyword in keywords_for_subtotal)
            and extract_amount(line) is None
        )
        if not is_total_heading:
            continue
        if line_idx + 1 < len(lines) and is_bare_amount_line(lines[line_idx + 1]):
            return extract_amount(lines[line_idx + 1])
        if line_idx > 0 and is_bare_amount_line(lines[line_idx - 1]):
            return extract_amount(lines[line_idx - 1])
    return None

def receipt_fields_extractor(lines: list[str], labels: list[str]) -> ReceiptField: # extract entrties from the labeled lines according to the label. 
    
    field = ReceiptField()
    rateless_vat_values = []
    
    for line, label in zip(lines,labels):

        if label == "MERCHANT" and  field.merchant is None:
            field.merchant = line

        elif label == "SUBTOTAL" and field.subtotal is None:
            field.subtotal = extract_amount(line)

        elif label == "TOTAL" and field.total is None: 
            field.total = extract_amount(line)

        elif label == "META":
            if field.register_date is None:
                field.register_date = extract_date(line)
            if field.register_time is None:
                field.register_time = extract_time(line)

        elif label == "HEADER" and field.vat_id is None:
            field.vat_id = extract_vat_id(line)

        elif label == "PAYMENT" and field.payment_method is None:
            field.payment_method = extract_payment_method(line)

        elif label == "DISCOUNT":
            discount_amount = extract_amount(line)
            if discount_amount is not None:
                field.discounts.append(discount_amount)

        elif label == "DEPOSIT":
            deposit_amount = extract_amount(line)
            if deposit_amount is not None:
                field.deposits.append(deposit_amount)

        elif label == "ITEM": 
            field.items.append(extract_item(line))

        elif label == "TAX":
            vat_row = extract_vat_row(line)
            if vat_row is not None:
                matching_vat_rows = [existing_row for existing_row in field.vat if existing_row.rate == vat_row.rate]
                if matching_vat_rows:
                    for vat_slot in ("net", "tax", "gross"):
                        if getattr(matching_vat_rows[0], vat_slot) is None:
                            setattr(matching_vat_rows[0], vat_slot, getattr(vat_row, vat_slot))
                else:
                    field.vat.append(vat_row)
            else:
                vat_slot = find_vat_slot(line)
                line_amount = extract_amount(line)
                if vat_slot is not None and line_amount is not None:
                    rateless_vat_values.append((vat_slot, line_amount))

    if field.total is None:
        field.total = find_split_total(lines)

    if len(field.vat) == 1:
        for vat_slot, line_amount in rateless_vat_values:
            if getattr(field.vat[0], vat_slot) is None:
                setattr(field.vat[0], vat_slot, line_amount)

    return field