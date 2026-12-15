from collections import defaultdict

from src.references import normalize_name_key


IDENTITY_FIELDS = (
    "data",
    "valor",
    "cnpj",
    "centro_custo",
    "forma"
)


def receipt_quality(record: dict) -> tuple:

    status_priority = {
        "valid": 2,
        "with_warnings": 1,
        "with_errors": 0
    }

    return (
        status_priority.get(
            record.get("validation_status"), 0
        ),

        -len(record.get("validation_issues", [])),

        record["extraction_status"] == "original",

        record["data"].get("conta_destino") is not None
    )


def detect_group_conflicts(records: list) -> dict:

    conflicts = {}

    for field in IDENTITY_FIELDS:

        values = {
            record["data"].get(field)
            for record in records
            if record["data"].get(field) is not None
        }

        if len(values) > 1:

            conflicts[field] = sorted(
                str(value)
                for value in values
            )

    return conflicts


def consolidate_group(
    records: list,
    references: dict
) -> dict:

    identity_conflicts = detect_group_conflicts(
        records
    )

    selected = max(
        records,
        key=lambda record: (
            record["data"].get("via") or 0,
            record["data"].get("emissao") is not None,
            record["data"].get("emissao") or "",
            receipt_quality(record)
        )
    )

    names = {
        normalize_name_key(
            record["data"].get("favorecido")
        )
        for record in records
    }

    names.discard(None)

    destinations = {
        record["data"].get("conta_destino")
        for record in records
        if record["data"].get("conta_destino") is not None
    }

    supplier_matches = references[
        "suppliers_by_cnpj"
    ].get(
        selected["data"].get("cnpj"), []
    )

    registered_name = None

    if len(supplier_matches) == 1:

        registered_name = supplier_matches[0][
            "razao_social"
        ]

    flags = []

    if len(names) > 1:

        flags.append("beneficiary_name_divergence")

    if len(destinations) > 1:

        flags.append("destination_divergence")

    if identity_conflicts:

        status = "conflict"

    elif flags:

        status = "review_required"

    elif len(records) > 1:

        status = "consolidated"

    else:

        status = "single"

    return {
        **selected,

        "consolidation_status": status,

        "consolidation_flags": flags,

        "identity_conflicts": identity_conflicts,

        "registered_supplier_name": registered_name,

        "group_size": len(records),

        "related_records": [
            {
                "source_file": record["source_file"],
                "source_sheet": record.get("source_sheet"),
                "record_index": record["record_index"],
                "via": record["data"].get("via")
            }
            for record in records
        ]
    }


def consolidate_payments(
    records,
    references: dict
):

    groups = defaultdict(list)

    without_protocol = []

    for record in records:

        protocol = record["data"].get("protocolo")

        if protocol is None:

            without_protocol.append(record)

        else:

            groups[protocol].append(record)

    for group in groups.values():

        yield consolidate_group(
            group,
            references
        )

    for record in without_protocol:

        yield {
            **consolidate_group(
                [record],
                references
            ),

            "consolidation_status": "missing_protocol"
        }