import sqlite3
from difflib import SequenceMatcher

from src.storage import DATABASE_PATH
from src.references import normalize_name_key


PAYROLL_COST_CENTER = "CC-RH-02"

SUPPLIER_SIMILARITY_THRESHOLD = 0.95
SUPPLIER_SIMILARITY_MARGIN = 0.05
APPROXIMATE_AMOUNT_TOLERANCE = 0.05


def create_search_connection():

    connection = sqlite3.connect(
        DATABASE_PATH.as_uri() + "?mode=ro",
        uri=True
    )

    connection.row_factory = sqlite3.Row

    return connection


def _build_conditions(interpretation, supplier_key=None):

    conditions = []
    parameters = []
    criteria = []

    def add_condition(field, value):

        conditions.append(f"{field} = ?")
        parameters.append(value)
        criteria.append(field)

    if interpretation.get("protocol"):
        add_condition(
            "protocolo",
            interpretation["protocol"]
        )

    if interpretation.get("cnpj"):
        add_condition(
            "cnpj",
            interpretation["cnpj"]
        )

    if supplier_key is None and interpretation.get("supplier"):
        supplier_key = normalize_name_key(interpretation["supplier"])

    if supplier_key:
        conditions.append(
            "(supplier_key = ? OR "
            "registered_supplier_key = ?)"
        )

        parameters.extend([
            supplier_key,
            supplier_key
        ])

        criteria.append("supplier")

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

    if interpretation.get("payment_method"):
        add_condition(
            "forma",
            interpretation["payment_method"]
        )

    if interpretation.get("cost_center"):
        add_condition(
            "centro_custo",
            interpretation["cost_center"]
        )

    if interpretation.get("is_payroll"):
        add_condition(
            "centro_custo",
            PAYROLL_COST_CENTER
        )

    return conditions, parameters, criteria


def _query_candidates(connection, conditions, parameters):

    if not conditions:
        return []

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

    return [dict(row) for row in rows]


def _search_status(candidates):

    if not candidates:

        status = "no_match"

    elif len(candidates) == 1:

        status = "unique_match"

    else:

        status = "multiple_matches"

    return status


def _recovery_trace(
    original_supplier,
    strategy,
    reason,
    **values
):
    return {
        "strategy": strategy,
        "original_supplier": original_supplier,
        "registry_supplier": values.get("registry_supplier"),
        "similarity": values.get("similarity"),
        "runner_up_similarity": values.get("runner_up_similarity"),
        "similarity_margin": values.get("similarity_margin"),
        "evidence": values.get("evidence", []),
        "same_supplier_date_candidate_count": values.get(
            "same_supplier_date_candidate_count"
        ),
        "reason": reason
    }


def _find_registry_supplier(supplier, references):
    original_key = normalize_name_key(supplier)

    if not original_key:
        return None

    scores = sorted(
        (
            SequenceMatcher(None, original_key, key).ratio(),
            key,
            records
        )
        for key, records in references["suppliers_by_name"].items()
    )

    if not scores:
        return None

    similarity, supplier_key, records = scores[-1]
    runner_up = scores[-2][0] if len(scores) > 1 else 0.0

    return {
        "supplier_key": supplier_key,
        "records": records,
        "similarity": similarity,
        "runner_up_similarity": runner_up,
        "similarity_margin": similarity - runner_up
    }


def _payment_evidence(interpretation, candidate):
    evidence = []

    if interpretation.get("payment_method") == candidate.get("forma"):
        evidence.append("payment_method_match")

    if interpretation.get("cost_center") == candidate.get("centro_custo"):
        evidence.append("cost_center_match")

    amount = interpretation.get("amount_cents")

    if amount is not None and interpretation.get("amount_is_approximate"):
        candidate_amount = candidate.get("valor_centavos")

        if candidate_amount:
            difference = abs(amount - candidate_amount) / candidate_amount

            if difference <= APPROXIMATE_AMOUNT_TOLERANCE:
                evidence.append("approximate_amount_within_5_percent")

    if amount is not None and not interpretation.get("amount_is_approximate"):
        evidence.append("exact_amount_match")

    return evidence


def _same_supplier_date_candidates(
    interpretation,
    supplier_key,
    connection
):
    """Audit alternate payments without weakening explicit search filters.

    This audit is only used to decide whether an approximate amount can be
    sufficient after a supplier identity recovery. It deliberately ignores
    approximate amount, method and cost center so that another payment for the
    recovered supplier on the same exact date is never hidden by a filter.
    """

    audit_interpretation = {
        **interpretation,
        "payment_method": None,
        "cost_center": None
    }

    conditions, parameters, _ = _build_conditions(
        audit_interpretation,
        supplier_key=supplier_key
    )

    return _query_candidates(
        connection,
        conditions,
        parameters
    )


