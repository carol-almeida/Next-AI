import re

from decimal import Decimal
from datetime import datetime, timedelta

from src.normalizer import (
    normalize_cnpj,
    normalize_protocol,
    normalize_cost_center,
    remove_accents
)


MONTHS = {
    "janeiro": 1,
    "fevereiro": 2,
    "marco": 3,
    "abril": 4,
    "maio": 5,
    "junho": 6,
    "julho": 7,
    "agosto": 8,
    "setembro": 9,
    "outubro": 10,
    "novembro": 11,
    "dezembro": 12
}


def extract_explicit_fields(request: dict) -> dict:

    text = request["text"]

    # Remove email signature

    if request["channel"] == "email":

        text = re.split(
            r"\n\s*obrigad[oa]\s*,",
            text,
            maxsplit=1,
            flags=re.IGNORECASE
        )[0]

    normalized_text = remove_accents(text).lower()

    requested_at = datetime.fromisoformat(
        request["requested_at"]
    )

    result = {}
    issues = []

    def assign_unique(field, values):

        values = {
            value for value in values
            if value is not None
        }

        if len(values) == 1:
            result[field] = values.pop()

        elif len(values) > 1:
            issues.append(
                f"Multiple values for {field}"
            )

    # Protocol

    protocols = re.findall(
        r"\bPAG-?\d{4}-?\d{6}\b",
        text,
        flags=re.IGNORECASE
    )

    assign_unique(
        "protocol",
        [normalize_protocol(p) for p in protocols]
    )

    # CNPJ

    cnpjs = re.findall(
        r"(?<!\d)(?:\d{2}\.\d{3}\.\d{3}/"
        r"\d{4}-\d{2}|\d{14})(?!\d)",
        text
    )

    assign_unique(
        "cnpj",
        [normalize_cnpj(c) for c in cnpjs]
    )

    # Cost center

    cost_centers = re.findall(
        r"\bCC-[A-Z0-9]+-\d{2}\b",
        text,
        flags=re.IGNORECASE
    )

    assign_unique(
        "cost_center",
        [
            normalize_cost_center(c)
            for c in cost_centers
        ]
    )

    # Payment method

    methods = {
        "pix": "PIX",
        "ted": "TED",
        "boleto": "BOL"
    }

    assign_unique(
        "payment_method",
        [
            code
            for word, code in methods.items()
            if re.search(
                rf"\b{word}\b",
                normalized_text
            )
        ]
    )

    # Payroll

    if re.search(
        r"\bfolha\s+de\s+pagamento\b",
        normalized_text
    ):

        result["is_payroll"] = True

    # Exact monetary amounts

    approximate = bool(re.search(
        r"\b(?:uns|umas?|cerca de|aproximadamente|"
        r"por volta de|mais ou menos|mil)\b",
        normalized_text
    ))

    amounts = re.findall(
        r"(?<![\d.,])(?:R\$\s*)?"
        r"(\d{1,3}(?:\.\d{3})+,\d{2}"
        r"|\d+,\d{2})(?!\d)",
        text,
        flags=re.IGNORECASE
    )

    if not approximate:

        assign_unique(
            "amount",
            [
                format(
                    Decimal(
                        amount.replace(".", "")
                              .replace(",", ".")
                    ),
                    ".2f"
                )
                for amount in amounts
            ]
        )

    # Explicit and relative dates

    dates = []

    if re.search(
        r"\banteontem\b",
        normalized_text
    ):

        dates.append(
            (requested_at.date() - timedelta(days=2))
            .isoformat()
        )

    if re.search(
        r"\bontem\b",
        normalized_text
    ):

        dates.append(
            (requested_at.date() - timedelta(days=1))
            .isoformat()
        )

    for match in re.findall(
        r"\b\d{4}-\d{2}-\d{2}\b",
        text
    ):

        try:

            dates.append(
                datetime.strptime(
                    match, "%Y-%m-%d"
                ).date().isoformat()
            )

        except ValueError:

            issues.append("Invalid explicit date")

    for match in re.findall(
        r"\b\d{1,2}/\d{1,2}/\d{4}\b",
        text
    ):

        try:

            dates.append(
                datetime.strptime(
                    match, "%d/%m/%Y"
                ).date().isoformat()
            )

        except ValueError:

            issues.append("Invalid explicit date")

    assign_unique("payment_date", dates)

    result["extraction_issues"] = issues

    return result

def reconcile_interpretation(
    interpretation: dict,
    extracted: dict
) -> dict:

    result = {
        **interpretation
    }

    confirmed_fields = []
    recovered_fields = []
    conflicts = []

    for field, value in extracted.items():

        if field == "extraction_issues":
            continue

        ai_value = result.get(field)

        if ai_value is None:

            result[field] = value
            recovered_fields.append(field)

        elif ai_value == value:

            confirmed_fields.append(field)

        else:

            conflicts.append({
                "field": field,
                "ai_value": ai_value,
                "deterministic_value": value
            })

    result["confirmed_fields"] = confirmed_fields
    result["recovered_fields"] = recovered_fields
    result["extraction_conflicts"] = conflicts

    result["extraction_issues"] = extracted.get(
        "extraction_issues", []
    )

    return result