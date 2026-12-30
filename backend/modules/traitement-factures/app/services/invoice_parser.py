
import re
import unicodedata
from datetime import datetime
from decimal import Decimal, InvalidOperation


# ============================================================
# 1. NORMALISATION DU TEXTE
# ============================================================

def _normalize_spaces(text: str) -> str:
    text = str(text or "")
    text = text.replace("\u00a0", " ").replace("\u202f", " ")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return text


def _normalize_label(text: str) -> str:
    text = _normalize_spaces(text)
    text = unicodedata.normalize("NFKD", text)
    text = "".join(
        char for char in text
        if not unicodedata.combining(char)
    )
    return text.lower()


def _get_lines(text: str) -> list[str]:
    return [
        line.strip()
        for line in _normalize_spaces(text).splitlines()
        if line.strip()
    ]


def _split_table_lines(text: str) -> list[str]:
    result = []

    for line in _get_lines(text):
        if "|" in line:
            result.extend(
                part.strip()
                for part in line.split("|")
                if part.strip()
            )
        else:
            result.append(line)

    return result

def _clean_value(value: str | None) -> str | None:
    if not value:
        return None

    value = _normalize_spaces(value)
    value = re.sub(r"\s+", " ", value).strip()
    value = value.strip(" :#-|–—")

    return value or None


# ============================================================
# 2. EXTRACTION ET CONVERSION DES MONTANTS
# ============================================================

_AMOUNT_PATTERN = (
    r"(?<!\w)"
    r"[+-]?"
    r"(?:\d{1,3}(?:[ \u00a0\u202f]\d{3})+|\d+)"
    r"(?:[,.]\d{1,4})?"
    r"(?!\w)"
)


def _parse_amount(value: str | None) -> Decimal | None:
    if not value:
        return None

    value = _normalize_spaces(value)
    value = value.strip()

    value = re.sub(
        r"(?i)\s*(MAD|DH|DHS|EUR|EURO|€|USD|TND|DZD)\s*$",
        "",
        value,
    )

    value = re.sub(r"[^\d,.\-+ ]", "", value)
    value = value.replace(" ", "")

    if not value:
        return None

    if "," in value and "." in value:
        # Le dernier séparateur est le séparateur décimal.
        if value.rfind(",") > value.rfind("."):
            value = value.replace(".", "")
            value = value.replace(",", ".")
        else:
            value = value.replace(",", "")

    elif "," in value:
        parts = value.split(",")

        if len(parts) == 2 and len(parts[1]) <= 2:
            value = value.replace(",", ".")
        else:
            value = value.replace(",", "")

    elif "." in value:
        parts = value.split(".")

        if len(parts) > 2:
            decimal_part = parts[-1]
            value = "".join(parts[:-1])

            if len(decimal_part) <= 2:
                value += "." + decimal_part
            else:
                value += decimal_part

        elif len(parts) == 2 and len(parts[1]) == 3:
            value = "".join(parts)

    try:
        return Decimal(value).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        return None


def _find_amounts(text: str) -> list[Decimal]:
    results = []

    for match in re.finditer(_AMOUNT_PATTERN, text):
        amount = _parse_amount(match.group(0))

        if amount is not None:
            results.append(amount)

    return results


def _extract_amount_after_labels(
    text: str,
    patterns: list[str],
) -> str | None:
    """
    Cherche un montant après un libellé comptable.
    La recherche accepte les espaces et les retours à la ligne.
    """

    normalized = _normalize_label(text)
    normalized = re.sub(r"\s+", " ", normalized)

    for label_pattern in patterns:
        pattern = (
            r"(?:" + label_pattern + r")"
            r"\s*[:#\-]?\s*"
            r"(?:\(?\s*(?:mad|dhs?|eur|euro|usd|€)\s*\)?\s*)?"
            r"(" + _AMOUNT_PATTERN + r")"
        )

        match = re.search(
            pattern,
            normalized,
            flags=re.IGNORECASE,
        )

        if match:
            return match.group(1)

    return None


# ============================================================
# 3. EXTRACTION DES DATES
# ============================================================