def search_payments(
    interpretation: dict,
    connection: sqlite3.Connection,
    references=None
) -> dict:
    """Search exactly first, then optionally recover a registry supplier.

    Supplier recovery never replaces explicit CNPJ or protocol identifiers and
    only exposes a recovered payment to the decision engine after independent
    corroboration. The result always contains an auditable recovery trace.
    """

    original_supplier = interpretation.get("supplier")
    conditions, parameters, criteria = _build_conditions(interpretation)
    candidates = _query_candidates(connection, conditions, parameters)

    if candidates:
        return {
            "search_status": _search_status(candidates),
            "criteria": criteria,
            "candidate_count": len(candidates),
            "candidates": candidates,
            "search_strategy": "exact",
            "supplier_recovery": _recovery_trace(
                original_supplier,
                "not_needed",
                "A busca exata encontrou candidatos."
            )
        }

    if not conditions:
        return {
            "search_status": "insufficient_information",
            "criteria": [],
            "candidate_count": 0,
            "candidates": [],
            "search_strategy": "exact",
            "supplier_recovery": _recovery_trace(
                original_supplier,
                "not_attempted",
                "Não há critérios suficientes para busca."
            )
        }

    if not original_supplier or references is None:
        return {
            "search_status": "no_match",
            "criteria": criteria,
            "candidate_count": 0,
            "candidates": [],
            "search_strategy": "exact",
            "supplier_recovery": _recovery_trace(
                original_supplier,
                "not_attempted",
                "A recuperação exige nome de fornecedor e cadastro interno."
            )
        }

    if interpretation.get("protocol") or interpretation.get("cnpj"):
        return {
            "search_status": "no_match",
            "criteria": criteria,
            "candidate_count": 0,
            "candidates": [],
            "search_strategy": "exact",
            "supplier_recovery": _recovery_trace(
                original_supplier,
                "blocked",
                "CNPJ ou protocolo explícito não pode ser substituído por aproximação."
            )
        }

    if not interpretation.get("payment_date"):
        return {
            "search_status": "no_match",
            "criteria": criteria,
            "candidate_count": 0,
            "candidates": [],
            "search_strategy": "exact",
            "supplier_recovery": _recovery_trace(
                original_supplier,
                "blocked",
                "A recuperação exige data exata do pagamento."
            )
        }

    recovered = _find_registry_supplier(original_supplier, references)

    if recovered is None or len(recovered["records"]) != 1:
        return {
            "search_status": "no_match",
            "criteria": criteria,
            "candidate_count": 0,
            "candidates": [],
            "search_strategy": "exact",
            "supplier_recovery": _recovery_trace(
                original_supplier,
                "blocked",
                "O cadastro não identificou um fornecedor único."
            )
        }

    registry_supplier = recovered["records"][0]["razao_social"]
    similarity = recovered["similarity"]
    margin = recovered["similarity_margin"]

    if (
        similarity < SUPPLIER_SIMILARITY_THRESHOLD
        or margin < SUPPLIER_SIMILARITY_MARGIN
    ):
        return {
            "search_status": "no_match",
            "criteria": criteria,
            "candidate_count": 0,
            "candidates": [],
            "search_strategy": "exact",
            "supplier_recovery": _recovery_trace(
                original_supplier,
                "blocked",
                "Similaridade ou margem entre fornecedores insuficiente.",
                registry_supplier=registry_supplier,
                similarity=similarity,
                runner_up_similarity=recovered["runner_up_similarity"],
                similarity_margin=margin
            )
        }

    recovered_conditions, recovered_parameters, recovered_criteria = (
        _build_conditions(
            interpretation,
            supplier_key=recovered["supplier_key"]
        )
    )
    recovered_candidates = _query_candidates(
        connection,
        recovered_conditions,
        recovered_parameters
    )

    same_supplier_date_candidates = _same_supplier_date_candidates(
        interpretation,
        recovered["supplier_key"],
        connection
    )
    same_supplier_date_count = len(same_supplier_date_candidates)

    if len(recovered_candidates) > 1:
        return {
            "search_status": "multiple_matches",
            "criteria": recovered_criteria,
            "candidate_count": len(recovered_candidates),
            "candidates": recovered_candidates,
            "search_strategy": "supplier_registry_recovery",
            "supplier_recovery": _recovery_trace(
                original_supplier,
                "recovered_identity_multiple_payments",
                "Identidade recuperada, mas há mais de um pagamento possível.",
                registry_supplier=registry_supplier,
                similarity=similarity,
                runner_up_similarity=recovered["runner_up_similarity"],
                similarity_margin=margin,
                evidence=["exact_payment_date", "multiple_payment_candidates"],
                same_supplier_date_candidate_count=same_supplier_date_count
            )
        }

    if not recovered_candidates:
        return {
            "search_status": "no_match",
            "criteria": recovered_criteria,
            "candidate_count": 0,
            "candidates": [],
            "search_strategy": "supplier_registry_recovery",
            "supplier_recovery": _recovery_trace(
                original_supplier,
                "blocked",
                "O fornecedor recuperado não possui pagamento compatível na data exata.",
                registry_supplier=registry_supplier,
                similarity=similarity,
                runner_up_similarity=recovered["runner_up_similarity"],
                similarity_margin=margin,
                evidence=["exact_payment_date"],
                same_supplier_date_candidate_count=same_supplier_date_count
            )
        }

    candidate = recovered_candidates[0]
    evidence = ["exact_payment_date", *_payment_evidence(interpretation, candidate)]

    if len(evidence) < 2:
        return {
            "search_status": "no_match",
            "criteria": recovered_criteria,
            "candidate_count": 0,
            "candidates": [],
            "search_strategy": "supplier_registry_recovery",
            "supplier_recovery": _recovery_trace(
                original_supplier,
                "blocked",
                "Falta evidência independente para corroborar o pagamento recuperado.",
                registry_supplier=registry_supplier,
                similarity=similarity,
                runner_up_similarity=recovered["runner_up_similarity"],
                similarity_margin=margin,
                evidence=evidence,
                same_supplier_date_candidate_count=same_supplier_date_count
            )
        }

    return {
        "search_status": "unique_match",
        "criteria": recovered_criteria,
        "candidate_count": 1,
        "candidates": recovered_candidates,
        "search_strategy": "supplier_registry_recovery",
        "supplier_recovery": _recovery_trace(
            original_supplier,
            "recovered_identity_confirmed",
            "Fornecedor recuperado pelo cadastro interno com evidências independentes.",
            registry_supplier=registry_supplier,
            similarity=similarity,
            runner_up_similarity=recovered["runner_up_similarity"],
            similarity_margin=margin,
            evidence=evidence,
            same_supplier_date_candidate_count=same_supplier_date_count
        )
    }
