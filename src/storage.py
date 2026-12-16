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


def initialize_results_database(connection):
    """Create the persistent, sanitized decision store."""

    connection.executescript("""
        CREATE TABLE IF NOT EXISTS request_results (
            request_id TEXT PRIMARY KEY,
            is_simulation INTEGER NOT NULL DEFAULT 0,
            channel TEXT NOT NULL,
            area TEXT,
            interpretation_json TEXT NOT NULL,
            criteria_json TEXT NOT NULL,
            candidate_count INTEGER NOT NULL,
            action TEXT NOT NULL,
            rule INTEGER,
            reason TEXT NOT NULL,
            protocol TEXT,
            source_file TEXT,
            payment_json TEXT,
            search_trace_json TEXT,
            response TEXT NOT NULL,
            processing_time REAL,
            processed_at TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_request_results_official
        ON request_results(is_simulation, processed_at);

        CREATE INDEX IF NOT EXISTS idx_request_results_action
        ON request_results(action);
    """)

    # Additive migration for databases created before the search trace existed.
    # Existing decisions remain untouched; only subsequent decisions receive it.
    columns = {
        row["name"]
        for row in connection.execute("PRAGMA table_info(request_results)")
    }
    if "search_trace_json" not in columns:
        connection.execute(
            "ALTER TABLE request_results ADD COLUMN search_trace_json TEXT"
        )


def create_results_connection():
    """Open the existing SQLite database for result persistence."""

    connection = sqlite3.connect(DATABASE_PATH, timeout=30)
    connection.row_factory = sqlite3.Row
    initialize_results_database(connection)
    connection.commit()

    return connection


def _deserialize_result(row):
    if row is None:
        return None

    return {
        "request_id": row["request_id"],
        "is_simulation": bool(row["is_simulation"]),
        "channel": row["channel"],
        "area": row["area"],
        "action": row["action"],
        "reason": row["reason"],
        "rule": row["rule"],
        "response": row["response"],
        "candidate_count": row["candidate_count"],
        "interpretation": json.loads(row["interpretation_json"]),
        "criteria": json.loads(row["criteria_json"]),
        "processing_time": row["processing_time"],
        "processed_at": row["processed_at"],
        "payment": json.loads(row["payment_json"]) if row["payment_json"] else None,
        "search_trace": (
            json.loads(row["search_trace_json"])
            if row["search_trace_json"] else {}
        )
    }


def save_request_result(
    result: dict,
    is_simulation: bool,
    replace: bool = False
) -> dict:
    """Persist a sanitized result, optionally replacing an approved reprocess."""

    payment = result.get("payment")
    processed_at = result.get("processed_at")

    if processed_at is None:
        from datetime import datetime

        processed_at = datetime.now().astimezone().isoformat()

    connection = create_results_connection()

    conflict_clause = (
        """
        ON CONFLICT(request_id) DO UPDATE SET
            is_simulation = excluded.is_simulation,
            channel = excluded.channel,
            area = excluded.area,
            interpretation_json = excluded.interpretation_json,
            criteria_json = excluded.criteria_json,
            candidate_count = excluded.candidate_count,
            action = excluded.action,
            rule = excluded.rule,
            reason = excluded.reason,
            protocol = excluded.protocol,
            source_file = excluded.source_file,
            payment_json = excluded.payment_json,
            search_trace_json = excluded.search_trace_json,
            response = excluded.response,
            processing_time = excluded.processing_time,
            processed_at = excluded.processed_at
        """
        if replace else "ON CONFLICT(request_id) DO NOTHING"
    )

    try:
        connection.execute("""
            INSERT INTO request_results (
                request_id, is_simulation, channel, area,
                interpretation_json, criteria_json, candidate_count,
                action, rule, reason, protocol, source_file,
                payment_json, search_trace_json, response, processing_time, processed_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """ + conflict_clause, (
            result["request_id"], int(is_simulation), result["channel"],
            result.get("area"),
            json.dumps(result.get("interpretation", {}), ensure_ascii=False),
            json.dumps(result.get("criteria", []), ensure_ascii=False),
            result.get("candidate_count", 0), result["action"], result.get("rule"),
            result["reason"], payment.get("protocol") if payment else None,
            payment.get("source_file") if payment else None,
            json.dumps(payment, ensure_ascii=False) if payment else None,
            json.dumps(result.get("search_trace", {}), ensure_ascii=False),
            result["response"], result.get("processing_time"), processed_at
        ))
        connection.commit()
        row = connection.execute("SELECT * FROM request_results WHERE request_id = ?", (result["request_id"],)).fetchone()
        return _deserialize_result(row)
    finally:
        connection.close()


def get_request_result(request_id: str):
    connection = create_results_connection()

    try:
        row = connection.execute("SELECT * FROM request_results WHERE request_id = ?", (request_id,)).fetchone()
        return _deserialize_result(row)
    finally:
        connection.close()


def get_request_actions() -> dict:
    """Return persisted statuses for official requests only."""

    connection = create_results_connection()

    try:
        rows = connection.execute("SELECT request_id, action FROM request_results WHERE is_simulation = 0").fetchall()
        return {row["request_id"]: row["action"] for row in rows}
    finally:
        connection.close()


def get_result_summary() -> dict:
    """Summarize official decisions without loading stored JSON payloads."""

    connection = create_results_connection()

    try:
        rows = connection.execute("""
            SELECT action, COUNT(*) AS total
            FROM request_results
            WHERE is_simulation = 0
            GROUP BY action
        """).fetchall()
        decisions = {row["action"]: row["total"] for row in rows}
        return {"processed": sum(decisions.values()), "decisions": decisions}
    finally:
        connection.close()


def list_request_results(include_simulations: bool = False) -> list[dict]:
    connection = create_results_connection()

    try:
        query = "SELECT * FROM request_results"
        if not include_simulations:
            query += " WHERE is_simulation = 0"
        query += " ORDER BY processed_at DESC"
        return [_deserialize_result(row) for row in connection.execute(query).fetchall()]
    finally:
        connection.close()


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