_MONTHS = {
    "janvier": 1,
    "january": 1,
    "jan": 1,
    "fevrier": 2,
    "february": 2,
    "feb": 2,
    "mars": 3,
    "march": 3,
    "mar": 3,
    "avril": 4,
    "april": 4,
    "avr": 4,
    "mai": 5,
    "may": 5,
    "juin": 6,
    "june": 6,
    "juil": 7,
    "juillet": 7,
    "july": 7,
    "aout": 8,
    "august": 8,
    "septembre": 9,
    "september": 9,
    "sep": 9,
    "octobre": 10,
    "october": 10,
    "novembre": 11,
    "november": 11,
    "decembre": 12,
    "december": 12,
}


_DATE_PATTERN = (
    r"\b("
    r"\d{1,2}[/-]\d{1,2}[/-]\d{2,4}"
    r"|"
    r"\d{4}[/-]\d{1,2}[/-]\d{1,2}"
    r"|"
    r"\d{1,2}\s+"
    r"(?:janvier|january|jan|fevrier|february|feb|mars|march|mar|"
    r"avril|april|avr|mai|may|juin|june|juillet|juil|july|"
    r"aout|august|septembre|september|sep|octobre|october|"
    r"novembre|november|decembre|december)"
    r"\s+\d{4}"
    r")\b"
)


def _parse_date(value: str | None) -> str | None:
    if not value:
        return None

    value = _normalize_label(value).strip()
    value = value.replace(".", "/")

    formats = (
        "%d/%m/%Y",
        "%d-%m-%Y",
        "%d/%m/%y",
        "%Y/%m/%d",
        "%Y-%m-%d",
    )

    for fmt in formats:
        try:
            return datetime.strptime(value, fmt).strftime("%Y-%m-%d")
        except ValueError:
            pass

    match = re.fullmatch(
        r"(\d{1,2})\s+([a-z]+)\s+(\d{4})",
        value,
    )

    if match:
        day = int(match.group(1))
        month_name = match.group(2)
        year = int(match.group(3))
        month = _MONTHS.get(month_name)

        if month:
            try:
                return datetime(year, month, day).strftime("%Y-%m-%d")
            except ValueError:
                return None

    return None


def _extract_date_from_text(text: str) -> str | None:
    lines = _get_lines(text)

    # Priorité 1 : date explicitement indiquée comme date d'émission.
    emission_labels = (
        "date d'emission",
        "date emission",
        "date of issue",
        "issue date",
        "issued on",
        "date issued",
        "date de creation",
    )

    for line in lines:
        normalized = _normalize_label(line)

        for label in emission_labels:
            match = re.search(
                re.escape(label) + r"\s*[:\-]?\s*",
                normalized,
            )

            if match:
                date_match = re.search(
                    _DATE_PATTERN,
                    normalized[match.end():],
                    flags=re.IGNORECASE,
                )

                if date_match:
                    return date_match.group(1)

    # Priorité 2 : date de facture.
    invoice_labels = (
        "date de facture",
        "date facture",
        "invoice date",
        "billing date",
        "date of invoice",
    )

    for line in lines:
        normalized = _normalize_label(line)

        for label in invoice_labels:
            match = re.search(
                re.escape(label) + r"\s*[:\-]?\s*",
                normalized,
            )

            if match:
                date_match = re.search(
                    _DATE_PATTERN,
                    normalized[match.end():],
                    flags=re.IGNORECASE,
                )

                if date_match:
                    return date_match.group(1)

    # Priorité 3 : libellé Date : explicite.
    # Important : ne pas prendre la date de début de consommation
    # lorsqu'une période figure avant "Date :".
    for line in lines:
        normalized = _normalize_label(line)

        for match in re.finditer(
            r"\bdate\s*:\s*",
            normalized,
        ):
            date_match = re.search(
                _DATE_PATTERN,
                normalized[match.end():],
                flags=re.IGNORECASE,
            )

            if date_match:
                return date_match.group(1)

    # Dernier recours : première date trouvée.
    for line in lines:
        match = re.search(
            _DATE_PATTERN,
            _normalize_label(line),
            flags=re.IGNORECASE,
        )

        if match:
            return match.group(1)

    return None


