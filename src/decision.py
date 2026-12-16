from src.search import PAYROLL_COST_CENTER


PAYROLL_ALLOWED_AREAS = {
    "RH",
    "Finanças"
}


def create_decision(
    action,
    reason,
    rule=None,
    candidate=None,
    missing_information=None
):

    return {
        "action": action,
        "reason": reason,
        "rule": rule,
        "selected_payment": candidate,
        "missing_information": missing_information
    }


def check_permission(candidate, requester, references):

    area = requester.get("official_area")
    cost_center = candidate.get("centro_custo")

    # Rule 1: payroll exception

    if cost_center == PAYROLL_COST_CENTER:

        allowed = area in PAYROLL_ALLOWED_AREAS

        return {
            "allowed": allowed,
            "rule": 1,
            "reason": (
                "Solicitante autorizado a acessar a folha."
                if allowed
                else "Acesso à folha de pagamento restrito a RH e Finanças."
            )
        }

    # Rule 2: cost center ownership

    centers = references["cost_centers"].get(
        cost_center, []
    )

    if len(centers) != 1:

        return {
            "allowed": False,
            "rule": 2,
            "reason": (
                "Centro de custo não identificado "
                "de forma inequívoca no cadastro interno."
            )
        }

    center = centers[0]

    owner = center["area_dona"]

    allowed = area == owner

    return {
        "allowed": allowed,
        "rule": 2,
        "reason": (
            "Solicitante pertence à área responsável pelo centro de custo."
            if allowed
            else "Solicitante não pertence à área responsável pelo centro de custo."
        )
    }


def get_missing_information(interpretation):

    if not interpretation.get("payment_date"):
        return "data exata do pagamento"

    if (
        interpretation.get("amount_cents") is None
        or interpretation.get("amount_is_approximate")
    ):
        return "valor exato do pagamento"

    return "data ou valor do pagamento"


def has_sufficient_recovery_evidence(search_result):
    """Allow an approximate value only after a controlled identity recovery.

    The policy requires enough information to identify a payment, not an exact
    amount in every scenario. This exception is deliberately narrow: it never
    applies to an ordinary approximate-value search and it requires a single
    payment for the recovered supplier on the exact date.
    """

    trace = search_result.get("supplier_recovery", {})

    if trace.get("strategy") != "recovered_identity_confirmed":
        return False

    if trace.get("same_supplier_date_candidate_count") != 1:
        return False

    evidence = set(trace.get("evidence", []))
    independent_evidence = {
        "approximate_amount_within_5_percent",
        "payment_method_match",
        "cost_center_match",
        "exact_amount_match"
    }

    return (
        "exact_payment_date" in evidence
        and bool(evidence.intersection(independent_evidence))
        and search_result.get("candidate_count") == 1
    )


def decide_request(
    requester,
    interpretation,
    search_result,
    references
):

    # Requester identification

    if requester.get("identification_status") != "identified":

        return create_decision(
            "escalar",
            "Não foi possível validar o solicitante."
        )

    # Interpretation reliability

    if (
        interpretation.get("interpretation_status") != "valid"
        or interpretation.get("extraction_conflicts")
        or interpretation.get("extraction_issues")
    ):

        return create_decision(
            "escalar",
            "Foram identificadas inconsistências "
            "na interpretação da solicitação."
        )

    # Rule 1: restricted payroll request

    if (
        interpretation.get("is_payroll")
        and requester.get("official_area")
        not in PAYROLL_ALLOWED_AREAS
    ):

        return create_decision(
            "escalar",
            "Solicitante sem autorização para "
            "acessar comprovantes da folha.",
            rule=1
        )

    status = search_result["search_status"]

    # Rule 6: insufficient information

    if status == "insufficient_information":

        return create_decision(
            "pedir_informacao",
            "Informações insuficientes para "
            "identificar o pagamento.",
            rule=6,
            missing_information="data ou valor do pagamento"
        )

    # Rule 5: no matching payment

    if status == "no_match":

        return create_decision(
            "escalar",
            "Nenhum comprovante corresponde "
            "às informações fornecidas.",
            rule=5
        )

    # Rule 3: multiple possible payments

    if status == "multiple_matches":

        return create_decision(
            "pedir_informacao",
            "Mais de um pagamento corresponde "
            "à solicitação.",
            rule=3,
            missing_information=get_missing_information(
                interpretation
            )
        )

    # Unexpected search result

    if status != "unique_match":

        return create_decision(
            "escalar",
            "Resultado de busca não reconhecido."
        )

    candidate = search_result["candidates"][0]

    # Rules 1 and 2: access control

    permission = check_permission(
        candidate,
        requester,
        references
    )

    if not permission["allowed"]:

        return create_decision(
            "escalar",
            permission["reason"],
            rule=permission["rule"],
            candidate=candidate
        )

    # Payment integrity

    if (
        candidate.get("validation_status") == "with_errors"
        or candidate.get("consolidation_status") in {
            "conflict",
            "review_required",
            "missing_protocol"
        }
        or not candidate.get("protocolo")
    ):

        return create_decision(
            "escalar",
            "O comprovante apresenta inconsistências "
            "que exigem revisão humana.",
            candidate=candidate
        )

    # An approximate amount normally requires confirmation. The exception is
    # limited to a high-confidence recovered supplier with an exact date,
    # independent corroboration and no other payment for that supplier/date.

    if (
        interpretation.get("amount_is_approximate")
        and not has_sufficient_recovery_evidence(search_result)
    ):

        return create_decision(
            "pedir_informacao",
            "O valor informado é aproximado.",
            rule=6,
            missing_information="valor exato do pagamento"
        )

    # Required response fields

    required_fields = [
        "favorecido",
        "data",
        "valor_centavos"
    ]

    if any(
        candidate.get(field) is None
        or candidate.get(field) == ""
        for field in required_fields
    ):

        return create_decision(
            "escalar",
            "O comprovante não possui todas "
            "as informações necessárias.",
            candidate=candidate
        )

    # Authorized payment

    return create_decision(
        "enviar",
        "Pagamento identificado e solicitante autorizado.",
        rule=permission["rule"],
        candidate=candidate
    )
