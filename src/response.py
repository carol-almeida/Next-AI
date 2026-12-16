from datetime import date
from decimal import Decimal


def format_date(value):

    return date.fromisoformat(value).strftime(
        "%d/%m/%Y"
    )


def format_amount(cents):

    amount = Decimal(cents) / Decimal(100)

    formatted = f"{amount:,.2f}"

    formatted = (
        formatted.replace(",", "X")
        .replace(".", ",")
        .replace("X", ".")
    )

    return f"R$ {formatted}"


def generate_response(decision):

    action = decision["action"]

    # Authorized receipt

    if action == "enviar":

        payment = decision["selected_payment"]

        supplier = payment["favorecido"]

        payment_date = format_date(
            payment["data"]
        )

        amount = format_amount(
            payment["valor_centavos"]
        )

        return (
            f"Olá! Segue o comprovante do pagamento "
            f"para {supplier}, realizado em "
            f"{payment_date}, no valor de {amount}."
        )

    # Request additional information

    if action == "pedir_informacao":

        missing = (
            decision.get("missing_information")
            or "data ou valor do pagamento"
        )

        return (
            f"Olá! Poderia informar {missing}? "
            "Assim conseguiremos identificar "
            "o comprovante correto."
        )

    # Human escalation

    if action == "escalar":

        return (
            "Olá! Sua solicitação será encaminhada "
            "para análise do time financeiro, "
            "que retornará assim que possível."
        )

    raise ValueError(
        f"Unknown action: {action}"
    )