# ============================================================
# 4. EXTRACTION DU FOURNISSEUR
# ============================================================

SELLER_HEADERS = (
    r"^\s*vendeur\b",
    r"^\s*fournisseur\b",
    r"^\s*supplier\b",
    r"^\s*vendor\b",
    r"^\s*seller\b",
    r"^\s*emetteur\b",
    r"^\s*issuer\b",
    r"^\s*sold\s+by\b",
    r"^\s*from\b",
    r"^\s*cabinet\s+prestataire\b",
    r"^\s*prestataire\b",
    r"^\s*exportateur\b",
    r"^\s*exporter\b",
)

BUYER_HEADERS = (
    r"^\s*client\b",
    r"^\s*acheteur\b",
    r"^\s*acquereur\b",
    r"^\s*customer\b",
    r"^\s*buyer\b",
    r"^\s*bill\s+to\b",
    r"^\s*facture\s+a\b",
    r"^\s*destinataire\b",
    r"^\s*beneficiaire\b",
)


def _is_header(
    line: str,
    patterns: tuple[str, ...],
) -> bool:
    normalized = _normalize_label(line)

    return any(
        re.search(pattern, normalized, flags=re.IGNORECASE)
        for pattern in patterns
    )


def _is_company_metadata(line: str) -> bool:
    normalized = _normalize_label(line)

    metadata_patterns = (
        r"\bice\b",
        r"\bidentifiant fiscal\b",
        r"\bidentification fiscale\b",
        r"\bregistre de commerce\b",
        r"\bregistre commercial\b",
        r"\brc\b",
        r"\bpatente\b",
        r"\btelephone\b",
        r"\btel\b",
        r"\bfax\b",
        r"\bemail\b",
        r"\be-mail\b",
        r"\bwww\.",
        r"\bhttps?://",
        r"\bcapital social\b",
        r"\bcnss\b",
    )

    return any(
        re.search(pattern, normalized)
        for pattern in metadata_patterns
    )


def _extract_supplier_from_section(
    lines: list[str],
) -> str | None:
    for index, line in enumerate(lines):
        if not _is_header(line, SELLER_HEADERS):
            continue

        collected = []

        for candidate in lines[index + 1:index + 9]:
            normalized = _normalize_label(candidate)

            if _is_header(candidate, BUYER_HEADERS):
                break

            if _is_header(candidate, SELLER_HEADERS):
                break

            if _is_company_metadata(candidate):
                break

            if re.match(
                r"^(ice|if|rc|tva|vat|total|date|facture|invoice)\b",
                normalized,
            ):
                break

            if re.search(
                r"\b(route|rue|avenue|boulevard|street|road|address)\b",
                normalized,
            ):
                break

            if re.search(
                r"\b(tanger|casablanca|rabat|larache|maroc|morocco)\b",
                normalized,
            ) and re.search(r"\d", candidate):
                break

            if re.fullmatch(r"[\d\s./-]+", candidate):
                break

            # Ignorer les intitulés génériques seuls.
            if normalized in {
                "vendeur",
                "fournisseur",
                "supplier",
                "vendor",
                "seller",
                "issuer",
                "exportateur",
                "exporter",
            }:
                continue

            collected.append(candidate)

        if collected:
            supplier = _clean_value(" ".join(collected))

            if supplier:
                return supplier[:255]

    return None


def _extract_labeled_value(
    text: str,
    labels: list[str],
) -> str | None:
    for line in _get_lines(text):
        normalized = _normalize_label(line)

        for label in labels:
            match = re.match(
                r"^\s*" + label + r"\s*[:#\-]\s*(.+)$",
                normalized,
                flags=re.IGNORECASE,
            )

            if match:
                value = _clean_value(line[match.start(1):])

                if value and not _is_company_metadata(value):
                    return value[:255]

    return None


