import re
import unicodedata
import xml.etree.ElementTree as ET
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from openpyxl.utils.datetime import from_excel


PAYMENT_FIELDS = (
    "protocolo",
    "data",
    "valor",
    "favorecido",
    "cnpj",
    "centro_custo",
    "forma",
    "conta_destino",
    "via"
)


PAYMENT_METHOD_MAP = {
    "PIX": "PIX",
    "TRANSFERENCIA PIX": "PIX",
    "TED": "TED",
    "TRANSF. TED": "TED",
    "BOL": "BOL",
    "BOL.": "BOL",
    "BOLETO": "BOL",
    "BOLETO BANCARIO": "BOL"
}


def clean_text(value) -> str | None:

    if value is None:
        return None

    text = str(value).strip()

    if not text:
        return None

    return text


def repair_encoding(value) -> str | None:

    text = clean_text(value)

    if text is None:
        return None

    markers = ("Ã", "Â", "â€")

    if any(marker in text for marker in markers):

        try:

            corrected = text.encode(
                "latin-1"
            ).decode("utf-8")

            return corrected

        except (UnicodeEncodeError, UnicodeDecodeError):
            pass

    return text


def remove_accents(text: str) -> str:

    normalized = unicodedata.normalize("NFD", text)

    return "".join(
        char
        for char in normalized
        if unicodedata.category(char) != "Mn"
    )


def normalize_payment_method(value) -> str | None:

    text = repair_encoding(value)

    if text is None:
        return None

    text = remove_accents(text).upper()

    text = re.sub(r"\s+", " ", text).strip()

    if text not in PAYMENT_METHOD_MAP:
        raise ValueError("Unknown payment method")

    return PAYMENT_METHOD_MAP[text]


def normalize_receipt_version(value) -> int | None:

    text = clean_text(value)

    if text is None:
        return None

    version_map = {
        "1": 1,
        "2": 2,
        "1ª via": 1,
        "2ª via": 2
    }

    text = text.lower()

    if text not in version_map:
        raise ValueError("Unknown receipt version")

    return version_map[text]


def extract_xml_destination(
    root: ET.Element
) -> str | None:

    if root.tag == "pagamento":

        account = root.find("contaDestino")
        barcode = root.findtext("codigoBarras")

        attributes = ("banco", "agencia", "conta")

    else:

        account = root.find("Conta")
        barcode = root.findtext("CodBarras")

        attributes = ("b", "a", "c")

    if account is not None:

        values = [
            account.get(attribute)
            for attribute in attributes
        ]

        if barcode is not None:
            raise ValueError("Conflicting destination fields")

        if all(value for value in values):

            return "/".join(values)

        raise ValueError("Incomplete bank account")

    return clean_text(barcode)


def extract_xml_fields(xml_data: str) -> dict:

    root = ET.fromstring(xml_data)

    if root.tag == "pagamento":

        second_copy = root.find("segundaVia")

        return {
            "protocolo": root.findtext("protocolo"),
            "data": root.findtext("dataPagamento"),
            "valor": root.findtext("valor"),
            "favorecido": root.findtext("favorecido/nome"),
            "cnpj": root.findtext("favorecido/cnpj"),
            "centro_custo": root.findtext("centroCusto"),
            "forma": root.findtext("tipo"),
            "conta_destino": extract_xml_destination(root),
            "via": 2 if second_copy is not None else 1,
            "descricao": root.findtext("descricao"),
            "autenticacao": root.findtext("autenticacao"),
            "emissao": (
                second_copy.get("emitidoEm")
                if second_copy is not None
                else None
                        )
        }

    if root.tag == "Registro":

        beneficiary = root.find("Fav")

        return {
            "protocolo": root.get("protocolo"),
            "data": root.get("data"),
            "valor": root.get("vlr"),
            "favorecido": (
                beneficiary.text
                if beneficiary is not None
                else None
            ),
            "cnpj": (
                beneficiary.get("cnpj")
                if beneficiary is not None
                else None
            ),
            "centro_custo": root.findtext("CC"),
            "forma": root.get("forma"),
            "conta_destino": extract_xml_destination(root),
            "via": root.get("via", "1"),
            "descricao": root.findtext("Obs"),
            "autenticacao": None,
            "emissao": root.get("emitido")
        }

    raise ValueError("Unsupported XML layout")


