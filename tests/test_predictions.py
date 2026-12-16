import csv
import unittest
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]

PREDICTIONS_PATH = ROOT_DIR / "outputs" / "predicoes.csv"

TRAINING_PATH = (
    ROOT_DIR / "data" / "raw" / "treino" / "respostas_treino.csv"
)

EXPECTED_COLUMNS = [
    "id_pedido",
    "acao",
    "protocolo",
    "arquivo",
    "justificativa",
    "resposta_rascunho"
]

ALLOWED_ACTIONS = {
    "enviar",
    "pedir_informacao",
    "escalar"
}


class TestPredictions(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        with PREDICTIONS_PATH.open(
            encoding="utf-8-sig",
            newline=""
        ) as source:

            reader = csv.DictReader(source)

            cls.columns = reader.fieldnames
            cls.rows = list(reader)

    def test_expected_columns(self):

        self.assertEqual(
            self.columns,
            EXPECTED_COLUMNS
        )

    def test_expected_row_count(self):

        self.assertEqual(len(self.rows), 7800)

    def test_unique_request_ids(self):

        ids = [
            row["id_pedido"]
            for row in self.rows
        ]

        self.assertEqual(len(ids), len(set(ids)))

    def test_request_ids_not_empty(self):

        for row in self.rows:

            self.assertTrue(
                row["id_pedido"].strip()
            )

    def test_allowed_actions(self):

        for row in self.rows:

            self.assertIn(
                row["acao"],
                ALLOWED_ACTIONS
            )

    def test_justifications_not_empty(self):

        for row in self.rows:

            self.assertTrue(
                row["justificativa"].strip(),
                row["id_pedido"]
            )

    def test_responses_not_empty(self):

        for row in self.rows:

            self.assertTrue(
                row["resposta_rascunho"].strip(),
                row["id_pedido"]
            )

    def test_send_requires_payment_reference(self):

        for row in self.rows:

            if row["acao"] == "enviar":

                self.assertTrue(
                    row["protocolo"].strip(),
                    row["id_pedido"]
                )

                self.assertTrue(
                    row["arquivo"].strip(),
                    row["id_pedido"]
                )

    def test_non_send_has_no_payment_reference(self):

        for row in self.rows:

            if row["acao"] != "enviar":

                self.assertFalse(
                    row["protocolo"].strip(),
                    row["id_pedido"]
                )

                self.assertFalse(
                    row["arquivo"].strip(),
                    row["id_pedido"]
                )

    def test_training_requests_excluded(self):

        if not TRAINING_PATH.exists():

            self.skipTest(
                "Original training dataset not available"
            )

        with TRAINING_PATH.open(
            encoding="utf-8-sig",
            newline=""
        ) as source:

            training_rows = list(
                csv.DictReader(source)
            )

        training_ids = {
            row["id_pedido"]
            for row in training_rows
        }

        prediction_ids = {
            row["id_pedido"]
            for row in self.rows
        }

        self.assertEqual(len(training_rows), 200)
        self.assertEqual(len(training_ids), 200)

        self.assertTrue(
            prediction_ids.isdisjoint(training_ids)
        )


if __name__ == "__main__":
    unittest.main()