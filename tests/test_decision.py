import unittest

from src.decision import decide_request
from src.requester import identify_requester
from src.search import PAYROLL_COST_CENTER


class TestDecision(unittest.TestCase):

    def setUp(self):

        self.employee = {
            "nome": "Pessoa Teste",
            "email": "teste@example.com",
            "area": "Comercial"
        }

        self.references = {
            "requesters_by_email": {
                "teste@example.com": [self.employee]
            },
            "requesters_by_slack": {
                "U-TESTE": [self.employee]
            },
            "cost_centers": {
                "CC-TESTE-01": [
                    {"area_dona": "Comercial"}
                ]
            }
        }

        self.requester = {
            "identification_status": "identified",
            "official_area": "Comercial"
        }

        self.interpretation = {
            "interpretation_status": "valid",
            "extraction_conflicts": [],
            "extraction_issues": [],
            "is_payroll": False,
            "payment_date": "2026-12-10",
            "amount_cents": 125050,
            "amount_is_approximate": False
        }

        self.candidate = {
            "protocolo": "PAG-2026-999999",
            "favorecido": "Empresa Teste",
            "data": "2026-12-10",
            "valor_centavos": 125050,
            "centro_custo": "CC-TESTE-01",
            "validation_status": "valid",
            "consolidation_status": "single"
        }

        self.search_result = {
            "search_status": "unique_match",
            "candidate_count": 1,
            "candidates": [self.candidate]
        }

    def decide(self):

        return decide_request(
            self.requester,
            self.interpretation,
            self.search_result,
            self.references
        )

    # REQUESTER IDENTIFICATION

    def test_email_identification(self):

        result = identify_requester(
            {
                "channel": "email",
                "requester_email": "teste@example.com"
            },
            self.references
        )

        self.assertEqual(
            result["identification_status"],
            "identified"
        )

        self.assertEqual(
            result["official_area"],
            "Comercial"
        )

    def test_csv_identification(self):

        result = identify_requester(
            {
                "channel": "csv",
                "requester_email": "teste@example.com"
            },
            self.references
        )

        self.assertEqual(
            result["identification_status"],
            "identified"
        )

    def test_slack_identification(self):

        result = identify_requester(
            {
                "channel": "slack",
                "requester_slack_id": "U-TESTE"
            },
            self.references
        )

        self.assertEqual(
            result["identification_status"],
            "identified"
        )

        self.assertEqual(
            result["identification_method"],
            "slack_id"
        )

    def test_unknown_requester(self):

        result = identify_requester(
            {
                "channel": "email",
                "requester_email": "unknown@example.com"
            },
            self.references
        )

        self.assertEqual(
            result["identification_status"],
            "unknown"
        )

    def test_ambiguous_requester(self):

        self.references["requesters_by_email"][
            "teste@example.com"
        ].append(self.employee.copy())

        result = identify_requester(
            {
                "channel": "email",
                "requester_email": "teste@example.com"
            },
            self.references
        )

        self.assertEqual(
            result["identification_status"],
            "ambiguous"
        )

    def test_declared_area_conflict(self):

        result = identify_requester(
            {
                "channel": "email",
                "requester_email": "teste@example.com",
                "declared_area": "Finanças"
            },
            self.references
        )

        self.assertEqual(
            result["identification_status"],
            "conflict"
        )

        self.assertEqual(
            result["official_area"],
            "Comercial"
        )

    # ACCESS CONTROL

    def test_authorized_payment(self):

        result = self.decide()

        self.assertEqual(result["action"], "enviar")
        self.assertEqual(result["rule"], 2)

        self.assertEqual(
            result["selected_payment"],
            self.candidate
        )

    def test_unauthorized_cost_center(self):

        self.requester["official_area"] = "Marketing"

        result = self.decide()

        self.assertEqual(result["action"], "escalar")
        self.assertEqual(result["rule"], 2)

    def test_unknown_cost_center(self):

        self.candidate["centro_custo"] = "CC-UNKNOWN-99"

        result = self.decide()

        self.assertEqual(result["action"], "escalar")
        self.assertEqual(result["rule"], 2)

    def test_ambiguous_cost_center(self):

        self.references["cost_centers"][
            "CC-TESTE-01"
        ].append({"area_dona": "Marketing"})

        result = self.decide()

        self.assertEqual(result["action"], "escalar")
        self.assertEqual(result["rule"], 2)

    def test_payroll_request_denied(self):

        self.interpretation["is_payroll"] = True

        result = self.decide()

        self.assertEqual(result["action"], "escalar")
        self.assertEqual(result["rule"], 1)

    def test_payroll_candidate_denied(self):

        self.candidate["centro_custo"] = PAYROLL_COST_CENTER

        result = self.decide()

        self.assertEqual(result["action"], "escalar")
        self.assertEqual(result["rule"], 1)

    def test_payroll_authorized_areas(self):

        self.candidate["centro_custo"] = PAYROLL_COST_CENTER
        self.interpretation["is_payroll"] = True

        for area in ("RH", "Finanças"):

            with self.subTest(area=area):

                self.requester["official_area"] = area

                result = self.decide()

                self.assertEqual(result["action"], "enviar")
                self.assertEqual(result["rule"], 1)

    def test_unidentified_requester_escalation(self):

        for status in ("unknown", "ambiguous", "conflict"):

            with self.subTest(status=status):

                self.requester[
                    "identification_status"
                ] = status

                result = self.decide()

                self.assertEqual(
                    result["action"],
                    "escalar"
                )

                self.assertIsNone(
                    result["selected_payment"]
                )

    # INTERPRETATION RELIABILITY

    def test_invalid_interpretation(self):

        self.interpretation[
            "interpretation_status"
        ] = "invalid"

        self.assertEqual(
            self.decide()["action"],
            "escalar"
        )

    def test_extraction_conflict(self):

        self.interpretation["extraction_conflicts"] = [
            {
                "field": "amount",
                "ai_value": "100.00",
                "deterministic_value": "200.00"
            }
        ]

        self.assertEqual(
            self.decide()["action"],
            "escalar"
        )

    def test_extraction_issues(self):

        self.interpretation["extraction_issues"] = [
            "Multiple values for payment_method"
        ]

        self.assertEqual(
            self.decide()["action"],
            "escalar"
        )

    # SEARCH RESULTS

    def test_insufficient_information(self):

        self.search_result["search_status"] = (
            "insufficient_information"
        )

        result = self.decide()

        self.assertEqual(
            result["action"],
            "pedir_informacao"
        )

        self.assertEqual(result["rule"], 6)
        self.assertIsNone(result["selected_payment"])

    def test_no_matching_payment(self):

        self.search_result["search_status"] = "no_match"

        result = self.decide()

        self.assertEqual(result["action"], "escalar")
        self.assertEqual(result["rule"], 5)

    def test_multiple_matches(self):

        self.search_result["search_status"] = (
            "multiple_matches"
        )

        self.interpretation["payment_date"] = None

        result = self.decide()

        self.assertEqual(
            result["action"],
            "pedir_informacao"
        )

        self.assertEqual(result["rule"], 3)

        self.assertEqual(
            result["missing_information"],
            "data exata do pagamento"
        )

        self.assertIsNone(result["selected_payment"])

    def test_unknown_search_status(self):

        self.search_result["search_status"] = "unexpected"

        self.assertEqual(
            self.decide()["action"],
            "escalar"
        )

    # PAYMENT INTEGRITY

    def test_payment_validation_errors(self):

        self.candidate["validation_status"] = "with_errors"

        self.assertEqual(
            self.decide()["action"],
            "escalar"
        )

    def test_consolidation_conflicts(self):

        for status in (
            "conflict",
            "review_required",
            "missing_protocol"
        ):

            with self.subTest(status=status):

                self.candidate[
                    "consolidation_status"
                ] = status

                self.assertEqual(
                    self.decide()["action"],
                    "escalar"
                )

    def test_missing_protocol(self):

        self.candidate["protocolo"] = None

        self.assertEqual(
            self.decide()["action"],
            "escalar"
        )

    def test_missing_required_response_fields(self):

        for field in (
            "favorecido",
            "data",
            "valor_centavos"
        ):

            with self.subTest(field=field):

                original = self.candidate[field]
                self.candidate[field] = None

                try:

                    self.assertEqual(
                        self.decide()["action"],
                        "escalar"
                    )

                finally:

                    self.candidate[field] = original

    # APPROXIMATE AMOUNT AND SUPPLIER RECOVERY

    def test_approximate_amount_requires_confirmation(self):

        self.interpretation["amount_is_approximate"] = True

        result = self.decide()

        self.assertEqual(
            result["action"],
            "pedir_informacao"
        )

        self.assertEqual(result["rule"], 6)

        self.assertEqual(
            result["missing_information"],
            "valor exato do pagamento"
        )

    def add_recovery_evidence(self):

        self.interpretation["amount_is_approximate"] = True

        self.search_result["supplier_recovery"] = {
            "strategy": "recovered_identity_confirmed",
            "same_supplier_date_candidate_count": 1,
            "evidence": [
                "exact_payment_date",
                "approximate_amount_within_5_percent"
            ]
        }

    def test_supplier_recovery_with_sufficient_evidence(self):

        self.add_recovery_evidence()

        result = self.decide()

        self.assertEqual(result["action"], "enviar")
        self.assertEqual(result["rule"], 2)

    def test_supplier_recovery_without_exact_date(self):

        self.add_recovery_evidence()

        self.search_result["supplier_recovery"][
            "evidence"
        ] = ["approximate_amount_within_5_percent"]

        self.assertEqual(
            self.decide()["action"],
            "pedir_informacao"
        )

    def test_supplier_recovery_multiple_payments(self):

        self.add_recovery_evidence()

        self.search_result["supplier_recovery"][
            "same_supplier_date_candidate_count"
        ] = 2

        self.assertEqual(
            self.decide()["action"],
            "pedir_informacao"
        )

    def test_supplier_recovery_does_not_override_permission(self):

        self.add_recovery_evidence()

        self.requester["official_area"] = "Marketing"

        result = self.decide()

        self.assertEqual(result["action"], "escalar")
        self.assertEqual(result["rule"], 2)


if __name__ == "__main__":
    unittest.main()