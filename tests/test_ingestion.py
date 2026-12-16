import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from src import readers
from src.extractor import extract_explicit_fields


class TestIngestion(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.root = Path(self.temp_dir.name)

        patcher = patch.object(
            readers, "RAW_DIR", self.root
        )

        patcher.start()
        self.addCleanup(patcher.stop)

    def create_file(self, name, content):
        file = self.root / name
        file.write_text(content, encoding="utf-8")
        return file

    # XML

    def test_xml_valid(self):
        file = self.create_file(
            "valid.xml",
            "<root><pagamento>"
            "<valor>100.00</valor>"
            "</pagamento></root>"
        )

        records = readers.read_xml(file)

        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["status"], "original")
        self.assertEqual(records[0]["layout"], "pagamento")

    def test_xml_recovery(self):
        file = self.create_file(
            "invalid_amp.xml",
            "<root><pagamento>"
            "<favorecido>Empresa A & B</favorecido>"
            "</pagamento></root>"
        )

        records = readers.read_xml(file)

        self.assertEqual(records[0]["status"], "recovered")
        self.assertEqual(records[0]["corrections"], 1)

    def test_xml_rejected(self):
        file = self.create_file(
            "incomplete.xml",
            "<root><pagamento><valor>100"
        )

        records = readers.read_xml(file)

        self.assertEqual(records[0]["status"], "rejected")
        self.assertIsNone(records[0]["data"])

    # TXT

    def test_txt_pipe(self):
        file = self.create_file(
            "pipe.txt",
            "10/12/2026|Empresa Teste|00000000000000|"
            "100,00|PIX|CC-TESTE-01|"
            "PAG-2099-000001|1|CONTA-TESTE"
        )

        records = readers.read_txt(file)

        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["layout"], "pipe")
        self.assertEqual(records[0]["status"], "original")
        self.assertEqual(records[0]["data"]["valor"], "100,00")

    def test_txt_pipe_recovery(self):
        file = self.create_file(
            "pipe_recovery.txt",
            "10/12/2026||Empresa Teste|00000000000000|"
            "100,00|PIX|CC-TESTE-01|"
            "PAG-2099-000001|1|CONTA-TESTE"
        )

        records = readers.read_txt(file)

        self.assertEqual(records[0]["status"], "recovered")
        self.assertEqual(records[0]["corrections"], 1)

    def test_txt_semicolon(self):
        file = self.create_file(
            "semicolon.txt",
            "PAG-2099-000001;10/12/2026;100,00;"
            "Empresa Teste;00000000000000;"
            "CC-TESTE-01;PIX;CONTA-TESTE;1"
        )

        records = readers.read_txt(file)

        self.assertEqual(records[0]["layout"], "semicolon")
        self.assertEqual(records[0]["status"], "original")
        self.assertEqual(
            records[0]["data"]["favorecido"],
            "Empresa Teste"
        )

    def test_txt_fixed_width(self):
        line = (
            "10122026"
            + "100,00".rjust(13)
            + "00000000000000"
            + "Empresa Teste".ljust(40)
            + "CC-TEST-01".ljust(10)
            + "PAG-2099-000001".ljust(14)[:14]
            + "PIX"
            + "1"
        )

        self.assertEqual(len(line), 103)

        file = self.create_file("fixed.txt", line)
        records = readers.read_txt(file)

        self.assertEqual(records[0]["layout"], "fixed_width")
        self.assertEqual(records[0]["status"], "original")
        self.assertEqual(
            records[0]["data"]["favorecido"],
            "Empresa Teste"
        )

    def test_txt_invalid(self):
        file = self.create_file(
            "invalid.txt",
            "invalid|record"
        )

        records = readers.read_txt(file)

        self.assertEqual(records[0]["status"], "rejected")

    def test_txt_footer(self):
        file = self.create_file(
            "footer.txt",
            "10/12/2026|Empresa Teste|00000000000000|"
            "100,00|PIX|CC-TESTE-01|"
            "PAG-2099-000001|1|CONTA-TESTE\n"
            "TOTAL|100,00"
        )

        records = readers.read_txt(file)

        self.assertEqual(records[1]["status"], "metadata")
        self.assertEqual(records[1]["metadata_type"], "footer")

    # XLSX

    def create_xlsx(self, rows):
        file = self.root / "test.xlsx"

        pd.DataFrame(rows).to_excel(
            file,
            index=False,
            header=False
        )

        return file

    def xlsx_header(self):
        return [
            "ID",
            "Data",
            "Valor",
            "Fornecedor",
            "CNPJ",
            "CC",
            "Forma",
            "Destino",
            "Via"
        ]

    def test_xlsx_valid(self):
        file = self.create_xlsx([
            self.xlsx_header(),
            [
                "PAG-2099-000001",
                "10/12/2026",
                100.00,
                "Empresa Teste",
                "00000000000000",
                "CC-TESTE-01",
                "PIX",
                "CONTA-TESTE",
                1
            ]
        ])

        records = readers.read_xlsx(file)

        self.assertEqual(records[0]["classification"], "header")
        self.assertEqual(records[1]["classification"], "complete")
        self.assertEqual(records[1]["data"]["valor"], 100.00)

    def test_xlsx_missing_protocol(self):
        file = self.create_xlsx([
            self.xlsx_header(),
            [
                "",
                "10/12/2026",
                100.00,
                "Empresa Teste",
                "00000000000000",
                "CC-TESTE-01",
                "PIX",
                "CONTA-TESTE",
                1
            ]
        ])

        records = readers.read_xlsx(file)

        self.assertEqual(
            records[1]["classification"],
            "missing_protocol"
        )

        self.assertIn(
            "protocolo",
            records[1]["missing_fields"]
        )

    def test_xlsx_unknown_layout(self):
        file = self.create_xlsx([
            ["Coluna desconhecida", "Outra coluna"],
            ["Teste", 100]
        ])

        records = readers.read_xlsx(file)

        self.assertTrue(
            all(r["status"] == "rejected" for r in records)
        )

    # Deterministic extraction

    def test_explicit_fields(self):
        request = {
            "text": (
                "Preciso do comprovante de R$ 1.250,50 "
                "pago via PIX em 10/12/2026."
            ),
            "channel": "chat",
            "requested_at": "2026-12-16T10:00:00"
        }

        result = extract_explicit_fields(request)

        self.assertEqual(result["amount"], "1250.50")
        self.assertEqual(result["payment_method"], "PIX")
        self.assertEqual(result["payment_date"], "2026-12-10")

    def test_relative_date(self):
        request = {
            "text": "Preciso do comprovante de ontem.",
            "channel": "chat",
            "requested_at": "2026-12-16T10:00:00"
        }

        result = extract_explicit_fields(request)

        self.assertEqual(result["payment_date"], "2026-12-15")

    def test_ambiguous_payment_method(self):
        request = {
            "text": "O pagamento foi por PIX ou TED.",
            "channel": "chat",
            "requested_at": "2026-12-16T10:00:00"
        }

        result = extract_explicit_fields(request)

        self.assertNotIn("payment_method", result)

        self.assertIn(
            "Multiple values for payment_method",
            result["extraction_issues"]
        )


if __name__ == "__main__":
    unittest.main()