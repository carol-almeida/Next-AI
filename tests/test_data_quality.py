import unittest

from datetime import date
from decimal import Decimal

from src.normalizer import (
    normalize_date,
    normalize_amount,
    normalize_cnpj,
    normalize_protocol,
    normalize_payment_method,
    normalize_beneficiary,
    normalize_record
)

from src.validator import validate_record

from src.enrichment import (
    enrich_record,
    matches_partial_cnpj
)

from src.consolidator import consolidate_payments
from src.references import normalize_name_key


class TestDataQuality(unittest.TestCase):

    def setUp(self):

        self.cnpj = "00000000000000"
        self.cost_center = "CC-TESTE-01"

        self.supplier = {
            "cnpj": self.cnpj,
            "razao_social": "Empresa Teste",
            "centro_custo_padrao": self.cost_center
        }

        self.references = {
            "suppliers_by_cnpj": {
                self.cnpj: [self.supplier]
            },
            "suppliers_by_name": {
                normalize_name_key("Empresa Teste"): [
                    self.supplier
                ]
            },
            "cost_centers": {
                self.cost_center: [
                    {"centro_custo": self.cost_center}
                ]
            }
        }

    def create_record(self, **changes):

        data = {
            "protocolo": "PAG-2026-999999",
            "data": "10/12/2026",
            "valor": "1.250,50",
            "favorecido": "Empresa Teste",
            "cnpj": self.cnpj,
            "centro_custo": self.cost_center,
            "forma": "PIX",
            "conta_destino": "000/0000/00000-0",
            "via": "1"
        }

        data.update(changes)

        return {
            "source_file": "synthetic_test.txt",
            "source_format": "txt",
            "record_index": 1,
            "layout": "pipe",
            "status": "original",
            "corrections": 0,
            "data": data
        }

    def normalized_record(self, **changes):

        return normalize_record(
            self.create_record(**changes)
        )

    def validated_record(self, **changes):

        return validate_record(
            self.normalized_record(**changes),
            self.references
        )

    # NORMALIZATION

    def test_date_formats(self):

        expected = date(2026, 12, 10)

        for value in (
            "2026-12-10",
            "10/12/2026",
            "10/12/26",
            "20261210",
            "10-dez-2026"
        ):
            with self.subTest(value=value):
                self.assertEqual(
                    normalize_date(value, "txt"),
                    expected
                )

    def test_invalid_date(self):

        with self.assertRaises(ValueError):
            normalize_date("31/02/2026", "txt")

    def test_amount_formats(self):

        expected = Decimal("1250.50")

        for value in (
            "1.250,50",
            "1250,50",
            "1250.50",
            "R$ 1.250,50"
        ):
            with self.subTest(value=value):
                self.assertEqual(
                    normalize_amount(value, "pipe"),
                    expected
                )

    def test_fixed_width_amount(self):

        self.assertEqual(
            normalize_amount("0000000125050", "fixed_width"),
            Decimal("1250.50")
        )

    def test_invalid_amount(self):

        with self.assertRaises(ValueError):
            normalize_amount("invalid", "pipe")

    def test_cnpj_normalization(self):

        self.assertEqual(
            normalize_cnpj("00.000.000/0000-00"),
            self.cnpj
        )

    def test_cnpj_character_recovery(self):

        self.assertEqual(
            normalize_cnpj("OO.000.000/0000-00"),
            self.cnpj
        )

    def test_invalid_cnpj(self):

        with self.assertRaises(ValueError):
            normalize_cnpj("123")

    def test_protocol_normalization(self):

        self.assertEqual(
            normalize_protocol("pag2026999999"),
            "PAG-2026-999999"
        )

    def test_payment_method_normalization(self):

        methods = {
            "Transferência PIX": "PIX",
            "TRANSF. TED": "TED",
            "Boleto bancário": "BOL"
        }

        for value, expected in methods.items():
            with self.subTest(value=value):
                self.assertEqual(
                    normalize_payment_method(value),
                    expected
                )

    def test_beneficiary_whitespace(self):

        self.assertEqual(
            normalize_beneficiary("  Empresa   Teste  "),
            "Empresa Teste"
        )

    def test_encoding_recovery(self):

        original = "Empresa São Teste"

        corrupted = original.encode(
            "utf-8"
        ).decode("latin-1")

        self.assertEqual(
            normalize_beneficiary(corrupted),
            original
        )

    def test_complete_record_normalization(self):

        record = self.normalized_record()

        self.assertEqual(
            record["normalization_status"],
            "complete"
        )

        self.assertEqual(
            record["data"]["valor"],
            Decimal("1250.50")
        )

        self.assertEqual(
            record["normalization_errors"],
            {}
        )

    def test_normalization_error_tracking(self):

        record = self.normalized_record(
            valor="invalid"
        )

        self.assertEqual(
            record["normalization_status"],
            "with_errors"
        )

        self.assertIn(
            "valor",
            record["normalization_errors"]
        )

        self.assertIsNone(
            record["data"]["valor"]
        )

    # VALIDATION

    def test_valid_record(self):

        record = self.validated_record()

        self.assertEqual(
            record["validation_status"],
            "valid"
        )

        self.assertEqual(
            record["validation_issues"],
            []
        )

    def test_missing_required_field(self):

        record = self.validated_record(
            protocolo=None
        )

        self.assertEqual(
            record["validation_status"],
            "with_errors"
        )

        self.assertTrue(
            any(
                issue["field"] == "protocolo"
                and issue["code"] == "missing_field"
                for issue in record["validation_issues"]
            )
        )

    def test_negative_amount_warning(self):

        record = self.validated_record(
            valor="-100,00"
        )

        self.assertEqual(
            record["validation_status"],
            "with_warnings"
        )

        self.assertTrue(
            any(
                issue["code"] == "negative_amount"
                for issue in record["validation_issues"]
            )
        )

    def test_unknown_cost_center(self):

        record = self.validated_record(
            centro_custo="CC-UNKNOWN-99"
        )

        self.assertEqual(
            record["validation_status"],
            "with_errors"
        )

        self.assertTrue(
            any(
                issue["code"] == "unknown_cost_center"
                for issue in record["validation_issues"]
            )
        )

    def test_unknown_supplier_cnpj(self):

        record = self.validated_record(
            cnpj="11111111111111"
        )

        self.assertEqual(
            record["validation_status"],
            "with_errors"
        )

        self.assertTrue(
            any(
                issue["code"] == "unknown_supplier_cnpj"
                for issue in record["validation_issues"]
            )
        )

    # ENRICHMENT

    def test_missing_cnpj_recovery(self):

        original = self.normalized_record(
            cnpj=None
        )

        enriched = enrich_record(
            original,
            self.references
        )

        self.assertEqual(
            enriched["data"]["cnpj"],
            self.cnpj
        )

        self.assertIn(
            "cnpj",
            enriched["enrichment_changes"]
        )

        self.assertNotIn(
            "cnpj",
            enriched["missing_fields"]
        )

        self.assertIsNone(
            original["data"]["cnpj"]
        )

    def test_partial_cnpj_matching(self):

        self.assertTrue(
            matches_partial_cnpj(
                "1234567890123",
                "12345678901234"
            )
        )

        self.assertFalse(
            matches_partial_cnpj(
                "9999999999999",
                "12345678901234"
            )
        )

    def test_missing_cost_center_recovery(self):

        original = self.normalized_record(
            centro_custo=None
        )

        enriched = enrich_record(
            original,
            self.references
        )

        self.assertEqual(
            enriched["data"]["centro_custo"],
            self.cost_center
        )

        self.assertIn(
            "centro_custo",
            enriched["enrichment_changes"]
        )

    def test_cost_center_prefix_recovery(self):

        original = self.normalized_record(
            centro_custo="TESTE-01"
        )

        enriched = enrich_record(
            original,
            self.references
        )

        self.assertEqual(
            enriched["data"]["centro_custo"],
            self.cost_center
        )

    def test_conflicting_cnpj_not_recovered(self):

        original = self.normalized_record(
            cnpj="9999999999999"
        )

        enriched = enrich_record(
            original,
            self.references
        )

        self.assertEqual(
            enriched["supplier_status"],
            "conflict"
        )

        self.assertIsNone(
            enriched["data"]["cnpj"]
        )

        self.assertNotIn(
            "cnpj",
            enriched["enrichment_changes"]
        )

    # CONSOLIDATION

    def test_duplicate_receipts_consolidation(self):

        first = self.validated_record()
        second = self.validated_record()

        second["record_index"] = 2

        results = list(
            consolidate_payments(
                [first, second],
                self.references
            )
        )

        self.assertEqual(len(results), 1)

        self.assertEqual(
            results[0]["consolidation_status"],
            "consolidated"
        )

        self.assertEqual(
            results[0]["group_size"],
            2
        )

    def test_second_copy_priority(self):

        first = self.validated_record(via="1")
        second = self.validated_record(via="2")

        results = list(
            consolidate_payments(
                [first, second],
                self.references
            )
        )

        self.assertEqual(len(results), 1)

        self.assertEqual(
            results[0]["data"]["via"],
            2
        )

    def test_identity_conflict(self):

        first = self.validated_record(
            valor="100,00"
        )

        second = self.validated_record(
            valor="200,00"
        )

        results = list(
            consolidate_payments(
                [first, second],
                self.references
            )
        )

        self.assertEqual(
            results[0]["consolidation_status"],
            "conflict"
        )

        self.assertIn(
            "valor",
            results[0]["identity_conflicts"]
        )

    def test_missing_protocol_not_grouped(self):

        first = self.validated_record(
            protocolo=None
        )

        second = self.validated_record(
            protocolo=None
        )

        results = list(
            consolidate_payments(
                [first, second],
                self.references
            )
        )

        self.assertEqual(len(results), 2)

        self.assertTrue(
            all(
                record["consolidation_status"]
                == "missing_protocol"
                for record in results
            )
        )


if __name__ == "__main__":
    unittest.main()