def _extract_first_payment_supplier(text: str) -> str | None:
    normalized = _normalize_label(text)

    patterns = (
        r"paiement\s+a\s+l[' ]ordre\s+de\s+([^\n]+)",
        r"payment\s+to\s+([^\n]+)",
    )

    for pattern in patterns:
        match = re.search(pattern, normalized, flags=re.IGNORECASE)

        if match:
            return _clean_value(match.group(1))

    return None


def _extract_supplier(
    text: str,
    lines: list[str],
) -> str | None:

    # Priorité 1 : fournisseur explicitement indiqué.
    supplier = _extract_labeled_value(
        text,
        [
            r"fournisseur",
            r"nom\s+du\s+fournisseur",
            r"nom\s+fournisseur",
            r"societe",
            r"raison\s+sociale",
            r"supplier",
            r"vendor",
            r"vendeur",
            r"seller",
            r"emetteur",
        ],
    )

    if supplier:
        return supplier

    # Priorité 2 : section vendeur / fournisseur.
    supplier = _extract_supplier_from_section(lines)

    if supplier:
        return supplier

    # Priorité 3 : entreprise identifiée par sa forme juridique.
    legal_forms = (
        r"\bSARL\b",
        r"\bSA\b",
        r"\bSASU?\b",
        r"\bLLC\b",
        r"\bLTD\b",
        r"\bINC\b",
        r"\bCORP\b",
        r"\bGMBH\b",
        r"\bBV\b",
        r"\bPLC\b",
        r"\bS\.P\.A\b",
    )

    for line in lines:
        candidate = _clean_value(line)

        if not candidate or _is_company_metadata(candidate):
            continue

        if any(
            re.search(pattern, candidate, flags=re.IGNORECASE)
            for pattern in legal_forms
        ):
            return candidate[:255]

    # Priorité 4 : bénéficiaire du paiement.
    supplier = _extract_first_payment_supplier(text)

    if supplier:
        return supplier[:255]

    return None

# ============================================================
# 5. NUMERO DE FACTURE
# ============================================================


def _valid_invoice_number(value: str | None) -> str | None:
    if not value:
        return None

    value = _normalize_spaces(value).strip()

    # Supprimer les informations qui suivent le numéro.
    value = re.split(
        r"(?i)(?:date|date\s+de\s+facture|invoice\s+date|"
        r"fournisseur|client|montant|total)\s*[:=]?",
        value,
        maxsplit=1,
    )[0]

    value = value.split("|")[0].split(";")[0].strip()
    value = value.strip(" :#-|–—")

    # Garder uniquement le numéro, sans texte adjacent.
    match = re.match(
        r"^([A-Z0-9][A-Z0-9/_\-.]{1,99})",
        value,
        flags=re.IGNORECASE,
    )

    if not match:
        return None

    number = match.group(1)

    if not re.search(r"\d", number):
        return None

    return number



def _extract_invoice_number(text: str) -> str | None:
    lines = _get_lines(text)

    patterns = [
        r"\bnumero\s+facture\s*[:#\-]?\s*"
        r"([A-Z0-9][A-Z0-9/_\-.]{1,99})",

        r"\bfacture(?:\s+de\s+[a-z]+){0,6}"
        r"\s+n\s*[°ºo]?\s*[:#\-]?\s*"
        r"([A-Z0-9][A-Z0-9/_\-.]{1,99})",

        r"\b(?:numero|no\.?)\s+de\s+facture"
        r"\s*[:#\-]?\s*"
        r"([A-Z0-9][A-Z0-9/_\-.]{1,99})",

        r"\binvoice\s*(?:number|no\.?|#)"
        r"\s*[:#\-]?\s*"
        r"([A-Z0-9][A-Z0-9/_\-.]{1,99})",

        r"\bn\s*[°ºo]?\s*(?:de\s*)?facture"
        r"\s*[:#\-]?\s*"
        r"([A-Z0-9][A-Z0-9/_\-.]{1,99})",

        r"\bn\s*[°ºo]?\s*piece"
        r"\s*[:#\-]?\s*"
        r"([A-Z0-9][A-Z0-9/_\-.]{1,99})",
    ]

    for pattern in patterns:
        match = re.search(
            pattern,
            text,
            flags=re.IGNORECASE,
        )

        if match:
            value = _valid_invoice_number(match.group(1))

            if value:
                return value

    for index, line in enumerate(lines):
        match = re.search(
            r"(?:^|\s)n\s*[°ºo]?\s*[:#\-]?\s*"
            r"([A-Z0-9][A-Z0-9/_\-.]{1,99})",
            line,
            flags=re.IGNORECASE,
        )

        if match:
            value = _valid_invoice_number(match.group(1))

            if value:
                return value

        normalized = _normalize_label(line)

        if re.search(
            r"\bfacture\b.*\bn\s*[°ºo]?\s*$",
            normalized,
        ):
            if index + 1 < len(lines):
                value = _valid_invoice_number(lines[index + 1])

                if value:
                    return value

    for index, line in enumerate(lines[:-1]):
        normalized = _normalize_label(line)

        if re.fullmatch(r"n\s*[°ºo]?\s*[:#\-]?", normalized):
            value = _valid_invoice_number(lines[index + 1])

            if value:
                return value

    return None


