import csv
import json

from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from email import policy
from email.parser import BytesParser
from email.utils import parseaddr, parsedate_to_datetime


BASE_DIR = Path(__file__).resolve().parents[1]

REQUESTS_DIR = BASE_DIR / "data" / "raw" / "pedidos"

TIMEZONE = ZoneInfo("America/Sao_Paulo")


def read_csv_requests(file: Path):

    with file.open(
        encoding="utf-8-sig",
        newline=""
    ) as content:

        reader = csv.DictReader(content)

        for row in reader:

            requested_at = datetime.strptime(
                row["data_hora"],
                "%Y-%m-%d %H:%M"
            ).replace(tzinfo=TIMEZONE)

            yield {
                "request_id": row["id_pedido"],
                "channel": "csv",
                "requested_at": requested_at.isoformat(),
                "requester_name": row["solicitante"],
                "requester_email": row["email"].strip().lower(),
                "requester_slack_id": None,
                "declared_area": row["area"],
                "subject": None,
                "text": row["texto"],
                "source_file": file.name
            }


def read_slack_requests(file: Path):

    with file.open(encoding="utf-8") as content:

        payload = json.load(content)

    for message in payload["messages"]:

        requested_at = datetime.fromtimestamp(
            float(message["ts"]),
            tz=TIMEZONE
        )

        yield {
            "request_id": message["pedido_id"],
            "channel": "slack",
            "requested_at": requested_at.isoformat(),
            "requester_name": message["user_name"],
            "requester_email": None,
            "requester_slack_id": message["user"],
            "declared_area": None,
            "subject": None,
            "text": message["text"],
            "source_file": file.name
        }


def read_email_request(file: Path) -> dict:

    with file.open("rb") as content:

        message = BytesParser(
            policy=policy.default
        ).parse(content)

    name, email = parseaddr(
        str(message.get("From", ""))
    )

    requested_at = parsedate_to_datetime(
        str(message["Date"])
    )

    if requested_at.tzinfo is None:

        requested_at = requested_at.replace(
            tzinfo=TIMEZONE
        )

    requested_at = requested_at.astimezone(
        TIMEZONE
    )

    body = message.get_body(
        preferencelist=("plain",)
    )

    return {
        "request_id": file.stem,
        "channel": "email",
        "requested_at": requested_at.isoformat(),
        "requester_name": name,
        "requester_email": email.strip().lower(),
        "requester_slack_id": None,
        "declared_area": None,
        "subject": str(message.get("Subject", "")),
        "text": body.get_content() if body else "",
        "source_file": f"emails/{file.name}"
    }


def read_all_requests(
    directory: Path = REQUESTS_DIR
):

    yield from read_csv_requests(
        directory / "pedidos.csv"
    )

    yield from read_slack_requests(
        directory / "slack_export.json"
    )

    for file in sorted(
        (directory / "emails").rglob("*.eml")
    ):

        yield read_email_request(file)