import re 
from decimal import Decimal

valid_labels = (
    "MERCHANT",
    "HEADER",
    "META",
    "ITEM",
    "ITEM_INFO",
    "DISCOUNT",
    "DEPOSIT",
    "SUBTOTAL",
    "TOTAL",
    "TAX",
    "PAYMENT",
    "CHANGE",
    "OTHER",
)


def extract_amount(line: str) -> Decimal | None:

    amount_pattern = r"(-?)(?<![\d.,])(\d+[.,]\d{2})(-?)(?![.,]?\d)"
    amount_matches = re.findall(amount_pattern, line)
    if not amount_matches:
        return None
    
    leading_minus, number_text, trailing_minus = amount_matches[-1]
    amount = Decimal(number_text.replace(",", "."))
    if leading_minus or trailing_minus:
        return -amount
    return amount




def find_num_amounts(line):
    amount_pattern = r"(-?)(?<![\d.,])(\d+[.,]\d{2})(-?)(?![.,]?\d)"
    amount_matches = re.findall(amount_pattern, line)
    return len(amount_matches)


keywords_for_total = ("summe","gesamt","total","zu zahlen","endbetrag")
keywords_for_subtotal = ("zwischensumme",)
keywords_for_tax = ("mwst", "ust", "steuer", "netto", "brutto")
keywords_for_payment = ("karte", "bankomat", "maestro", "visa", "mastercard", "debit", "kontaktlos", "gegeben", "eft", "betrag", "trinkgeld", "zahlweg")
keywords_for_change = ("restgeld","rückgeld", "retour", "wechselgeld", "zurück")
keywords_for_savings = ("ersparnis", "gespart")
keywords_for_deposit = ("pfand", "leer", "einweg", "mehrweg")
keywords_for_discount = ("rabatt", "aktion", "preiskorrektur", "gutschein", "nachlass")
keywords_for_meta = ("rechnung", "re-nr", "kopie", "kassier", "bediener", "bedienung", "bediente",
                     "kassa", "kassenident", "kassen-id", "zertifikat", "sequenz", "transaktion", "tisch")
keywords_for_thanks = ("dank",)
card_slip_start_keywords = ("kundenbeleg",)
card_slip_end_keywords = ("verarbeitung ok", "genehmigt")

date_pattern = r"\b\d{1,2}([./-])\d{1,2}\1\d{2}(?:\d{2})?\b"
time_pattern = r"\b\d{1,2}:\d{2}(?::\d{2})?\b"
header_patterns = (
    r"\batu\s?\d{8}\b",
    r"\b(?:tel|telefon|fax)\b",
    r"\b\d{4}\s+[a-zäöüß]",
    r"(?:straße|strasse|str\.|gasse|platz|allee)",
)
whole_word_payment_pattern = r"\bbar\b"
whole_word_meta_pattern = r"\b(?:bon|datum)\b"
unit_line_pattern = r"(?:\d|kg)\s*[x×]\s*\d|/kg"

def label_receipt_lines(ocr_lines: list[str]) -> list[str]:
    
    labels = []
    total_found = False
    amount_seen = False
    merchant_found = False
    in_card_slip = False

    for line in ocr_lines:

        line_lowered = line.lower()
        extracted_amount = extract_amount(line)

        if in_card_slip:
            if any(tax_keyword in line_lowered for tax_keyword in keywords_for_tax):
                in_card_slip = False
            else:
                labels.append("PAYMENT")
                if any(end_keyword in line_lowered for end_keyword in card_slip_end_keywords):
                    in_card_slip = False
                continue

        if total_found and any(start_keyword in line_lowered for start_keyword in card_slip_start_keywords):
            labels.append("PAYMENT")
            in_card_slip = True
            continue

        if extracted_amount is not None:

            amount_seen = True

            if any(subtotal_keyword in line_lowered for subtotal_keyword in keywords_for_subtotal):
                labels.append("SUBTOTAL")

            elif any(total_keyword in line_lowered for total_keyword in keywords_for_total) and not total_found:
               labels.append("TOTAL")
               total_found = True

            elif total_found and any(saving_keyword in line_lowered for saving_keyword in keywords_for_savings) :
                labels.append("OTHER")

            elif not total_found and re.search(unit_line_pattern, line_lowered) and find_num_amounts(line_lowered) == 1:
                labels.append("ITEM_INFO")

            elif total_found and any(change_keyword in line_lowered for change_keyword in keywords_for_change):
                labels.append("CHANGE")

            elif total_found and (any(payment_keyword in line_lowered for payment_keyword in keywords_for_payment) or
                                   re.search(whole_word_payment_pattern, line_lowered)):
                labels.append("PAYMENT")

            elif total_found and (any(tax_keyword in line_lowered for tax_keyword in keywords_for_tax) or find_num_amounts(line_lowered) >= 2):
                labels.append("TAX")

            elif not total_found and any(savings_keyword in line_lowered for savings_keyword in keywords_for_savings):
                labels.append("ITEM_INFO")

            elif not total_found and any(deposit_keyword in line_lowered for deposit_keyword in keywords_for_deposit):
                labels.append("DEPOSIT")

            elif not total_found and (
                any(discount_keyword in line_lowered for discount_keyword in keywords_for_discount)
                or extracted_amount < 0
            ):
                labels.append("DISCOUNT")

            elif not total_found:
                labels.append("ITEM")

            else:
                labels.append("PAYMENT")

        elif total_found and any(tax_keyword in line_lowered for tax_keyword in keywords_for_tax):
            labels.append("TAX")

        elif re.search(date_pattern, line_lowered) or re.search(time_pattern, line_lowered):
            labels.append("META")

        elif any(meta_keyword in line_lowered for meta_keyword in keywords_for_meta) or re.search(whole_word_meta_pattern, line_lowered):
            labels.append("META")

        elif total_found and (any(payment_keyword in line_lowered for payment_keyword in keywords_for_payment) or
                              re.search(whole_word_payment_pattern, line_lowered)):
            labels.append("PAYMENT")

        elif any(thanks_keyword in line_lowered for thanks_keyword in keywords_for_thanks):
            labels.append("OTHER")

        elif any(re.search(header_pattern, line_lowered) for header_pattern in header_patterns):
            labels.append("HEADER")

        elif not amount_seen and not merchant_found:
            labels.append("MERCHANT")
            merchant_found = True

        elif not amount_seen:
            labels.append("HEADER")

        elif amount_seen and not total_found:
            labels.append("ITEM_INFO")

        else:
            labels.append("OTHER")

        


    return labels