# ============================================================
# 6. EXTRACTION DES MONTANTS COMPTABLES
# ============================================================

def _extract_ht(text: str) -> Decimal | None:
    patterns = [
        r"total\s+honoraires\s+ht",
        r"honoraires\s+ht",
        r"prix\s+de\s+vente\s+hors\s+taxes\s*\(?\s*ht\s*\)?",
        r"prix\s+hors\s+taxes\s*\(?\s*ht\s*\)?",
        r"total\s+hors\s+taxes\s*\(?\s*ht\s*\)?",
        r"total\s+hors\s+taxes",
        r"montant\s+hors\s+taxes",
        r"subtotal\s+before\s+tax",
        r"amount\s+before\s+tax",
        r"total\s+marchandises(?:\s*\([^)]*\))?",
        r"total\s+ht",
        r"montant\s+ht",
        r"subtotal(?:\s+ht)?",
        r"net\s+amount\s+before\s+tax",
    ]

    value = _extract_amount_after_labels(text, patterns)

    return _parse_amount(value)



def _extract_vat(text: str) -> Decimal | None:
    lines = _get_lines(text)
    vat_values = []

    for index, line in enumerate(lines):
        normalized = _normalize_label(line)

        if not re.search(r"\b(tva|vat|gst|hst)\b", normalized):
            continue

        # Une ligne contenant uniquement un taux ne constitue
        # jamais un montant de TVA.
        if re.fullmatch(
            r"\s*(?:tva|vat|gst|hst)\s*[:\-]?\s*"
            r"\d+(?:[,.]\d+)?\s*%\s*",
            normalized,
        ):
            continue

        # Ignorer explicitement les taux de TVA.
        without_rates = re.sub(
            r"\d+(?:[,.]\d+)?\s*%",
            " ",
            normalized,
        )

        amounts = _find_amounts(without_rates)

        if amounts:
            vat_values.append(amounts[-1])
            continue

        # Chercher le montant sur la ligne suivante uniquement
        # si elle ne contient pas un taux isolé.
        if index + 1 < len(lines):
            next_line = _normalize_label(lines[index + 1])

            if re.fullmatch(
                r"\s*\d+(?:[,.]\d+)?\s*%\s*",
                next_line,
            ):
                continue

            if re.search(r"\b(tva|vat|gst|hst)\b", next_line):
                continue

            next_amounts = _find_amounts(next_line)

            if next_amounts:
                vat_values.append(next_amounts[-1])

    if vat_values:
        return sum(
            vat_values,
            Decimal("0.00"),
        ).quantize(Decimal("0.01"))

    return _parse_amount(
        _extract_amount_after_labels(
            text,
            [
                r"total\s+tax(?:es)?",
                r"tax\s+amount",
                r"sales\s+tax",
                r"value\s+added\s+tax",
            ],
        )
    )



