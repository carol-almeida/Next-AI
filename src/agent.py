from pathlib import Path
from time import perf_counter

from src.references import load_references
from src.requester import identify_requester
from src.ai_control import AIController
from src.interpreter import interpret_batch
from src.extractor import (
    extract_explicit_fields,
    reconcile_interpretation
)
from src.request_validator import validate_interpretation
from src.search import (
    create_search_connection,
    search_payments
)
from src.decision import decide_request
from src.response import generate_response


class FinancialAgent:

    def __init__(self):

        self.references = load_references()
        self.controller = AIController()
        self.connection = create_search_connection()

    def process_request(
        self,
        request,
        interpretation=None
    ):

        started_at = perf_counter()

        # Requester identification

        requester = identify_requester(
            request,
            self.references
        )

        # AI interpretation

        if interpretation is None:

            interpretation = interpret_batch(
                [request],
                self.controller
            )[0]

        # Deterministic extraction

        extracted = extract_explicit_fields(
            request
        )

        interpretation = reconcile_interpretation(
            interpretation,
            extracted
        )

        # Interpretation validation

        interpretation = validate_interpretation(
            interpretation,
            request
        )

        # Payment search

        search_result = search_payments(
            interpretation,
            self.connection,
            self.references
        )

        # Decision engine

        decision = decide_request(
            requester,
            interpretation,
            search_result,
            self.references
        )

        # Response generation

        response = generate_response(decision)

        payment = decision["selected_payment"]

        elapsed = round(
            perf_counter() - started_at,
            4
        )

        return {
            "request_id": request["request_id"],
            "channel": request["channel"],
            "requested_at": request["requested_at"],
            "requester": requester,
            "interpretation": interpretation,
            "search": search_result,
            "decision": decision,
            "response": response,
            "processing_time": elapsed,
            "prediction": {
                "id_pedido": request["request_id"],
                "acao": decision["action"],
                "protocolo": (
                    payment["protocolo"]
                    if payment else ""
                ),
                "arquivo": (
                    Path(payment["source_file"]).name
                    if payment else ""
                ),
                "motivo": decision["reason"],
                "resposta": response
            }
        }

    def process_batch(
        self,
        requests,
        interpretations=None
    ):

        if not requests:
            return []

        if interpretations is None:

            interpretations = interpret_batch(
                requests,
                self.controller
            )

        interpretations_by_id = {
            item["request_id"]: item
            for item in interpretations
        }

        results = []

        for request in requests:

            interpretation = interpretations_by_id[
                request["request_id"]
            ]

            result = self.process_request(
                request,
                interpretation
            )

            results.append(result)

        return results

    def close(self):

        self.connection.close()
        self.controller.close()

    def __enter__(self):

        return self

    def __exit__(
        self,
        exc_type,
        exc_value,
        traceback
    ):

        self.close()