def extract_payment_fields(record: dict) -> dict:

    if record["status"] not in {
        "original", "recovered"
    }:

        raise ValueError("Record is not a payment candidate")

    if record["source_format"] == "xml":

        return extract_xml_fields(record["data"])

    return {
        field: record["data"].get(field)
        for field in PAYMENT_FIELDS
    }

MONTH_MAP = {
    "jan": "01",
    "fev": "02",
    "mar": "03",
    "abr": "04",
    "mai": "05",
    "jun": "06",
    "jul": "07",
    "ago": "08",
    "set": "09",
    "out": "10",
    "nov": "11",
    "dez": "12"
}


def normalize_date(value, source_format: str) -> date | None:

    if value is None:
        return None

    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    if (
        source_format == "xlsx"
        and isinstance(value, (int, float))
        and not isinstance(value, bool)
    ):

        try:

            converted = from_excel(value)

            if isinstance(converted, datetime):
                return converted.date()

        except (ValueError, OverflowError):
            pass

        raise ValueError("Invalid Excel serial date")

    text = clean_text(value)

    if text is None:
        return None

    text = remove_accents(text).lower()

    month_match = re.fullmatch(
        r"(\d{2})-([a-z]{3})-(\d{4})",
        text
    )

    if month_match:

        day, month, year = month_match.groups()

        if month not in MONTH_MAP:
            raise ValueError("Invalid month abbreviation")

        text = f"{year}-{MONTH_MAP[month]}-{day}"

    formats = (
        (r"\d{4}-\d{2}-\d{2}", "%Y-%m-%d"),
        (r"\d{2}/\d{2}/\d{4}", "%d/%m/%Y"),
        (r"\d{2}/\d{2}/\d{2}", "%d/%m/%y"),
        (r"\d{8}", "%Y%m%d")
    )

    for pattern, date_format in formats:

        if not re.fullmatch(pattern, text):
            continue

        try:

            return datetime.strptime(
                text,
                date_format
            ).date()

        except ValueError:

            raise ValueError("Invalid calendar date")

    raise ValueError("Unknown date format")

def normalize_amount(value, layout: str) -> Decimal | None:

    text = clean_text(value)

    if text is None:
        return None

    if layout == "fixed_width":

        if not re.fullmatch(r"-?\d+", text):
            raise ValueError("Invalid fixed-width amount")

        return Decimal(text) / Decimal("100")

    text = re.sub(
        r"^(-?)\s*R\$\s*",
        r"\1",
        text
    ).strip()

    brazilian_pattern = (
        r"-?(?:\d{1,3}(?:\.\d{3})+|\d+),\d{2}"
    )

    decimal_pattern = r"-?\d+(?:\.\d{1,2})?"

    if re.fullmatch(brazilian_pattern, text):

        text = text.replace(".", "").replace(",", ".")

    elif not re.fullmatch(decimal_pattern, text):

        raise ValueError("Unknown amount format")

    try:

        amount = Decimal(text)

        if not amount.is_finite():
            raise ValueError("Invalid monetary amount")

        return amount.quantize(Decimal("0.01"))

    except InvalidOperation:

        raise ValueError("Invalid monetary amount")

def normalize_cnpj(value) -> str | None:

    text = clean_text(value)

    if text is None:
        return None

    text = text.upper()

    text = re.sub(r"[./\-\s]", "", text)

    # Correct known character substitution
    text = text.replace("O", "0")

    if not re.fullmatch(r"[0-9]{14}", text):
        raise ValueError("Invalid CNPJ structure")

    return text


def normalize_beneficiary(value) -> str | None:

    text = repair_encoding(value)

    if text is None:
        return None

    text = unicodedata.normalize("NFC", text)

    return re.sub(r"\s+", " ", text).strip()


def normalize_protocol(value) -> str | None:

    text = clean_text(value)

    if text is None:
        return None

    text = text.upper()

    match = re.fullmatch(
        r"PAG-?([0-9]{4})-?([0-9]{6})",
        text
    )

    if match is None:
        raise ValueError("Invalid protocol structure")

    year, identifier = match.groups()

    return f"PAG-{year}-{identifier}"


