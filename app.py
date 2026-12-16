from pathlib import Path
from collections import Counter
from datetime import datetime
from uuid import uuid4
from google.genai.errors import ServerError

from flask import Flask, render_template, request, jsonify

from src.agent import FinancialAgent
from src.interpreter import get_cached_interpretations
from src.request_reader import read_all_requests
from src.search import create_search_connection
from src.storage import (
    create_results_connection,
    get_request_actions,
    get_request_result,
    get_result_summary,
    list_request_results,
    save_request_result
)


BASE_DIR = Path(__file__).resolve().parent

app = Flask(__name__)

# Load available requests
REQUESTS = {
    item["request_id"]: item
    for item in read_all_requests()
}

# Ensure the result-persistence migration runs without changing payments.
_results_connection = create_results_connection()
_results_connection.close()


def public_result(result):
    """Return only the information needed by the interface."""

    decision = result["decision"]
    payment = decision["selected_payment"]

    return {
        "request_id": result["request_id"],
        "channel": result["channel"],
        "area": result["requester"].get("official_area"),
        "action": decision["action"],
        "reason": decision["reason"],
        "rule": decision["rule"],
        "response": result["response"],
        "candidate_count": result["search"]["candidate_count"],
        "interpretation": result["interpretation"],
        "criteria": result["search"]["criteria"],
        "search_trace": {
            "strategy": result["search"].get("search_strategy", "exact"),
            "supplier_recovery": result["search"].get("supplier_recovery", {})
        },
        "processing_time": result["processing_time"],
        "payment": {
            "protocol": payment["protocolo"],
            "supplier": payment["favorecido"],
            "date": payment["data"],
            "amount_cents": payment["valor_centavos"],
            "source_file": Path(payment["source_file"]).name
        } if payment and decision["action"] == "enviar" else None
    }


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/dashboard")
def dashboard():
    """Return operational indicators."""

    connection = create_search_connection()

    try:
        total_payments = connection.execute(
            "SELECT COUNT(*) FROM payments"
        ).fetchone()[0]

        validation = {
            row[0]: row[1]
            for row in connection.execute("""
                SELECT validation_status, COUNT(*)
                FROM payments
                GROUP BY validation_status
            """)
        }

        consolidation = {
            row[0]: row[1]
            for row in connection.execute("""
                SELECT consolidation_status, COUNT(*)
                FROM payments
                GROUP BY consolidation_status
            """)
        }

    finally:
        connection.close()

    channels = Counter(
        item["channel"] for item in REQUESTS.values()
    )

    result_summary = get_result_summary()
    decisions = Counter(result_summary["decisions"])
    processed = result_summary["processed"]

    authorized_rate = (
        round(decisions["enviar"] / processed * 100, 2)
        if processed else None
    )

    return jsonify({
        "total_requests": len(REQUESTS),
        "total_payments": total_payments,
        "processed_requests": processed,
        "authorized_rate": authorized_rate,
        "channels": dict(channels),
        "decisions": dict(decisions),
        "validation": validation,
        "consolidation": consolidation,
        "quality": {
            "original_records": 150000,
            "extracted_records": 149927,
            "extraction_rate": 99.95,
            "recovered_fields": 4436,
            "valid_before": 135284,
            "valid_after": 139502,
            "additional_valid": 4218,
            "redundant_records": 1840,
            "review_required": 298
        }
    })


@app.get("/api/requests")
def get_requests():
    """Return the request queue."""

    items = []

    actions = get_request_actions()

    for request_id, item in REQUESTS.items():

        items.append({
            "request_id": request_id,
            "channel": item["channel"],
            "requested_at": item["requested_at"],
            "requester": item["requester_name"],
            "status": actions.get(request_id, "pendente")
        })

    return jsonify(items)


@app.get("/api/requests/<request_id>")
def get_request(request_id):
    """Return a specific request."""

    item = REQUESTS.get(request_id)

    if item is None:
        return jsonify({
            "error": "Solicitação não encontrada."
        }), 404

    return jsonify({
        "request_id": request_id,
        "channel": item["channel"],
        "requester": item["requester_name"],
        "text": item["text"],
        "result": get_request_result(request_id)
    })


@app.post("/api/process")
def process_request():
    """Process an existing request."""

    payload = request.get_json(silent=True) or {}
    request_id = payload.get("request_id")

    if request_id not in REQUESTS:
        return jsonify({
            "error": "Solicitação não encontrada."
        }), 404

    persisted = get_request_result(request_id)

    if persisted is not None:
        return jsonify(persisted)

    try:
        with FinancialAgent() as agent:
            result = agent.process_request(
                REQUESTS[request_id]
            )

        result = save_request_result(
            public_result(result),
            is_simulation=False
        )

        return jsonify(result)

    except Exception:
        app.logger.exception("Request processing failed")

        return jsonify({
            "error": "Não foi possível processar a solicitação."
        }), 500


