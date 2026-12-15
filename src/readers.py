import re
import xml.etree.ElementTree as ET
from pathlib import Path
import pandas as pd

# Project Directory
BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "data" / "raw"
RECEIPTS_DIR = RAW_DIR / "comprovantes"
PROCESSED_DIR = BASE_DIR / "data" / "processed"

SUPPORTED_FORMATS = {".xml", ".txt", ".xlsx"}

# XML Configuration
XML_TAGS = {"pagamento", "Registro"}

RECORD_PATTERN = re.compile(
    rb'<(pagamento|Registro)(?=[\s>])'
)

AMP_PATTERN = re.compile(
    rb'&(?!amp;|lt;|gt;|quot;|apos;|#\d+;|#x[0-9a-fA-F]+;)'
)


# TXT Configuration
PIPE_FIELDS = (
    "data",
    "favorecido",
    "cnpj",
    "valor",
    "forma",
    "centro_custo",
    "protocolo",
    "via",
    "conta_destino"
)

SEMICOLON_FIELDS = (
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

FIXED_WIDTH = 103

FOOTER_PREFIXES = (
    "TOTAL;",
    "TOTAL|",
    "99999999TOTAL"
)


# File Discovery
def find_files(directory: Path) -> list[Path]:
    if not directory.is_dir():
        raise FileNotFoundError(
            f"Directory not found: {directory}"
        )

    return sorted(
        file
        for file in directory.rglob("*")
        if file.is_file()
        and file.suffix.lower() in SUPPORTED_FORMATS
    )


# XML Reader
def read_xml(file: Path) -> list[dict]:
    records = []

    try:
        root = ET.parse(file).getroot()

    except ET.ParseError:
        return recover_xml(file)

    for index, element in enumerate(root, start=1):

        if element.tag not in XML_TAGS:
            continue

        records.append({
            "source_file": str(file.relative_to(RAW_DIR)),
            "record_index": index,
            "layout": element.tag,
            "status": "original",
            "corrections": 0,
            "error": None,
            "data": ET.tostring(
                element,
                encoding="unicode"
            )
        })

    return records


def recover_xml(file: Path) -> list[dict]:
    records = []

    content = file.read_bytes()

    matches = list(
        RECORD_PATTERN.finditer(content)
    )

    if not matches:
        raise ValueError(
            f"No XML records identified: {file}"
        )

    for index, match in enumerate(matches):

        start = match.start()

        end = (
            matches[index + 1].start()
            if index + 1 < len(matches)
            else len(content)
        )

        block = content[start:end]

        tag = match.group(1)

        closing_tag = b"</" + tag + b">"

        closing_position = block.find(closing_tag)

        record = {
            "source_file": str(file.relative_to(RAW_DIR)),
            "record_index": index + 1,
            "layout": tag.decode(),
            "status": "original",
            "corrections": 0,
            "error": None,
            "data": None
        }

        if closing_position == -1:
            record["status"] = "rejected"
            record["error"] = "Missing closing tag"

            records.append(record)
            continue

        block = block[
            :closing_position + len(closing_tag)
        ]

        try:
            element = ET.fromstring(block)

        except ET.ParseError:

            corrected_block, corrections = (
                AMP_PATTERN.subn(b"&amp;", block)
            )

            try:
                element = ET.fromstring(
                    corrected_block
                )

                record["status"] = "recovered"
                record["corrections"] = corrections

            except ET.ParseError as error:

                record["status"] = "rejected"
                record["error"] = str(error)

                records.append(record)
                continue

        record["data"] = ET.tostring(
            element,
            encoding="unicode"
        )

        records.append(record)

    return records


# TXT Decoding and Layout Detection
def decode_txt(file: Path) -> str:
    content = file.read_bytes()

    try:
        return content.decode("utf-8-sig")

    except UnicodeDecodeError:
        return content.decode("latin-1")


def detect_txt_layout(line: str) -> str:

    if "|" in line:
        return "pipe"

    if ";" in line:
        return "semicolon"

    return "fixed_width"


# Fixed-Width TXT Parser
def parse_fixed_width(line: str) -> dict:

    if len(line) != FIXED_WIDTH:
        raise ValueError("Invalid record length")

    return {
        "data": line[0:8].strip(),
        "valor": line[8:21].strip(),
        "cnpj": line[21:35].strip(),
        "favorecido": line[35:75].strip(),
        "centro_custo": line[75:85].strip(),
        "protocolo": line[85:99].strip(),
        "forma": line[99:102].strip(),
        "via": line[102:103].strip(),
        "conta_destino": None
    }


# TXT Delimiter Recovery
def recover_pipe(line: str) -> list[str]:

    fields = line.split("|")

    if len(fields) == 10 and fields[1] == "":
        return fields[:1] + fields[2:]

    raise ValueError(
        "Unable to recover pipe record"
    )


def recover_semicolon(line: str) -> list[str]:

    fields = line.split(";")

    if len(fields) != 8:
        raise ValueError("Unexpected field count")

    date_pattern = (
        r"(?:"
        r"\d{4}-\d{2}-\d{2}"
        r"|\d{2}/\d{2}/(?:\d{4}|\d{2})"
        r"|\d{2}-[A-Za-zÀ-ÿ]{3}-\d{4}"
        r")"
    )

    # Accept Brazilian and decimal-point formats
    amount_pattern = (
        r"-?\s*(?:R\$\s*)?"
        r"(?:"
        r"(?:\d{1,3}(?:\.\d{3})+|\d+),\d{2}"
        r"|\d+\.\d{2}"
        r")"
    )

    protocol_pattern = r"PAG-\d{4}-\d{6}"

    # Accept known structural CNPJ variations
    # without modifying the original value
    cnpj_pattern = (
        r"(?:"
        r"[0-9Oo]{2}\."
        r"[0-9Oo]{3}\."
        r"[0-9Oo]{3}/\s*"
        r"[0-9Oo]{4}-[0-9Oo]{2}"
        r"|[0-9Oo]{14}"
        r")"
    )

    patterns = {
        # Protocol and date
        0: (
            rf"({protocol_pattern})"
            rf"\s*({date_pattern})"
        ),

        # Date and amount
        1: (
            rf"({date_pattern})"
            rf"\s*({amount_pattern})"
        ),

        # Amount and beneficiary
        2: (
            rf"({amount_pattern})"
            r"\s*([A-Za-zÀ-ÿ].+)"
        ),

        # Beneficiary and CNPJ
        3: (
            r"(.+?)"
            rf"\s*({cnpj_pattern})"
        )
    }

    candidates = []

    for index, pattern in patterns.items():

        match = re.fullmatch(
            pattern,
            fields[index].strip()
        )

        if not match:
            continue

        candidate = (
            fields[:index]
            + list(match.groups())
            + fields[index + 1:]
        )

        candidate = [
            field.strip()
            for field in candidate
        ]

        if not re.fullmatch(
            protocol_pattern, candidate[0]
        ):
            continue

        if not re.fullmatch(
            date_pattern, candidate[1]
        ):
            continue

        if not re.fullmatch(
            amount_pattern, candidate[2]
        ):
            continue

        if not candidate[3]:
            continue

        if candidate[4] and not re.fullmatch(
            cnpj_pattern, candidate[4]
        ):
            continue

        candidates.append(candidate)

    if len(candidates) != 1:
        raise ValueError(
            "No unambiguous delimiter recovery"
        )

    return candidates[0]


# Delimited TXT Parser
def parse_delimited(
    line: str,
    layout: str
) -> tuple[dict, int]:

    separator = "|" if layout == "pipe" else ";"

    field_names = (
        PIPE_FIELDS
        if layout == "pipe"
        else SEMICOLON_FIELDS
    )

    fields = line.split(separator)

    corrections = 0

    if len(fields) != len(field_names):

        if layout == "pipe":
            fields = recover_pipe(line)

        else:
            fields = recover_semicolon(line)

        corrections = 1

    if len(fields) != len(field_names):
        raise ValueError("Invalid field count")

    data = {
        name: value.strip()
        for name, value in zip(field_names, fields)
    }

    return data, corrections

def is_txt_header(line: str) -> bool:
    fields = tuple(
        field.strip().lower()
        for field in line.split(";")
    )

    return fields == SEMICOLON_FIELDS

# TXT Reader
def read_txt(file: Path) -> list[dict]:

    records = []

    text = decode_txt(file)

    lines = [
        (index, line)
        for index, line in enumerate(
            text.splitlines(),
            start=1
        )
        if line.strip()
    ]

    if not lines:
        return records

    layout = detect_txt_layout(lines[0][1])

    first_line_index = lines[0][0]

    for index, line in lines:

        is_header = is_txt_header(line)

        # Skip only the initial header
        if index == first_line_index and is_header:
            continue

        record = {
            "source_file": str(file.relative_to(RAW_DIR)),
            "record_index": index,
            "layout": layout,
            "status": "original",
            "corrections": 0,
            "error": None,
            "raw_data": line,
            "data": None
        }

        # Preserve repeated headers
        if is_header:
            record["status"] = "metadata"
            record["metadata_type"] = "repeated_header"

            records.append(record)
            continue

        # Preserve control footers
        if line.startswith(FOOTER_PREFIXES):
            record["status"] = "metadata"
            record["metadata_type"] = "footer"

            records.append(record)
            continue

        try:

            if layout == "fixed_width":

                record["data"] = parse_fixed_width(
                    line
                )

            else:

                data, corrections = parse_delimited(
                    line,
                    layout
                )

                record["data"] = data
                record["corrections"] = corrections

                if corrections:
                    record["status"] = "recovered"

        except ValueError as error:

            record["status"] = "rejected"
            record["error"] = str(error)

        records.append(record)

    return records

XLSX_HEADER_MAP = {
    "protocolo": "protocolo",
    "id": "protocolo",

    "data": "data",
    "dt. pagamento": "data",
    "data_pgto": "data",

    "valor": "valor",
    "valor (r$)": "valor",
    "vlr": "valor",

    "favorecido": "favorecido",
    "fornecedor": "favorecido",
    "razao_social": "favorecido",

    "cnpj": "cnpj",
    "cnpj/cpf": "cnpj",

    "centro de custo": "centro_custo",
    "c. custo": "centro_custo",
    "cc": "centro_custo",

    "forma": "forma",
    "meio de pagamento": "forma",
    "tipo": "forma",

    "conta destino": "conta_destino",
    "dados bancários": "conta_destino",
    "destino": "conta_destino",

    "via": "via",
    "emissão": "via"
}

XLSX_EXPECTED_FIELDS = set(XLSX_HEADER_MAP.values())


def is_empty_xlsx(value) -> bool:
    return pd.isna(value) or not str(value).strip()


def map_xlsx_header(values: list) -> list | None:

    mapped = [
        XLSX_HEADER_MAP.get(str(value).strip().lower())
        for value in values
    ]

    if (
        len(mapped) == 9
        and set(mapped) == XLSX_EXPECTED_FIELDS
    ):
        return mapped

    return None


def find_xlsx_header(df: pd.DataFrame) -> tuple:

    for index, row in df.iterrows():

        mapped = map_xlsx_header(row.tolist())

        if mapped is not None:
            return index, mapped

    return None, None


def read_xlsx(file: Path) -> list[dict]:

    records = []

    with pd.ExcelFile(file, engine="openpyxl") as workbook:

        for sheet in workbook.sheet_names:

            df = pd.read_excel(
                workbook,
                sheet_name=sheet,
                header=None,
                dtype=object,
                keep_default_na=False
            )

            is_auxiliary = sheet.strip().lower() == "aux"

            header_index = None
            field_order = None

            if not is_auxiliary:

                header_index, field_order = find_xlsx_header(df)

            for index, row in df.iterrows():

                values = row.tolist()

                if all(is_empty_xlsx(value) for value in values):
                    continue

                record = {
                    "source_file": str(file.relative_to(RAW_DIR)),
                    "source_sheet": sheet,
                    "record_index": index + 1,
                    "layout": "xlsx",
                    "status": "original",
                    "corrections": 0,
                    "error": None,
                    "classification": None,
                    "missing_fields": [],
                    "raw_data": values,
                    "data": None
                }

                if is_auxiliary:

                    record["status"] = "metadata"
                    record["classification"] = "auxiliary"

                    record["data"] = {
                        "field": values[0],
                        "value": values[1]
                    }

                elif header_index is None:

                    record["status"] = "rejected"
                    record["classification"] = "unknown_layout"
                    record["error"] = "Header not identified"

                elif index < header_index:

                    record["status"] = "metadata"
                    record["classification"] = "initial_metadata"
                    record["data"] = values

                elif index == header_index:

                    record["status"] = "metadata"
                    record["classification"] = "header"
                    record["data"] = values

                elif map_xlsx_header(values) is not None:

                    field_order = map_xlsx_header(values)

                    record["status"] = "metadata"
                    record["classification"] = "repeated_header"
                    record["data"] = values

                elif str(values[0]).strip().upper() == "TOTAL":

                    record["status"] = "metadata"
                    record["classification"] = "control_footer"
                    record["data"] = values

                else:

                    data = {
                        field: (
                            None if is_empty_xlsx(value)
                            else value
                        )
                        for field, value in zip(
                            field_order, values
                        )
                    }

                    missing_fields = [
                        field
                        for field, value in data.items()
                        if value is None
                    ]

                    record["data"] = data
                    record["missing_fields"] = missing_fields

                    if "protocolo" in missing_fields:

                        record["classification"] = "missing_protocol"

                    elif missing_fields:

                        record["classification"] = "incomplete"

                    else:

                        record["classification"] = "complete"

                records.append(record)

    return records