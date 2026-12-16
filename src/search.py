import sqlite3

from src.storage import DATABASE_PATH
from src.references import normalize_name_key


PAYROLL_COST_CENTER = "CC-RH-02"


def create_search_connection():

    connection = sqlite3.connect(
        DATABASE_PATH.as_uri() + "?mode=ro",
        uri=True
    )

    connection.row_factory = sqlite3.Row

    return connection


def search_payments(
    interpretation: dict,
    connection: sqlite3.Connection
) -> dict:

    conditions = []
    parameters = []
    criteria = []

    def add_condition(field, value):

        conditions.append(f"{field} = ?")
        parameters.append(value)
        criteria.append(field)

    # Protocol

    if interpretation.get("protocol"):

        add_condition(
            "protocolo",
            interpretation["protocol"]
        )

    # CNPJ

    if interpretation.get("cnpj"):

        add_condition(
            "cnpj",
            interpretation["cnpj"]
        )

    # Supplier

    if interpretation.get("supplier"):

        supplier_key = normalize_name_key(
            interpretation["supplier"]
        )

        conditions.append(
            "(supplier_key = ? OR "
            "registered_supplier_key = ?)"
        )

        parameters.extend([
            supplier_key,
            supplier_key
        ])

        criteria.append("supplier")

    # Payment date or period

    if interpretation.get("payment_date"):

        add_condition(
            "data",
            interpretation["payment_date"]
        )

    else:

        year = interpretation.get("payment_year")
        month = interpretation.get("payment_month")

        if year:

            conditions.append(
                "substr(data, 1, 4) = ?"
            )

            parameters.append(f"{year:04d}")
            criteria.append("payment_year")

        if month:

            conditions.append(
                "substr(data, 6, 2) = ?"
            )

            parameters.append(f"{month:02d}")
            criteria.append("payment_month")

    # Exact payment amount

    if (
        interpretation.get("amount_cents") is not None
        and not interpretation.get(
            "amount_is_approximate", False
        )
    ):

        add_condition(
            "valor_centavos",
            interpretation["amount_cents"]
        )

    # Payment method

    if interpretation.get("payment_method"):

        add_condition(
            "forma",
            interpretation["payment_method"]
        )

    # Cost center

    if interpretation.get("cost_center"):

        add_condition(
            "centro_custo",
            interpretation["cost_center"]
        )

    # Payroll

    if interpretation.get("is_payroll"):

        add_condition(
            "centro_custo",
            PAYROLL_COST_CENTER
        )

    # Prevent unrestricted searches

    if not conditions:

        return {
            "search_status": "insufficient_information",
            "criteria": [],
            "candidate_count": 0,
            "candidates": []
        }

    query = """
        SELECT
            id,
            protocolo,
            data,
            valor_centavos,
            favorecido,
            cnpj,
            centro_custo,
            forma,
            via,
            source_file,
            source_sheet,
            record_index,
            validation_status,
            consolidation_status
        FROM payments
        WHERE
    """

    query += " AND ".join(conditions)

    query += " ORDER BY data DESC, protocolo"

    rows = connection.execute(
        query,
        parameters
    ).fetchall()

    candidates = [
        dict(row)
        for row in rows
    ]

    if not candidates:

        status = "no_match"

    elif len(candidates) == 1:

        status = "unique_match"

    else:

        status = "multiple_matches"

    return {
        "search_status": status,
        "criteria": criteria,
        "candidate_count": len(candidates),
        "candidates": candidates
    }