def _extract_ttc(text: str) -> Decimal | None:
    """
    Recherche prioritaire du montant TTC ou net à payer.
    Accepte les libellés suivis d'une devise, d'un texte
    complémentaire ou d'un montant placé sur la ligne suivante.
    """

    lines = _get_lines(text)

    explicit_patterns = (
        r"net\s+a\s+payer\s*(?:ttc)?",
        r"net\s+payable\s*(?:ttc)?",
        r"net\s+paye\s*(?:ttc)?",
        r"net\s+paid\s*(?:ttc)?",
        r"total\s+ttc(?:\s+paye)?",
        r"montant\s+ttc",
        r"total\s+toutes\s+taxes\s+comprises",
        r"total\s+including\s+tax(?:es)?",
        r"amount\s+including\s+tax(?:es)?",
        r"gross\s+total",
        r"total\s+with\s+tax(?:es)?",
    )

    # Chercher le montant sur la même ligne ou juste après le libellé.
    for index, line in enumerate(lines):
        normalized = _normalize_label(line)

        for label_pattern in explicit_patterns:
            match = re.search(
                label_pattern,
                normalized,
                flags=re.IGNORECASE,
            )

            if not match:
                continue

            remainder = normalized[match.end():]

            # Éviter les chiffres qui font partie d'un taux.
            amounts = _find_amounts(remainder)

            if amounts:
                return amounts[-1]

            # Cas où le montant est placé sur la ligne suivante.
            for next_line in lines[index + 1:index + 3]:
                next_amounts = _find_amounts(next_line)

                if next_amounts:
                    return next_amounts[0]

    normalized_text = _normalize_label(text)

    has_balance = bool(
        re.search(
            r"\b(solde\s+restant|reste\s+a\s+payer|balance\s+due|"
            r"remaining\s+balance|outstanding\s+balance)\b",
            normalized_text,
        )
    )

    # Net à payer sans solde restant distinct.
    if not has_balance:
        for index, line in enumerate(lines):
            normalized = _normalize_label(line)

            if re.search(
                r"\b(net\s+a\s+payer|amount\s+due|total\s+due|"
                r"invoice\s+total|order\s+total)\b",
                normalized,
            ):
                amounts = _find_amounts(normalized)

                if amounts:
                    return amounts[-1]

                for next_line in lines[index + 1:index + 3]:
                    next_amounts = _find_amounts(next_line)

                    if next_amounts:
                        return next_amounts[0]

    # Derniers recours explicites.
    for index, line in enumerate(lines):
        normalized = _normalize_label(line)

        if re.search(
            r"\b(grand\s+total|total\s+general)\b",
            normalized,
        ):
            amounts = _find_amounts(normalized)

            if amounts:
                return amounts[-1]

            for next_line in lines[index + 1:index + 3]:
                next_amounts = _find_amounts(next_line)

                if next_amounts:
                    return next_amounts[0]

    return None


# ============================================================
# 7. FONCTION PRINCIPALE
# ============================================================


def _extract_cell_rows(text: str) -> list[dict]:
    """Reconstruit les lignes Excel à partir des cellules A1=..., B1=..."""
    rows = {}

    for line in _get_lines(text):
        if not re.search(r"[A-Z]{1,3}\d+\s*=", line, re.IGNORECASE):
            continue

        for part in line.split("|"):
            match = re.match(
                r"\s*([A-Z]{1,3})(\d+)\s*=\s*(.*)",
                part.strip(),
                re.IGNORECASE,
            )

            if not match:
                continue

            column = match.group(1).upper()
            row_number = int(match.group(2))
            value = match.group(3).strip()

            value = re.sub(
                r"\s*\[FORMULE=.*$",
                "",
                value,
                flags=re.IGNORECASE,
            )

            if "VALEUR_CALCULEE_ABSENTE" in value:
                value = ""

            rows.setdefault(row_number, {})[column] = value

    return [rows[number] for number in sorted(rows)]


def _header_key(value: str) -> str:
    return re.sub(
        r"[^a-z0-9]",
        "",
        _normalize_label(value),
    )


def _find_column(header: dict, names: tuple[str, ...]):
    for column, value in header.items():
        key = _header_key(value)

        if any(name in key for name in names):
            return column

    return None


