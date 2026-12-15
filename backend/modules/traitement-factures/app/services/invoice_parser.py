
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation


def _extract_first(patterns: list[str], text: str) -> str | None:
    for pattern in patterns:
        match = re.search(
            pattern,
            text,
            flags=re.IGNORECASE | re.MULTILINE,
        )
        if match:
            return match.group(1).strip()
    return None


def _parse_amount(value: str | None) -> Decimal | None:
    if not value:
        return None

    cleaned = value.replace("\u00a0", "").replace(" ", "")
    cleaned = re.sub(r"[^\d,.\-]", "", cleaned)

    if not cleaned:
        return None

    if "," in cleaned and "." in cleaned:
        if cleaned.rfind(",") > cleaned.rfind("."):
            cleaned = cleaned.replace(".", "").replace(",", ".")
        else:
            cleaned = cleaned.replace(",", "")
    elif "," in cleaned:
        cleaned = cleaned.replace(",", ".")

    try:
        return Decimal(cleaned).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        return None


def _parse_date(value: str | None):
    if not value:
        return None

    value = re.sub(r"\s+", " ", value.strip())

    formats = (
        "%d/%m/%Y",
        "%d-%m-%Y",
        "%d/%m/%y",
        "%d-%m-%y",
        "%Y-%m-%d",
        "%Y %m %d",
    )

    for fmt in formats:
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue

    return None


def extract_invoice_fields(text: str) -> dict:
    if not text:
        text = ""

    # 1. Fournisseur
    supplier = _extract_first([
        r"(?:fournisseur|société|raison sociale|vendeur|émetteur)"
        r"\s*[:\-]\s*([^\n]+)",

        r"(?:supplier|vendor|company|sold\s+by)"
        r"\s*[:\-]\s*([^\n]+)",

        r"paiement\s+à\s+l['’]ordre\s+de\s+([^\n]+)",

        # Nom d'entreprise identifiable, par exemple :
        # Sysco Canada, Inc.
        r"^\s*([A-Z][A-Za-z0-9&.,' -]{2,70}"
        r"(?:Inc\.|Ltd\.|LLC|Corp\.))",
    ], text)

    if supplier:
        supplier = re.sub(r"\s+", " ", supplier).strip()
        supplier = supplier[:255]

    # 2. Numéro de facture
    invoice_number = _extract_first([
        r"\bINVOICE\s*[:#\-]\s*([A-Z0-9/_\-]+)",

        # Exemples : Numero facture : FAC-001
        #            Numéro de facture : FAC-001
        r"(?:num[eé]ro\s*(?:de\s*)?facture)"
        r"\s*[:#\-]?\s*([A-Z0-9/_\-]+)",

        r"(?:facture\s*)n\s*[°ºo]?\s*[:#\-]?\s*"
        r"([A-Z0-9/_\-]+)",

        r"(?:n\s*[°ºo]?\s*(?:de\s*)?facture)"
        r"\s*[:#\-]?\s*([A-Z0-9/_\-]+)",

        r"invoice\s*(?:number|no\.?)\s*[:#\-]?\s*"
        r"([A-Z0-9/_\-]+)",
    ], text)

    # 3. Date
    date_value = _extract_first([
        r"(?:date\s*(?:de\s*)?facture|date\s*d['’]émission|"
        r"invoice\s*date|voice\s*date|date)"
        r"\s*[:\-]\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|"
        r"\d{4}[/-]\d{2}[/-]\d{2})",

        # Exemple de date dans le tableau Sysco : 2023 06 26
        r"\b(20\d{2}\s+\d{2}\s+\d{2})\b",

        # Exemple : Facture n°12345 06/01/25
        r"facture\s*n\s*[°ºo]?\s*[A-Z0-9/_\-]+\s+"
        r"(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})",
    ], text)

    # 4. Total HT
    ht_value = _extract_first([
        r"(?:sous[\s\-]*total(?:\s*ht)?|subtotal(?:\s*before\s*tax)?|"
        r"total\s*ht|montant\s*ht|total\s*hors\s*taxes)"
        r"\s*[:\-]?\s*([0-9][0-9\s\u00a0.,]*)",
    ], text)

    # 5. TVA / taxes
    vat_value = _extract_first([
        r"(?:total\s*tva|montant\s*tva|tva|vat|gst|hst|tax)"
        r"(?:\s*\([^)]*\))?"
        r"\s*[:\-]?\s*([0-9][0-9\s\u00a0.,]*)",
    ], text)

    # 6. Total TTC
    ttc_value = _extract_first([
        r"(?:total\s*ttc|net\s*[àa]\s*payer|montant\s*total|"
        r"total\s*dû|total\s*due|amount\s*due|invoice\s*total)"
        r"\s*[:\-]?\s*([0-9][0-9\s\u00a0.,]*)",

        r"^\s*ORDER\s+TOTAL\s*[:\-]?\s*"
        r"([0-9][0-9\s\u00a0.,]*)",

        r"^\s*TOTAL\s*[:\-]\s*"
        r"([0-9][0-9\s\u00a0.,]*)",
    ], text)

    return {
        "supplier_name": supplier,
        "invoice_number": invoice_number[:100] if invoice_number else None,
        "invoice_date": _parse_date(date_value),
        "total_ht": _parse_amount(ht_value),
        "vat_amount": _parse_amount(vat_value),
        "total_ttc": _parse_amount(ttc_value),
        "confidence_score": None,
    }
