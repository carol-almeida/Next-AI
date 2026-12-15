import json
import sqlite3

from pathlib import Path

from src.references import normalize_name_key


BASE_DIR = Path(__file__).resolve().parents[1]

DATABASE_PATH = (
    BASE_DIR
    / "data"
    / "processed"
    / "payments.db"
)


def serialize_record(record: dict) -> str:

    return json.dumps(
        record,
        ensure_ascii=False,
        default=str
    )


def initialize_database(connection):

    connection.executescript("""
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY,

            protocolo TEXT,
            data TEXT,
            valor_centavos INTEGER,
            favorecido TEXT,
            supplier_key TEXT,
            registered_supplier_key TEXT,
            cnpj TEXT,
            centro_custo TEXT,
            forma TEXT,
            via INTEGER,

            source_file TEXT,
            source_sheet TEXT,
            record_index INTEGER,

            validation_status TEXT,
            consolidation_status TEXT,

            record_json TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_protocol
        ON payments(protocolo);

        CREATE INDEX IF NOT EXISTS idx_cnpj
        ON payments(cnpj);

        CREATE INDEX IF NOT EXISTS idx_supplier
        ON payments(supplier_key);

        CREATE INDEX IF NOT EXISTS idx_registered_supplier
        ON payments(registered_supplier_key);

        CREATE INDEX IF NOT EXISTS idx_payment_date
        ON payments(data);

        CREATE INDEX IF NOT EXISTS idx_amount
        ON payments(valor_centavos);

        CREATE INDEX IF NOT EXISTS idx_cost_center
        ON payments(centro_custo);
    """)


def prepare_payment(record: dict) -> tuple:

    data = record["data"]

    payment_date = data.get("data")
    amount = data.get("valor")

    amount_cents = (
        int(amount * 100)
        if amount is not None
        else None
    )

    return (
        data.get("protocolo"),

        payment_date.isoformat()
        if payment_date is not None
        else None,

        amount_cents,

        data.get("favorecido"),

        normalize_name_key(
            data.get("favorecido")
        ),

        normalize_name_key(
            record.get("registered_supplier_name")
        ),

        data.get("cnpj"),
        data.get("centro_custo"),
        data.get("forma"),
        data.get("via"),

        record["source_file"],
        record.get("source_sheet"),
        record["record_index"],

        record["validation_status"],
        record["consolidation_status"],

        serialize_record(record)
    )


def save_payments(
    records,
    database_path: Path = DATABASE_PATH
) -> int:

    database_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temporary_path = database_path.with_suffix(".tmp")

    if temporary_path.exists():
        temporary_path.unlink()

    connection = sqlite3.connect(temporary_path)

    total = 0

    try:

        initialize_database(connection)

        query = """
            INSERT INTO payments (
                protocolo,
                data,
                valor_centavos,
                favorecido,
                supplier_key,
                registered_supplier_key,
                cnpj,
                centro_custo,
                forma,
                via,
                source_file,
                source_sheet,
                record_index,
                validation_status,
                consolidation_status,
                record_json
            )
            VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?, ?, ?
            )
        """

        batch = []

        for record in records:

            batch.append(
                prepare_payment(record)
            )

            total += 1

            if len(batch) >= 5000:

                connection.executemany(
                    query,
                    batch
                )

                batch.clear()

        if batch:

            connection.executemany(
                query,
                batch
            )

        connection.commit()

    finally:

        connection.close()

    temporary_path.replace(database_path)

    return total