from src.references import normalize_name_key
from src.normalizer import normalize_cnpj


EXPECTED_PAYMENT_YEAR = 2026


def validate_record(record: dict, references: dict) -> dict:

    data = record["data"]

    issues = []

    def add_issue(field, code, severity, message):

        issues.append({
            "field": field,
            "code": code,
            "severity": severity,
            "message": message
        })

    # Normalization errors

    for field, details in record[
        "normalization_errors"
    ].items():

        add_issue(
            field,
            "normalization_error",
            "error",
            details["error"]
        )

    # Missing fields

    for field in record["missing_fields"]:

        add_issue(
            field,
            "missing_field",
            "error",
            "Required information is missing"
        )

    # Payment date

    payment_date = data.get("data")

    if payment_date is not None:

        if payment_date.year != EXPECTED_PAYMENT_YEAR:

            add_issue(
                "data",
                "unexpected_payment_year",
                "warning",
                "Payment date outside expected year"
            )

    # Payment amount

    amount = data.get("valor")

    if amount is not None:

        if amount < 0:

            add_issue(
                "valor",
                "negative_amount",
                "warning",
                "Negative payment amount"
            )

        elif amount == 0:

            add_issue(
                "valor",
                "zero_amount",
                "warning",
                "Zero payment amount"
            )

    # Supplier identification

    cnpj = data.get("cnpj")

    name_key = normalize_name_key(
        data.get("favorecido")
    )

    suppliers_by_cnpj = references[
        "suppliers_by_cnpj"
    ].get(cnpj, [])

    suppliers_by_name = references[
        "suppliers_by_name"
    ].get(name_key, [])

    if cnpj is not None:

        if not suppliers_by_cnpj:

            add_issue(
                "cnpj",
                "unknown_supplier_cnpj",
                "error",
                "CNPJ not found in supplier registry"
            )

        elif len(suppliers_by_cnpj) > 1:

            add_issue(
                "cnpj",
                "ambiguous_supplier_cnpj",
                "error",
                "Multiple suppliers with the same CNPJ"
            )

    if not suppliers_by_name:

        add_issue(
            "favorecido",
            "unknown_supplier_name",
            "warning",
            "Name not found in supplier registry"
        )

    elif len(suppliers_by_name) > 1:

        add_issue(
            "favorecido",
            "ambiguous_supplier_name",
            "error",
            "Multiple suppliers with the same name"
        )

    if (
        len(suppliers_by_cnpj) == 1
        and len(suppliers_by_name) == 1
    ):

        registered_cnpj = normalize_cnpj(
            suppliers_by_name[0]["cnpj"]
        )

        if registered_cnpj != cnpj:

            add_issue(
                "cnpj",
                "supplier_identity_conflict",
                "error",
                "Supplier name and CNPJ do not match"
            )

    elif (
        len(suppliers_by_cnpj) == 1
        and not suppliers_by_name
    ):

        add_issue(
            "favorecido",
            "supplier_name_mismatch",
            "warning",
            "Name differs from registered supplier"
        )

    # Cost center validation

    cost_center = data.get("centro_custo")

    if cost_center is not None:

        matching_centers = references[
            "cost_centers"
        ].get(cost_center, [])

        if not matching_centers:

            add_issue(
                "centro_custo",
                "unknown_cost_center",
                "error",
                "Cost center not found in registry"
            )

        elif len(matching_centers) > 1:

            add_issue(
                "centro_custo",
                "ambiguous_cost_center",
                "error",
                "Multiple matching cost centers"
            )

    # Second-copy issue date

    issue_date = data.get("emissao")

    if (
        issue_date is not None
        and payment_date is not None
        and issue_date < payment_date
    ):

        add_issue(
            "emissao",
            "issue_before_payment",
            "error",
            "Receipt issued before payment date"
        )

    # Validation status

    if any(
        issue["severity"] == "error"
        for issue in issues
    ):

        validation_status = "with_errors"

    elif issues:

        validation_status = "with_warnings"

    else:

        validation_status = "valid"

    return {
        **record,
        "validation_status": validation_status,
        "validation_issues": issues
    }