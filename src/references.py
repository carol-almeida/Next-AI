import re
import pandas as pd

from pathlib import Path
from collections import defaultdict

from src.normalizer import (
    normalize_cnpj,
    normalize_cost_center,
    normalize_beneficiary,
    remove_accents
)


BASE_DIR = Path(__file__).resolve().parents[1]

REFERENCE_FILE = (
    BASE_DIR / "data" / "raw" / "centros_de_custo.xlsx"
)


def normalize_name_key(value) -> str | None:

    text = normalize_beneficiary(value)

    if text is None:
        return None

    text = remove_accents(text).upper()

    text = re.sub(r"[^\w\s]", " ", text)

    return re.sub(r"\s+", " ", text).strip()


def build_index(records, field, normalizer):

    index = defaultdict(list)

    for record in records:

        key = normalizer(record.get(field))

        if key is not None:
            index[key].append(record)

    return dict(index)


def load_references(
    file_path: Path = REFERENCE_FILE
) -> dict:

    sheets = pd.read_excel(
        file_path,
        sheet_name=None,
        dtype=str,
        keep_default_na=False
    )

    cost_centers = sheets[
        "centros_de_custo"
    ].to_dict("records")

    suppliers = sheets[
        "fornecedores"
    ].to_dict("records")

    requesters = sheets[
        "solicitantes"
    ].to_dict("records")

    references = {

        "cost_centers": build_index(
            cost_centers,
            "codigo",
            normalize_cost_center
        ),

        "suppliers_by_cnpj": build_index(
            suppliers,
            "cnpj",
            normalize_cnpj
        ),

        "suppliers_by_name": build_index(
            suppliers,
            "razao_social",
            normalize_name_key
        ),

        "requesters_by_email": build_index(
            requesters,
            "email",
            lambda value: value.strip().lower()
        ),

        "requesters_by_slack": build_index(
            requesters,
            "id_slack",
            lambda value: value.strip()
        ),

        "requesters_by_name": build_index(
            requesters,
            "nome",
            normalize_name_key
        )
    }

    return references