def _extract_tabular_invoice(text: str) -> dict | None:
    """
    Extrait la première facture identifiable d'un CSV ou d'un
    journal Excel, sans modifier l'architecture un document/une facture.
    """

    # 1. CSV ou tableau texte séparé par |
    for line in _get_lines(text):
        parts = [part.strip() for part in line.split("|")]

        if len(parts) < 8:
            continue

        normalized = [_header_key(part) for part in parts]

        if not any("numerofacture" in value for value in normalized):
            continue

        header = normalized

        def get_value(row, names):
            for index, name in enumerate(header):
                if any(alias in name for alias in names):
                    return row[index] if index < len(row) else None
            return None

        lines = _get_lines(text)
        try:
            header_index = lines.index(line)
        except ValueError:
            continue

        for data_line in lines[header_index + 1:]:
            row = [part.strip() for part in data_line.split("|")]

            if len(row) < 8:
                continue

            number = get_value(row, ("numerofacture", "facturenumero"))
            supplier = get_value(row, ("tiers", "fournisseur", "client"))
            date_value = get_value(row, ("date",))
            ht_value = get_value(row, ("montantht",))
            vat_value = get_value(row, ("montanttva",))
            ttc_value = get_value(row, ("montantttc",))

            invoice_number = _valid_invoice_number(number)

            if not invoice_number:
                continue

            return {
                "supplier_name": _clean_value(supplier),
                "invoice_number": invoice_number,
                "invoice_date": _parse_date(date_value),
                "total_ht": _parse_amount(ht_value),
                "vat_amount": _parse_amount(vat_value),
                "total_ttc": _parse_amount(ttc_value),
            }

    # 2. Excel : lignes contenant des cellules A1=..., B1=...
    excel_rows = _extract_cell_rows(text)

    for index, header in enumerate(excel_rows):
        values = list(header.values())
        normalized = [_header_key(value) for value in values]

        has_number = any(
            "numerofacture" in value or value in ("nfacture", "facture")
            for value in normalized
        )

        has_supplier = any(
            value in ("fournisseur", "client", "tiers")
            for value in normalized
        )

        if not (has_number and has_supplier):
            continue

        number_col = _find_column(
            header,
            ("numerofacture", "facturenumero"),
        )
        supplier_col = _find_column(
            header,
            ("fournisseur", "client", "tiers"),
        )
        date_col = _find_column(header, ("date",))
        ht_col = _find_column(header, ("montantht", "totalht"))
        vat_col = _find_column(header, ("montanttva", "tva", "vatamount"))
        ttc_col = _find_column(header, ("montantttc", "totalttc"))

        for row in excel_rows[index + 1:]:
            number = row.get(number_col) if number_col else None
            invoice_number = _valid_invoice_number(number)

            if not invoice_number:
                continue

            return {
                "supplier_name": _clean_value(
                    row.get(supplier_col) if supplier_col else None
                ),
                "invoice_number": invoice_number,
                "invoice_date": _parse_date(
                    row.get(date_col) if date_col else None
                ),
                "total_ht": _parse_amount(
                    row.get(ht_col) if ht_col else None
                ),
                "vat_amount": _parse_amount(
                    row.get(vat_col) if vat_col else None
                ),
                "total_ttc": _parse_amount(
                    row.get(ttc_col) if ttc_col else None
                ),
            }

    return None