def normalize_cost_center(value) -> str | None:

    text = repair_encoding(value)

    if text is None:
        return None

    text = text.upper()

    text = re.sub(r"\s*-\s*", "-", text)

    return text    

def normalize_destination(
    value,
    payment_method: str
) -> str | None:

    text = clean_text(value)

    if text is None:
        return None

    if payment_method == "BOL":

        text = re.sub(
            r"^BOL:\s*",
            "",
            text,
            flags=re.IGNORECASE
        )

        text = re.sub(r"[\s.\-]", "", text)

        if not re.fullmatch(r"[0-9]{44}|[0-9]{47}|[0-9]{48}", text):
            raise ValueError("Invalid barcode structure")

        return f"BOL:{text}"

    if payment_method in {"PIX", "TED"}:

        text = re.sub(r"\s+", "", text)

        pattern = (
            r"[0-9]{3}/"
            r"[0-9]{4}/"
            r"[0-9]+-[0-9Xx]"
        )

        if not re.fullmatch(pattern, text):
            raise ValueError("Invalid bank account structure")

        return text.upper()

    raise ValueError("Unknown destination type")

def normalize_record(record: dict) -> dict:

    raw_fields = extract_payment_fields(record)

    source_format = record["source_format"]
    layout = record["layout"]

    normalized_fields = {}
    normalization_errors = {}
    normalization_changes = {}
    missing_fields = []
    unavailable_fields = []

    normalizers = {
        "protocolo": normalize_protocol,

        "data": lambda value: normalize_date(
            value, source_format
        ),

        "valor": lambda value: normalize_amount(
            value, layout
        ),

        "favorecido": normalize_beneficiary,
        "cnpj": normalize_cnpj,
        "centro_custo": normalize_cost_center,
        "forma": normalize_payment_method,
        "via": normalize_receipt_version
    }

    def process_field(field, normalizer):

        original = raw_fields.get(field)

        try:

            normalized = normalizer(original)

            normalized_fields[field] = normalized

            if normalized is None:

                missing_fields.append(field)

            elif str(original) != str(normalized):

                normalization_changes[field] = {
                    "original": original,
                    "normalized": normalized
                }

        except ValueError as error:

            normalized_fields[field] = None

            normalization_errors[field] = {
                "original": original,
                "error": str(error)
            }

    # Normalize main payment fields

    for field, normalizer in normalizers.items():

        process_field(field, normalizer)

    # Normalize destination

    if layout == "fixed_width":

        normalized_fields["conta_destino"] = None

        unavailable_fields.append("conta_destino")

    else:

        process_field(
            "conta_destino",
            lambda value: normalize_destination(
                value,
                normalized_fields.get("forma")
            )
        )

    # Preserve complementary XML fields

    for field in ("descricao", "autenticacao"):

        normalized_fields[field] = clean_text(
            raw_fields.get(field)
        )

    # Normalize second-copy issue date

    normalized_fields["emissao"] = None

    if (
        source_format == "xml"
        and normalized_fields.get("via") == 2
    ):

        process_field(
            "emissao",
            lambda value: normalize_date(
                value, source_format
            )
        )

    # Register known CNPJ character correction

    cnpj_original = raw_fields.get("cnpj")

    if (
        cnpj_original is not None
        and "O" in str(cnpj_original).upper()
        and normalized_fields.get("cnpj") is not None
    ):

        normalization_changes["cnpj"]["reason"] = (
            "Character O replaced with zero"
        )

    # Determine normalization status

    if normalization_errors:

        normalization_status = "with_errors"

    elif missing_fields:

        normalization_status = "incomplete"

    else:

        normalization_status = "complete"

    return {
        "source_file": record["source_file"],
        "source_sheet": record.get("source_sheet"),
        "source_format": source_format,
        "record_index": record["record_index"],
        "layout": layout,

        "extraction_status": record["status"],
        "extraction_corrections": record.get(
            "corrections", []
        ),

        "normalization_status": normalization_status,

        "raw_data": raw_fields,
        "data": normalized_fields,

        "normalization_changes": normalization_changes,
        "normalization_errors": normalization_errors,

        "missing_fields": missing_fields,
        "unavailable_fields": unavailable_fields
    }