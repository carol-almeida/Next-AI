import re

from datetime import date
from decimal import Decimal, InvalidOperation

from src.normalizer import (
    normalize_cnpj,
    normalize_protocol,
    normalize_cost_center
)


def validate_interpretation(
    interpretation: dict,
    request: dict
) -> dict:

    result = {
        **interpretation,
        "uncertainties": list(
            interpretation.get("uncertainties", [])
        )
    }

    issues = []

    # Request identity

    if result["request_id"] != request["request_id"]:

        raise ValueError("Request ID mismatch")

    # Payment date

    payment_date = result.get("payment_date")

    if payment_date:

        try:

            parsed_date = date.fromisoformat(
                payment_date
            )

            result["payment_date"] = (
                parsed_date.isoformat()
            )

            if (
                result.get("payment_year")
                not in {None, parsed_date.year}
            ):

                issues.append("Conflicting payment year")

            if (
                result.get("payment_month")
                not in {None, parsed_date.month}
            ):

                issues.append("Conflicting payment month")

            result["payment_year"] = parsed_date.year
            result["payment_month"] = parsed_date.month

        except ValueError:

            issues.append("Invalid payment date")

            result["payment_date"] = None

    # Payment month

    month = result.get("payment_month")

    if month is not None and not 1 <= month <= 12:

        issues.append("Invalid payment month")

        result["payment_month"] = None

    # Payment year

    year = result.get("payment_year")

    if year is not None and not 1 <= year <= 9999:

        issues.append("Invalid payment year")

        result["payment_year"] = None

    # Payment amount

    amount = result.get("amount")

    result["amount_cents"] = None

    if amount is not None:

        try:

            value = Decimal(str(amount))

            if (
                not value.is_finite()
                or value <= 0
                or value * 100 != (value * 100).to_integral_value()
            ):

                raise ValueError("Invalid amount")

            result["amount"] = format(value, ".2f")

            result["amount_cents"] = int(value * 100)

        except (InvalidOperation, ValueError, OverflowError):

            issues.append("Invalid payment amount")

            result["amount"] = None

    # CNPJ

    if result.get("cnpj"):

        normalized = normalize_cnpj(result["cnpj"])

        if normalized is None:

            issues.append("Invalid CNPJ")

        result["cnpj"] = normalized

    # Protocol

    if result.get("protocol"):

        normalized = normalize_protocol(
            result["protocol"]
        )

        if normalized is None:

            issues.append("Invalid protocol")

        result["protocol"] = normalized

    # Cost center

    if result.get("cost_center"):

        normalized = normalize_cost_center(
            result["cost_center"]
        )

        if normalized is None:

            issues.append("Invalid cost center")

        result["cost_center"] = normalized

    # Payroll verification

    payroll_mentioned = bool(
        re.search(
            r"\bfolha\s+de\s+pagamento\b",
            request["text"],
            flags=re.IGNORECASE
        )
    )

    if payroll_mentioned:

        result["is_payroll"] = True

    result["interpretation_issues"] = issues

    result["interpretation_status"] = (
        "with_errors" if issues else "valid"
    )

    return result