@app.get("/api/requesters")
def get_requesters():
    """Return available requester identities for simulations."""

    requesters = {}

    for item in REQUESTS.values():
        email = item.get("requester_email")

        if email:
            requesters[email] = {
                "name": item["requester_name"],
                "email": email,
                "area": item.get("declared_area")
            }

    return jsonify(
        sorted(
            requesters.values(),
            key=lambda item: item["name"]
        )
    )


@app.post("/api/chat")
def chat():
    """Process a new simulated request."""

    payload = request.get_json(silent=True) or {}

    text = str(payload.get("text") or "").strip()
    email = payload.get("email")

    if not text:
        return jsonify({
            "error": "Informe uma solicitação."
        }), 400

    original_request = next(
        (
            item for item in REQUESTS.values()
            if email and item.get("requester_email") == email
        ),
        None
    )

    if original_request is None:
        return jsonify({
            "error": "Selecione um solicitante válido."
        }), 400

    simulated_request = {
        **original_request,
        "request_id": f"SIM-{uuid4().hex[:8].upper()}",
        "channel": "simulacao",
        "requested_at": datetime.now().astimezone().isoformat(),
        "subject": None,
        "text": text
    }

    try:
        with FinancialAgent() as agent:
            result = agent.process_request(simulated_request)

        result = save_request_result(
            public_result(result),
            is_simulation=True
        )

        return jsonify(result)

    except ServerError as error:
        app.logger.exception("AI service failed")

        if error.code == 503:
            return jsonify({
                "error": (
                    "O serviço de inteligência artificial está "
                    "temporariamente indisponível. "
                    "Tente novamente em alguns instantes. "
                    "Os resultados já processados permanecem "
                    "disponíveis para consulta."
                )
            }), 503

        return jsonify({
            "error": "Não foi possível consultar o serviço de IA."
        }), 502

    except Exception:
        app.logger.exception("Simulation failed")

        return jsonify({
            "error": "Não foi possível processar a simulação."
        }), 500

@app.post("/api/demo")
def demo():
    """Persist and validate demonstration scenarios from cache only."""

    demo_ids = [
        "PED-4785",
        "PED-5610",
        "PED-0866",
        "PED-2748",
        "PED-6333"
    ]

    expected_actions = {
        "PED-4785": "pedir_informacao",
        "PED-5610": "enviar",
        "PED-0866": "enviar",
        "PED-2748": "enviar",
        "PED-6333": "escalar"
    }

    try:
        demo_requests = [
            REQUESTS[request_id]
            for request_id in demo_ids
        ]

        missing_requests = [
            item for item in demo_requests
            if get_request_result(item["request_id"]) is None
        ]

        if missing_requests:

            with FinancialAgent() as agent:
                interpretations = get_cached_interpretations(
                    demo_requests,
                    agent.controller
                )

                if interpretations is None:
                    return jsonify({
                        "error": (
                            "A demonstração não foi carregada porque "
                            "as interpretações não estão no cache local. "
                            "Nenhuma chamada à API Gemini foi realizada."
                        )
                    }), 409

                interpretations_by_id = {
                    item["request_id"]: item
                    for item in interpretations
                }

                for item in missing_requests:
                    result = agent.process_request(
                        item,
                        interpretation=interpretations_by_id[
                            item["request_id"]
                        ]
                    )

                    save_request_result(
                        public_result(result),
                        is_simulation=False
                    )

        stored = {
            request_id: get_request_result(request_id)
            for request_id in demo_ids
        }

        scenarios = [
            {
                "request_id": request_id,
                "expected_action": expected_actions[request_id],
                "actual_action": stored[request_id]["action"],
                "valid": (
                    stored[request_id]["action"]
                    == expected_actions[request_id]
                )
            }
            for request_id in demo_ids
        ]

        if not all(item["valid"] for item in scenarios):
            return jsonify({
                "error": "A validação da demonstração encontrou divergências.",
                "scenarios": scenarios
            }), 409

        return jsonify({
            "message": "Demonstração validada e persistida.",
            "processed": len(missing_requests),
            "already_persisted": len(demo_requests) - len(missing_requests),
            "scenarios": scenarios
        })

    except Exception:
        app.logger.exception("Demo loading failed")

        return jsonify({
            "error": "Não foi possível carregar a demonstração."
        }), 500


@app.get("/api/audit")
def audit():
    """Return the decision history."""

    include_simulations = request.args.get(
        "include_simulations"
    ) == "1"

    return jsonify(
        list_request_results(
            include_simulations=include_simulations
        )
    )


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