def _extract_excel_invoice(text: str) -> dict | None:
    """
    Extraction d'une facture Excel individuelle.
    Calcule les totaux lorsque les cellules contiennent des formules
    sans valeurs calculées enregistrées.
    """

    rows = _extract_cell_rows(text)

    if not rows:
        return None

    supplier = None

    # Le fournisseur est recherché dans la section FOURNISSEUR,
    # et non dans la section ACHETEUR.
    for index, row in enumerate(rows):
        row_text = " ".join(row.values())
        normalized = _normalize_label(row_text)

        if "fournisseur" in normalized:
            for next_row in rows[index + 1:index + 3]:
                candidate = next_row.get("A") or next_row.get("B")

                if candidate and not _is_company_metadata(candidate):
                    supplier = _clean_value(candidate)
                    break

            if supplier:
                break

    # Numéro et date : les fonctions existantes restent prioritaires.
    invoice_number = _extract_invoice_number(text)
    invoice_date = _parse_date(_extract_date_from_text(text))

    # Identifier le tableau des articles.
    for index, header in enumerate(rows):
        header_values = {
            column: _header_key(value)
            for column, value in header.items()
        }

        qty_col = next(
            (
                col for col, value in header_values.items()
                if value in ("qte", "quantite", "quantity")
            ),
            None,
        )

        unit_col = next(
            (
                col for col, value in header_values.items()
                if "puht" in value or "prixunitaireht" in value
            ),
            None,
        )

        vat_col = next(
            (
                col for col, value in header_values.items()
                if value in ("tva", "tauxtva", "vat")
            ),
            None,
        )

        if not qty_col or not unit_col:
            continue

        total_ht = Decimal("0.00")
        found_items = False
        vat_rate = None

        for row in rows[index + 1:]:
            quantity = _parse_amount(row.get(qty_col))
            unit_price = _parse_amount(row.get(unit_col))

            if quantity is None or unit_price is None:
                continue

            total_ht += quantity * unit_price
            found_items = True

            if vat_col and vat_rate is None:
                rate_text = row.get(vat_col, "")
                rate_match = re.search(
                    r"(\d+(?:[,.]\d+)?)\s*%?",
                    rate_text,
                )

                if rate_match:
                    vat_rate = Decimal(
                        rate_match.group(1).replace(",", ".")
                    )

                    if "%" not in rate_text and vat_rate <= 1:
                        vat_rate *= 100

        if found_items:
            total_ht = total_ht.quantize(Decimal("0.01"))

            # Le taux est utilisé uniquement pour calculer la TVA
            # si aucun montant de TVA explicite n'a été trouvé.
            vat_amount = _extract_vat(text)

            if vat_amount is None and vat_rate is not None:
                vat_amount = (
                    total_ht * vat_rate / Decimal("100")
                ).quantize(Decimal("0.01"))

            total_ttc = _extract_ttc(text)

            if total_ttc is None and vat_amount is not None:
                total_ttc = total_ht + vat_amount

            return {
                "supplier_name": supplier or _extract_supplier(
                    text, _split_table_lines(text)
                ),
                "invoice_number": invoice_number,
                "invoice_date": invoice_date,
                "total_ht": total_ht,
                "vat_amount": vat_amount,
                "total_ttc": total_ttc,
            }

    return None


def _extract_pipe_invoice(text: str) -> dict | None:
    """Compatibilité avec l'ancien nom de fonction."""
    return _extract_tabular_invoice(text)


def extract_invoice_fields(text: str) -> dict:
    """
    Extraction des champs principaux des factures.
    Prend en charge les documents textuels, CSV et Excel.
    """

    text = _normalize_spaces(text or "")
    lines = _split_table_lines(text)

    # Priorité 1 : journaux CSV et Excel.
    fields = _extract_tabular_invoice(text)

    # Priorité 2 : facture Excel individuelle.
    if fields is None and re.search(
        r"[A-Z]{1,3}\d+\s*=",
        text,
        re.IGNORECASE,
    ):
        fields = _extract_excel_invoice(text)

    # Priorité 3 : factures PDF, images et texte classique.
    if fields is None:
        fields = {
            "supplier_name": _extract_supplier(text, lines),
            "invoice_number": _extract_invoice_number(text),
            "invoice_date": _parse_date(
                _extract_date_from_text(text)
            ),
            "total_ht": _extract_ht(text),
            "vat_amount": _extract_vat(text),
            "total_ttc": _extract_ttc(text),
        }

    confidence_score = 0

    if fields["supplier_name"]:
        confidence_score += 20

    if fields["invoice_number"]:
        confidence_score += 20

    if fields["invoice_date"]:
        confidence_score += 15

    if fields["total_ht"] is not None:
        confidence_score += 15

    if fields["vat_amount"] is not None:
        confidence_score += 15

    if fields["total_ttc"] is not None:
        confidence_score += 15

    return {
        **fields,
        "confidence_score": confidence_score,
    }

    