import re

from difflib import SequenceMatcher

from src.references import normalize_name_key

from src.normalizer import (
    normalize_cnpj,
    normalize_cost_center,
    clean_text
)


def extract_cnpj_digits(value) -> str | None:

    text = clean_text(value)

    if text is None:
        return None

    text = text.upper().replace("O", "0")

    text = re.sub(r"[./\-\s]", "", text)

    if not re.fullmatch(r"[0-9]+", text):
        return None

    return text


def matches_partial_cnpj(
    partial: str,
    complete: str
) -> bool:

    if not partial or not complete:
        return False

    if len(partial) == 14:
        return partial == complete

    if len(partial) != 13:
        return False

    # Check whether one missing digit explains
    # the difference between the two identifiers

    return any(
        complete[:index] + complete[index + 1:] == partial
        for index in range(len(complete))
    )


def name_similarity(first, second) -> float:

    first_key = normalize_name_key(first)
    second_key = normalize_name_key(second)

    if not first_key or not second_key:
        return 0.0

    return SequenceMatcher(
        None,
        first_key,
        second_key
    ).ratio()

def recover_supplier(record: dict, references: dict):

    data = record["data"]
    raw_data = record["raw_data"]

    cnpj = data.get("cnpj")
    beneficiary = data.get("favorecido")

    name_key = normalize_name_key(beneficiary)

    by_name = references[
        "suppliers_by_name"
    ].get(name_key, [])

    by_cnpj = references[
        "suppliers_by_cnpj"
    ].get(cnpj, [])

    # Confirmed supplier identity

    if len(by_cnpj) == 1 and len(by_name) == 1:

        registered_cnpj = normalize_cnpj(
            by_name[0]["cnpj"]
        )

        if registered_cnpj == cnpj:

            return {
                "status": "confirmed",
                "supplier": by_name[0],
                "changes": {}
            }

        return {
            "status": "conflict",
            "supplier": None,
            "changes": {}
        }

    # Recover missing or incomplete CNPJ

    if cnpj is None and len(by_name) == 1:

        supplier = by_name[0]

        registered_cnpj = normalize_cnpj(
            supplier["cnpj"]
        )

        original = raw_data.get("cnpj")

        if clean_text(original) is None:

            reason = "Missing CNPJ recovered by supplier name"

        else:

            partial = extract_cnpj_digits(original)

            if not matches_partial_cnpj(
                partial,
                registered_cnpj
            ):

                return {
                    "status": "conflict",
                    "supplier": None,
                    "changes": {}
                }

            reason = "Partial CNPJ matches supplier registry"

        return {
            "status": "recovered",
            "supplier": supplier,
            "changes": {
                "cnpj": {
                    "original": original,
                    "recovered": registered_cnpj,
                    "reason": reason,
                    "source": "supplier_registry"
                }
            }
        }

    # Suggest registered name when CNPJ is known

    if len(by_cnpj) == 1 and not by_name:

        supplier = by_cnpj[0]

        similarity = name_similarity(
            beneficiary,
            supplier["razao_social"]
        )

        if similarity >= 0.90:

            return {
                "status": "suggested",
                "supplier": supplier,
                "similarity": similarity,
                "changes": {
                    "favorecido": {
                        "original": beneficiary,
                        "recovered": supplier["razao_social"],
                        "reason": "Similar name and matching CNPJ",
                        "source": "supplier_registry"
                    }
                }
            }

    return {
        "status": "unresolved",
        "supplier": None,
        "changes": {}
    }

def recover_cost_center(
    record: dict,
    references: dict,
    supplier: dict | None
):

    current = record["data"].get("centro_custo")

    valid_centers = references["cost_centers"]

    if current in valid_centers:
        return None

    # Use supplier default when cost center is missing

    if (
        current is None
        and clean_text(
            record["raw_data"].get("centro_custo")
        ) is None
        and supplier is not None
    ):

        default = normalize_cost_center(
            supplier["centro_custo_padrao"]
        )

        if default in valid_centers:

            return {
                "original": None,
                "recovered": default,
                "reason": "Supplier default cost center",
                "source": "supplier_registry"
            }

    # Recover missing CC prefix

    if current and not current.startswith("CC-"):

        candidate = f"CC-{current}"

        if candidate in valid_centers:

            return {
                "original": current,
                "recovered": candidate,
                "reason": "Missing cost center prefix",
                "source": "cost_center_registry"
            }

    return None

def enrich_record(
    record: dict,
    references: dict
) -> dict:

    enriched = {
        **record,
        "data": record["data"].copy(),
        "missing_fields": record["missing_fields"].copy(),
        "normalization_errors": (
            record["normalization_errors"].copy()
        )
    }

    enrichment_changes = {}
    enrichment_suggestions = {}

    supplier_result = recover_supplier(
        record,
        references
    )

    supplier_status = supplier_result["status"]

    supplier = None

    def apply_recovery(field, recovery):

        enriched["data"][field] = recovery["recovered"]

        enrichment_changes[field] = recovery

        if field in enriched["missing_fields"]:

            enriched["missing_fields"].remove(field)

        enriched["normalization_errors"].pop(
            field,
            None
        )

    # Apply supplier recovery

    if supplier_status in {"confirmed", "recovered"}:

        supplier = supplier_result["supplier"]

        for field, recovery in supplier_result[
            "changes"
        ].items():

            apply_recovery(field, recovery)

    # Preserve uncertain corrections as suggestions

    elif supplier_status == "suggested":

        enrichment_suggestions.update(
            supplier_result["changes"]
        )

    # Recover cost center

    cost_center_result = recover_cost_center(
        enriched,
        references,
        supplier
    )

    if cost_center_result is not None:

        apply_recovery(
            "centro_custo",
            cost_center_result
        )

    # Register enrichment results

    enriched["supplier_status"] = supplier_status

    enriched["enrichment_changes"] = (
        enrichment_changes
    )

    enriched["enrichment_suggestions"] = (
        enrichment_suggestions
    )

    if enrichment_changes:

        enriched["enrichment_status"] = "recovered"

    elif enrichment_suggestions:

        enriched["enrichment_status"] = "suggested"

    else:

        enriched["enrichment_status"] = "unchanged"

    return enriched