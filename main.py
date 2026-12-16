import argparse
import csv
import time
from collections import Counter
from datetime import datetime
from pathlib import Path
from urllib import response
import xml.etree.ElementTree as ET
from src.normalizer import (
    extract_payment_fields,
    normalize_payment_method,
    normalize_receipt_version,
    normalize_date,
    normalize_amount,
    normalize_cnpj,
    normalize_beneficiary,
    normalize_protocol,
    normalize_cost_center,
    normalize_cnpj,
    normalize_destination,
    normalize_record
)
from src.readers import (
    RECEIPTS_DIR,
    find_files,
    read_xml,
    read_txt,
    read_xlsx
)
from openpyxl import load_workbook
from src.references import load_references
from src.validator import validate_record
from src.enrichment import (
    recover_supplier,
    recover_cost_center,
    enrich_record
)
from collections import defaultdict
from src.consolidator import consolidate_payments
from src.storage import (
    save_payments,
    DATABASE_PATH,
    get_request_result,
    list_request_results,
    save_request_result
)
from src.request_reader import read_all_requests
from src.requester import identify_requester
from src.ai_client import ( 
    list_available_models,
    test_connection
)
from src.ai_control import AIController
import json
from src.interpreter import interpret_batch, get_cached_interpretations
from src.request_validator import validate_interpretation
from src.extractor import (
    extract_explicit_fields,
    reconcile_interpretation
)
from src.extractor import (
    extract_explicit_fields,
    reconcile_interpretation
)
from src.search import (
    create_search_connection,
    search_payments
)
from src.decision import decide_request
from src.response import generate_response
from src.agent import FinancialAgent

READERS = {
    ".xml": read_xml,
    ".txt": read_txt,
    ".xlsx": read_xlsx
}

def inspect_excel_epochs():

    epochs = Counter()

    for file in find_files(RECEIPTS_DIR):

        if file.suffix.lower() != ".xlsx":
            continue

        workbook = load_workbook(
            file,
            read_only=True
        )

        epochs[str(workbook.epoch)] += 1

        workbook.close()

    print("\nEXCEL CALENDAR SYSTEM")
    print("=" * 60)

    for epoch, count in epochs.items():
        print(f"{epoch}: {count}")

def inspect_normalization():

    files = find_files(RECEIPTS_DIR)

    payment_methods = Counter()
    receipt_versions = Counter()
    date_examples = {}
    amount_examples = {}
    xml_examples = {}

    for file in files:

        extension = file.suffix.lower()
        reader = READERS[extension]

        for record in reader(file):

            if record["status"] not in {
                "original", "recovered"
            }:
                continue

            layout = record["layout"]
            data = record["data"]

            if extension == ".xml":

                root = ET.fromstring(data)

                if layout not in xml_examples:
                    xml_examples[layout] = data

                if root.tag == "pagamento":

                    method = root.findtext("tipo")
                    date = root.findtext("dataPagamento")
                    amount = root.findtext("valor")

                    version = (
                        "2" if root.find("segundaVia") is not None
                        else "1"
                    )

                elif root.tag == "Registro":

                    method = root.get("forma")
                    date = root.get("data")
                    amount = root.get("vlr")
                    version = root.get("via", "1")

                else:
                    continue

            else:

                method = data.get("forma")
                version = data.get("via")
                date = data.get("data")
                amount = data.get("valor")

            source = f"{extension[1:]} / {layout}"

            payment_methods[(source, str(method))] += 1
            receipt_versions[(source, str(version))] += 1

            dates = date_examples.setdefault(source, set())
            amounts = amount_examples.setdefault(source, set())

            if len(dates) < 15:
                dates.add(repr(date))

            if len(amounts) < 15:
                amounts.add(repr(amount))

    print("\nXML LAYOUT EXAMPLES")
    print("=" * 60)

    for layout, example in xml_examples.items():

        print(f"\nLayout: {layout}")
        print(example)

    print("\nPAYMENT METHODS")
    print("=" * 60)

    for (source, method), count in sorted(
        payment_methods.items()
    ):

        print(f"{source} | {method!r}: {count}")

    print("\nRECEIPT VERSIONS")
    print("=" * 60)

    for (source, version), count in sorted(
        receipt_versions.items()
    ):

        print(f"{source} | {version!r}: {count}")

    print("\nDATE EXAMPLES")
    print("=" * 60)

    for source, examples in date_examples.items():

        print(f"\n{source}")

        for example in sorted(examples):
            print(example)

    print("\nAMOUNT EXAMPLES")
    print("=" * 60)

    for source, examples in amount_examples.items():

        print(f"\n{source}")

        for example in sorted(examples):
            print(example)

def test_normalization():

    files = find_files(RECEIPTS_DIR)

    methods = Counter()
    versions = Counter()
    errors = Counter()

    total = 0
    successful = 0

    for file in files:

        extension = file.suffix.lower()
        reader = READERS[extension]

        for record in reader(file):

            if record["status"] not in {
                "original", "recovered"
            }:
                continue

            total += 1

            record["source_format"] = extension[1:]

            try:

                data = extract_payment_fields(record)

                method = normalize_payment_method(
                    data["forma"]
                )

                version = normalize_receipt_version(
                    data["via"]
                )

                methods[method] += 1
                versions[version] += 1

                successful += 1

            except ValueError as error:

                errors[str(error)] += 1

    print("\nPARTIAL NORMALIZATION SUMMARY")
    print("=" * 60)

    print(f"Payment candidates: {total}")
    print(f"Successfully processed: {successful}")
    print(f"Errors: {sum(errors.values())}")

    print("\nNORMALIZED PAYMENT METHODS")
    print("-" * 60)

    for method, count in methods.most_common():
        print(f"{method}: {count}")

    print("\nNORMALIZED RECEIPT VERSIONS")
    print("-" * 60)

    for version, count in versions.most_common():
        print(f"{version}: {count}")

    print("\nERRORS")
    print("-" * 60)

    for error, count in errors.most_common():
        print(f"{error}: {count}")

def test_dates_and_amounts():

    files = find_files(RECEIPTS_DIR)

    date_counts = Counter()
    amount_counts = Counter()
    year_counts = Counter()

    date_errors = Counter()
    amount_errors = Counter()

    date_error_examples = {}
    amount_error_examples = {}

    total = 0

    for file in files:

        extension = file.suffix.lower()
        reader = READERS[extension]

        for record in reader(file):

            if record["status"] not in {
                "original", "recovered"
            }:
                continue

            total += 1

            record["source_format"] = extension[1:]

            data = extract_payment_fields(record)

            # Date normalization

            try:

                normalized_date = normalize_date(
                    data["data"],
                    record["source_format"]
                )

                if normalized_date is None:

                    date_counts["missing"] += 1

                else:

                    date_counts["normalized"] += 1

                    year_counts[normalized_date.year] += 1

            except ValueError as error:

                date_counts["invalid"] += 1

                reason = str(error)

                date_errors[reason] += 1

                examples = date_error_examples.setdefault(
                    reason, set()
                )

                if len(examples) < 5:
                    examples.add(repr(data["data"]))

            # Amount normalization

            try:

                normalized_amount = normalize_amount(
                    data["valor"],
                    record["layout"]
                )

                if normalized_amount is None:

                    amount_counts["missing"] += 1

                else:

                    amount_counts["normalized"] += 1

                    if normalized_amount < 0:

                        amount_counts["negative"] += 1

                    elif normalized_amount == 0:

                        amount_counts["zero"] += 1

                    else:

                        amount_counts["positive"] += 1

            except ValueError as error:

                amount_counts["invalid"] += 1

                reason = str(error)

                amount_errors[reason] += 1

                examples = amount_error_examples.setdefault(
                    reason, set()
                )

                if len(examples) < 5:
                    examples.add(repr(data["valor"]))

    print("\nDATE AND AMOUNT NORMALIZATION")
    print("=" * 60)

    print(f"Payment candidates: {total}")

    print("\nDATE SUMMARY")
    print("-" * 60)

    for status, count in date_counts.most_common():
        print(f"{status}: {count}")

    print("\nPAYMENT YEARS")
    print("-" * 60)

    for year, count in sorted(year_counts.items()):
        print(f"{year}: {count}")

    print("\nDATE ERRORS")
    print("-" * 60)

    for reason, count in date_errors.most_common():

        print(f"{reason}: {count}")
        print(f"Examples: {sorted(date_error_examples[reason])}")

    print("\nAMOUNT SUMMARY")
    print("-" * 60)

    for status, count in amount_counts.most_common():
        print(f"{status}: {count}")

    print("\nAMOUNT ERRORS")
    print("-" * 60)

    for reason, count in amount_errors.most_common():

        print(f"{reason}: {count}")
        print(f"Examples: {sorted(amount_error_examples[reason])}")        

def test_identifiers():

    files = find_files(RECEIPTS_DIR)

    normalizers = {
        "cnpj": normalize_cnpj,
        "favorecido": normalize_beneficiary,
        "protocolo": normalize_protocol,
        "centro_custo": normalize_cost_center
    }

    results = {
        field: Counter()
        for field in normalizers
    }

    errors = {
        field: Counter()
        for field in normalizers
    }

    error_examples = {
        field: set()
        for field in normalizers
    }

    total = 0

    for file in files:

        extension = file.suffix.lower()
        reader = READERS[extension]

        for record in reader(file):

            if record["status"] not in {
                "original", "recovered"
            }:
                continue

            total += 1

            record["source_format"] = extension[1:]

            data = extract_payment_fields(record)

            for field, normalizer in normalizers.items():

                original = data.get(field)

                try:

                    normalized = normalizer(original)

                    if normalized is None:

                        results[field]["missing"] += 1

                    else:

                        results[field]["normalized"] += 1

                        if str(original) != str(normalized):

                            results[field]["changed"] += 1

                        else:

                            results[field]["unchanged"] += 1

                except ValueError as error:

                    results[field]["invalid"] += 1
                    errors[field][str(error)] += 1

                    if len(error_examples[field]) < 5:

                        error_examples[field].add(
                            repr(original)
                        )

    print("\nIDENTIFIER NORMALIZATION")
    print("=" * 60)

    print(f"Payment candidates: {total}")

    for field in normalizers:

        print(f"\n{field.upper()}")
        print("-" * 60)

        for status in [
            "normalized",
            "changed",
            "unchanged",
            "missing",
            "invalid"
        ]:

            print(f"{status}: {results[field][status]}")

        if errors[field]:

            print("\nErrors:")

            for reason, count in errors[field].items():

                print(f"{reason}: {count}")

            print(
                f"Examples: "
                f"{sorted(error_examples[field])}"
            )

def inspect_destinations():

    files = find_files(RECEIPTS_DIR)

    counts = {}
    examples = {}
    second_copy_examples = {}

    for file in files:

        extension = file.suffix.lower()
        reader = READERS[extension]

        for record in reader(file):

            if record["status"] not in {
                "original", "recovered"
            }:
                continue

            record["source_format"] = extension[1:]

            data = extract_payment_fields(record)

            destination = data.get("conta_destino")

            method = normalize_payment_method(
                data.get("forma")
            )

            source = (
                f"{extension[1:]} / "
                f"{record['layout']} / {method}"
            )

            source_counts = counts.setdefault(
                source, Counter()
            )

            if destination is None or not str(
                destination
            ).strip():

                source_counts["missing"] += 1

            else:

                source_counts["present"] += 1

                source_examples = examples.setdefault(
                    source, set()
                )

                if len(source_examples) < 5:

                    source_examples.add(
                        repr(destination)
                    )

            if extension == ".xml":

                version = normalize_receipt_version(
                    data.get("via")
                )

                layout = record["layout"]

                if (
                    version == 2
                    and layout not in second_copy_examples
                ):

                    second_copy_examples[layout] = (
                        record["data"]
                    )

    print("\nDESTINATION ANALYSIS")
    print("=" * 60)

    for source, source_counts in sorted(counts.items()):

        print(f"\n{source}")
        print("-" * 60)

        print(f"Present: {source_counts['present']}")
        print(f"Missing: {source_counts['missing']}")

        for example in sorted(
            examples.get(source, set())
        ):

            print(example)

    print("\nXML SECOND COPY EXAMPLES")
    print("=" * 60)

    for layout, example in second_copy_examples.items():

        print(f"\nLayout: {layout}")
        print(example)            

def test_final_fields():

    files = find_files(RECEIPTS_DIR)

    destinations = Counter()
    destination_errors = Counter()

    cnpj_counts = Counter()

    issue_dates = Counter()
    issue_date_errors = Counter()

    total = 0

    for file in files:

        extension = file.suffix.lower()
        reader = READERS[extension]

        for record in reader(file):

            if record["status"] not in {
                "original", "recovered"
            }:
                continue

            total += 1

            record["source_format"] = extension[1:]

            data = extract_payment_fields(record)

            method = normalize_payment_method(
                data.get("forma")
            )

            # Destination normalization

            try:

                destination = normalize_destination(
                    data.get("conta_destino"),
                    method
                )

                if destination is None:

                    if record["layout"] == "fixed_width":
                        destinations["not_available_in_layout"] += 1

                    else:
                        destinations["missing"] += 1

                else:

                    destinations["normalized"] += 1

                    if method == "BOL":
                        destinations["barcode"] += 1

                    else:
                        destinations["bank_account"] += 1

            except ValueError as error:

                destinations["invalid"] += 1
                destination_errors[str(error)] += 1

            # CNPJ normalization

            original_cnpj = data.get("cnpj")

            try:

                cnpj = normalize_cnpj(original_cnpj)

                if cnpj is None:

                    cnpj_counts["missing"] += 1

                else:

                    cnpj_counts["normalized"] += 1

                    if "O" in str(original_cnpj).upper():

                        cnpj_counts["character_corrected"] += 1

            except ValueError:

                cnpj_counts["invalid"] += 1

            # Second-copy issue date

            if extension == ".xml":

                version = normalize_receipt_version(
                    data.get("via")
                )

                if version == 2:

                    try:

                        issue_date = normalize_date(
                            data.get("emissao"),
                            "xml"
                        )

                        if issue_date is None:

                            issue_dates["missing"] += 1

                        else:

                            issue_dates["normalized"] += 1

                    except ValueError as error:

                        issue_dates["invalid"] += 1
                        issue_date_errors[str(error)] += 1

    print("\nFINAL FIELDS NORMALIZATION")
    print("=" * 60)

    print(f"Payment candidates: {total}")

    print("\nDESTINATIONS")
    print("-" * 60)

    for status, count in destinations.most_common():
        print(f"{status}: {count}")

    print("\nDESTINATION ERRORS")
    print("-" * 60)

    for error, count in destination_errors.items():
        print(f"{error}: {count}")

    print("\nCNPJ NORMALIZATION")
    print("-" * 60)

    for status, count in cnpj_counts.most_common():
        print(f"{status}: {count}")

    print("\nXML SECOND COPY ISSUE DATES")
    print("-" * 60)

    for status, count in issue_dates.most_common():
        print(f"{status}: {count}")

    print("\nISSUE DATE ERRORS")
    print("-" * 60)

    for error, count in issue_date_errors.items():
        print(f"{error}: {count}")

def test_integrated_normalizer():

    status_counts = Counter()
    field_errors = Counter()
    missing_counts = Counter()
    unavailable_counts = Counter()
    changed_counts = Counter()

    total = 0

    for file in find_files(RECEIPTS_DIR):

        extension = file.suffix.lower()
        reader = READERS[extension]

        for record in reader(file):

            if record["status"] not in {
                "original", "recovered"
            }:
                continue

            record["source_format"] = extension[1:]

            normalized = normalize_record(record)

            total += 1

            status_counts[
                normalized["normalization_status"]
            ] += 1

            field_errors.update(
                normalized["normalization_errors"].keys()
            )

            missing_counts.update(
                normalized["missing_fields"]
            )

            unavailable_counts.update(
                normalized["unavailable_fields"]
            )

            changed_counts.update(
                normalized["normalization_changes"].keys()
            )

    print("\nINTEGRATED NORMALIZATION")
    print("=" * 60)

    print(f"Payment candidates: {total}")

    summaries = {
        "NORMALIZATION STATUS": status_counts,
        "FIELD ERRORS": field_errors,
        "MISSING FIELDS": missing_counts,
        "UNAVAILABLE FIELDS": unavailable_counts,
        "CHANGED FIELDS": changed_counts
    }

    for title, counts in summaries.items():

        print(f"\n{title}")
        print("-" * 60)

        for key, count in counts.most_common():

            print(f"{key}: {count}")        

def test_references():

    references = load_references()

    print("\nREFERENCE DATA")
    print("=" * 60)

    for name, index in references.items():

        total_records = sum(
            len(records)
            for records in index.values()
        )

        ambiguous_keys = sum(
            len(records) > 1
            for records in index.values()
        )

        print(f"\n{name.upper()}")
        print("-" * 60)

        print(f"Records: {total_records}")
        print(f"Unique keys: {len(index)}")
        print(f"Ambiguous keys: {ambiguous_keys}")       

def test_validator():

    references = load_references()

    validation_counts = Counter()
    issue_counts = Counter()
    severity_counts = Counter()
    issue_examples = {}

    total = 0

    for file in find_files(RECEIPTS_DIR):

        extension = file.suffix.lower()
        reader = READERS[extension]

        for record in reader(file):

            if record["status"] not in {
                "original", "recovered"
            }:
                continue

            record["source_format"] = extension[1:]

            normalized = normalize_record(record)

            validated = validate_record(
                normalized,
                references
            )

            total += 1

            validation_counts[
                validated["validation_status"]
            ] += 1

            for issue in validated[
                "validation_issues"
            ]:

                field = issue["field"]
                code = issue["code"]

                key = f"{field} / {code}"

                issue_counts[key] += 1

                severity_counts[
                    issue["severity"]
                ] += 1

                examples = issue_examples.setdefault(
                    key, set()
                )

                if len(examples) < 3:

                    examples.add(
                        repr(
                            validated["raw_data"].get(
                                field
                            )
                        )
                    )

    print("\nPAYMENT VALIDATION")
    print("=" * 60)

    print(f"Payment candidates: {total}")

    print("\nVALIDATION STATUS")
    print("-" * 60)

    for status, count in validation_counts.most_common():

        print(f"{status}: {count}")

    print("\nISSUE SEVERITY")
    print("-" * 60)

    for severity, count in severity_counts.most_common():

        print(f"{severity}: {count}")

    print("\nVALIDATION ISSUES")
    print("-" * 60)

    for issue, count in issue_counts.most_common():

        print(f"\n{issue}: {count}")

        print(
            f"Examples: "
            f"{sorted(issue_examples[issue])}"
        )             

def test_enrichment():

    references = load_references()

    supplier_counts = Counter()
    recovery_counts = Counter()
    cost_center_counts = Counter()

    total = 0

    for file in find_files(RECEIPTS_DIR):

        extension = file.suffix.lower()
        reader = READERS[extension]

        for record in reader(file):

            if record["status"] not in {
                "original", "recovered"
            }:
                continue

            total += 1

            record["source_format"] = extension[1:]

            normalized = normalize_record(record)

            supplier_result = recover_supplier(
                normalized,
                references
            )

            status = supplier_result["status"]

            supplier_counts[status] += 1

            for field in supplier_result["changes"]:

                recovery_counts[
                    f"{field} / {status}"
                ] += 1

            supplier = None

            if status in {"confirmed", "recovered"}:

                supplier = supplier_result["supplier"]

            cost_center_result = recover_cost_center(
                normalized,
                references,
                supplier
            )

            if cost_center_result is not None:

                cost_center_counts[
                    cost_center_result["reason"]
                ] += 1

    print("\nDATA ENRICHMENT")
    print("=" * 60)

    print(f"Payment candidates: {total}")

    summaries = {
        "SUPPLIER IDENTIFICATION": supplier_counts,
        "SUPPLIER RECOVERY": recovery_counts,
        "COST CENTER RECOVERY": cost_center_counts
    }

    for title, counts in summaries.items():

        print(f"\n{title}")
        print("-" * 60)

        for key, count in counts.most_common():

            print(f"{key}: {count}")

def test_integrated_enrichment():

    references = load_references()

    before_counts = Counter()
    after_counts = Counter()

    before_issues = Counter()
    after_issues = Counter()

    recovery_counts = Counter()
    suggestion_counts = Counter()
    transitions = Counter()

    total = 0

    for file in find_files(RECEIPTS_DIR):

        extension = file.suffix.lower()
        reader = READERS[extension]

        for record in reader(file):

            if record["status"] not in {
                "original", "recovered"
            }:
                continue

            total += 1

            record["source_format"] = extension[1:]

            normalized = normalize_record(record)

            # Initial validation

            before = validate_record(
                normalized,
                references
            )

            before_status = before["validation_status"]

            before_counts[before_status] += 1

            for issue in before["validation_issues"]:

                key = (
                    f"{issue['field']} / "
                    f"{issue['code']}"
                )

                before_issues[key] += 1

            # Data enrichment

            enriched = enrich_record(
                normalized,
                references
            )

            recovery_counts.update(
                enriched["enrichment_changes"].keys()
            )

            suggestion_counts.update(
                enriched["enrichment_suggestions"].keys()
            )

            # Final validation

            after = validate_record(
                enriched,
                references
            )

            after_status = after["validation_status"]

            after_counts[after_status] += 1

            transitions[
                f"{before_status} -> {after_status}"
            ] += 1

            for issue in after["validation_issues"]:

                key = (
                    f"{issue['field']} / "
                    f"{issue['code']}"
                )

                after_issues[key] += 1

    print("\nINTEGRATED DATA ENRICHMENT")
    print("=" * 60)

    print(f"Payment candidates: {total}")

    print("\nVALIDATION COMPARISON")
    print("-" * 60)

    for status in [
        "valid",
        "with_warnings",
        "with_errors"
    ]:

        print(
            f"{status}: "
            f"{before_counts[status]} -> "
            f"{after_counts[status]}"
        )

    print("\nAPPLIED RECOVERIES")
    print("-" * 60)

    for field, count in recovery_counts.most_common():

        print(f"{field}: {count}")

    print("\nPENDING SUGGESTIONS")
    print("-" * 60)

    for field, count in suggestion_counts.most_common():

        print(f"{field}: {count}")

    print("\nSTATUS TRANSITIONS")
    print("-" * 60)

    for transition, count in transitions.most_common():

        print(f"{transition}: {count}")

    print("\nISSUE COMPARISON")
    print("-" * 60)

    for issue, count in before_issues.most_common():

        remaining = after_issues[issue]

        print(
            f"{issue}: "
            f"{count} -> {remaining}"
        )

    improvement = (
        after_counts["valid"] -
        before_counts["valid"]
    )

    print("\nQUALITY IMPROVEMENT")
    print("-" * 60)

    print(f"Additional valid records: {improvement}")

    print(
        f"Before: "
        f"{before_counts['valid'] / total:.2%}"
    )

    print(
        f"After: "
        f"{after_counts['valid'] / total:.2%}"
    )            

def inspect_payment_groups():

    references = load_references()

    groups = defaultdict(list)

    missing_protocol = 0

    for file in find_files(RECEIPTS_DIR):

        extension = file.suffix.lower()
        reader = READERS[extension]

        for record in reader(file):

            if record["status"] not in {
                "original", "recovered"
            }:
                continue

            record["source_format"] = extension[1:]

            normalized = normalize_record(record)

            enriched = enrich_record(
                normalized,
                references
            )

            data = enriched["data"]

            protocol = data.get("protocolo")

            if protocol is None:

                missing_protocol += 1

                continue

            groups[protocol].append({
                "data": data,
                "source_file": enriched["source_file"],
                "record_index": enriched["record_index"]
            })

    group_sizes = Counter(
        len(records)
        for records in groups.values()
    )

    version_patterns = Counter()
    field_conflicts = Counter()
    missing_with_reference = Counter()

    fields = (
        "data",
        "valor",
        "cnpj",
        "favorecido",
        "centro_custo",
        "forma",
        "conta_destino"
    )

    repeated_groups = 0

    for protocol, records in groups.items():

        if len(records) < 2:
            continue

        repeated_groups += 1

        versions = sorted(
            str(record["data"].get("via"))
            for record in records
        )

        version_patterns[
            " + ".join(versions)
        ] += 1

        for field in fields:

            values = [
                record["data"].get(field)
                for record in records
            ]

            present = {
                value
                for value in values
                if value is not None
            }

            if len(present) > 1:

                field_conflicts[field] += 1

            if len(present) == 1:

                missing_with_reference[field] += (
                    values.count(None)
                )

    print("\nPAYMENT GROUP ANALYSIS")
    print("=" * 60)

    print(f"Unique protocols: {len(groups)}")

    print(f"Missing protocols: {missing_protocol}")

    print(f"Repeated protocols: {repeated_groups}")

    summaries = {
        "GROUP SIZES": group_sizes,
        "RECEIPT VERSION PATTERNS": version_patterns,
        "FIELD CONFLICTS": field_conflicts,
        "MISSING FIELDS WITH REFERENCE": (
            missing_with_reference
        )
    }

    for title, counts in summaries.items():

        print(f"\n{title}")
        print("-" * 60)

        for key, count in counts.most_common():

            print(f"{key}: {count}")    

def iter_validated_payments(references):

    for file in find_files(RECEIPTS_DIR):

        extension = file.suffix.lower()

        reader = READERS[extension]

        for record in reader(file):

            if record["status"] not in {
                "original", "recovered"
            }:
                continue

            record["source_format"] = extension[1:]

            normalized = normalize_record(record)

            enriched = enrich_record(
                normalized,
                references
            )

            validated = validate_record(
                enriched,
                references
            )

            yield validated


def test_consolidation():

    references = load_references()

    records = iter_validated_payments(
        references
    )

    statuses = Counter()
    flags = Counter()
    versions = Counter()
    validation = Counter()

    total = 0
    original_total = 0

    for record in consolidate_payments(
        records,
        references
    ):

        total += 1

        original_total += record["group_size"]

        statuses[
            record["consolidation_status"]
        ] += 1

        flags.update(
            record["consolidation_flags"]
        )

        versions[
            record["data"].get("via")
        ] += 1

        validation[
            record["validation_status"]
        ] += 1

    print("\nPAYMENT CONSOLIDATION")
    print("=" * 60)

    print(f"Original records: {original_total}")
    print(f"Consolidated entries: {total}")

    print(
        f"Grouped copies: "
        f"{original_total - total}"
    )

    summaries = {
        "CONSOLIDATION STATUS": statuses,
        "CONSOLIDATION FLAGS": flags,
        "SELECTED RECEIPT VERSIONS": versions,
        "VALIDATION STATUS": validation
    }

    for title, counts in summaries.items():

        print(f"\n{title}")
        print("-" * 60)

        for key, count in counts.most_common():

            print(f"{key}: {count}")

def build_payment_database():

    references = load_references()

    records = iter_validated_payments(
        references
    )

    consolidated = consolidate_payments(
        records,
        references
    )

    total = save_payments(consolidated)

    size_mb = (
        DATABASE_PATH.stat().st_size
        / (1024 ** 2)
    )

    print("\nPAYMENT DATABASE")
    print("=" * 60)

    print(f"Database: {DATABASE_PATH}")
    print(f"Saved payments: {total}")
    print(f"Database size: {size_mb:.2f} MB")

def test_request_reader():

    requests = list(read_all_requests())

    channels = Counter()
    request_ids = Counter()
    empty_texts = 0

    for request in requests:

        channels[request["channel"]] += 1

        request_ids[request["request_id"]] += 1

        if not request["text"].strip():

            empty_texts += 1

    duplicate_ids = sum(
        count - 1
        for count in request_ids.values()
        if count > 1
    )

    print("\nREQUEST READING")
    print("=" * 60)

    print(f"Total requests: {len(requests)}")
    print(f"Unique IDs: {len(request_ids)}")
    print(f"Duplicate IDs: {duplicate_ids}")
    print(f"Empty messages: {empty_texts}")

    print("\nREQUEST CHANNELS")
    print("-" * 60)

    for channel, count in channels.most_common():

        print(f"{channel}: {count}")    

def test_requester_identification():

    references = load_references()

    statuses = Counter()
    areas = Counter()
    methods = Counter()
    issues = Counter()

    identified_requesters = set()

    total = 0

    for request in read_all_requests():

        total += 1

        identified = identify_requester(
            request,
            references
        )

        status = identified[
            "identification_status"
        ]

        statuses[status] += 1

        methods[
            identified["identification_method"]
        ] += 1

        issues.update(
            identified["identification_issues"]
        )

        if status == "identified":

            areas[
                identified["official_area"]
            ] += 1

            identified_requesters.add(
                identified["official_email"]
            )

    print("\nREQUESTER IDENTIFICATION")
    print("=" * 60)

    print(f"Total requests: {total}")

    print(
        f"Unique identified requesters: "
        f"{len(identified_requesters)}"
    )

    summaries = {
        "IDENTIFICATION STATUS": statuses,
        "IDENTIFICATION METHODS": methods,
        "REQUESTER AREAS": areas,
        "IDENTIFICATION ISSUES": issues
    }

    for title, counts in summaries.items():

        print(f"\n{title}")
        print("-" * 60)

        if not counts:

            print("None")

        for key, count in counts.most_common():

            print(f"{key}: {count}")

def test_ai_controller():

    controller = AIController()

    try:

        payload = {
            "model": "test",
            "text": "Cache test"
        }

        cache_key = controller.create_cache_key(
            payload
        )

        controller.save_response(
            cache_key,
            {"status": "success"}
        )

        cached = controller.get_cached_response(
            cache_key
        )

        print("\nAI CONTROLLER TEST")
        print("=" * 60)

        print(f"Cached response: {cached}")
        print(f"Daily requests: {controller.daily_usage()}")

    finally:

        controller.close()

def test_interpreter():

    selected_ids = {
        "PED-5610",
        "PED-6333",
        "PED-2748",
        "PED-0866",
        "PED-4785"
    }

    requests = [
        request
        for request in read_all_requests()
        if request["request_id"] in selected_ids
    ]

    if len(requests) != len(selected_ids):
        raise ValueError("Test requests not found")

    controller = AIController()

    try:

        interpretations = interpret_batch(
            requests,
            controller
        )

        original_requests = {
            request["request_id"]: request
            for request in requests
        }

        print("\nAI INTERPRETATION TEST")
        print("=" * 60)

        for interpretation in interpretations:

            request_id = interpretation["request_id"]

            request = original_requests[request_id]

            extracted = extract_explicit_fields(
                request
            )

            interpretation = reconcile_interpretation(
                interpretation,
                extracted
            )

            interpretation = validate_interpretation(
                interpretation,
                request
            )

            print(f"\nREQUEST: {request_id}")
            print("-" * 60)

            print("Requested at:", request["requested_at"])

            print(request["text"])

            print("\nINTERPRETATION:")

            print(json.dumps(
                interpretation,
                ensure_ascii=False,
                indent=4
            ))

        print("\nAPI USAGE")
        print("=" * 60)

        print(
            f"Daily requests: "
            f"{controller.daily_usage()}"
        )

    finally:

        controller.close()

def test_payment_search():

    selected_ids = {
        "PED-5610",
        "PED-6333",
        "PED-2748",
        "PED-0866",
        "PED-4785"
    }

    requests = [
        request
        for request in read_all_requests()
        if request["request_id"] in selected_ids
    ]

    controller = AIController()

    connection = create_search_connection()

    try:

        interpretations = interpret_batch(
            requests,
            controller
        )

        original_requests = {
            request["request_id"]: request
            for request in requests
        }

        print("\nPAYMENT SEARCH TEST")
        print("=" * 60)

        for interpretation in interpretations:

            request_id = interpretation["request_id"]

            request = original_requests[request_id]

            extracted = extract_explicit_fields(
                request
            )

            interpretation = reconcile_interpretation(
                interpretation,
                extracted
            )

            interpretation = validate_interpretation(
                interpretation,
                request
            )

            result = search_payments(
                interpretation,
                connection
            )

            print(f"\nREQUEST: {request_id}")
            print("-" * 60)

            print(request["text"])

            print(
                "\nSearch status:",
                result["search_status"]
            )

            print(
                "Criteria:",
                result["criteria"]
            )

            print(
                "Candidates:",
                result["candidate_count"]
            )

            for candidate in result["candidates"][:5]:

                print(
                    candidate["protocolo"],
                    candidate["data"],
                    candidate["valor_centavos"],
                    candidate["favorecido"],
                    candidate["centro_custo"],
                    sep=" | "
                )

        print("\nAPI USAGE")
        print("=" * 60)

        print(
            f"Daily requests: "
            f"{controller.daily_usage()}"
        )

    finally:

        connection.close()
        controller.close()

def test_decision():

    selected_ids = {
        "PED-5610",
        "PED-6333",
        "PED-2748",
        "PED-0866",
        "PED-4785"
    }

    references = load_references()

    requests = [
        request
        for request in read_all_requests()
        if request["request_id"] in selected_ids
    ]

    controller = AIController()
    connection = create_search_connection()

    try:

        interpretations = interpret_batch(
            requests,
            controller
        )

        original_requests = {
            request["request_id"]: request
            for request in requests
        }

        print("\nDECISION ENGINE TEST")
        print("=" * 60)

        for interpretation in interpretations:

            request_id = interpretation["request_id"]

            request = original_requests[request_id]

            requester = identify_requester(
                request,
                references
            )

            extracted = extract_explicit_fields(
                request
            )

            interpretation = reconcile_interpretation(
                interpretation,
                extracted
            )

            interpretation = validate_interpretation(
                interpretation,
                request
            )

            search_result = search_payments(
                interpretation,
                connection
            )

            decision = decide_request(
                requester,
                interpretation,
                search_result,
                references
            )

            print(f"\nREQUEST: {request_id}")
            print("-" * 60)

            print("Area:", requester["official_area"])

            print(
                "Candidates:",
                search_result["candidate_count"]
            )

            print("Action:", decision["action"])
            print("Reason:", decision["reason"])
            print("Rule:", decision["rule"])

            response = generate_response(decision)

            print("Response:", response)

            if decision["missing_information"]:

                print(
                    "Missing information:",
                    decision["missing_information"]
                )

            payment = decision["selected_payment"]

            if payment:

                print("Protocol:", payment["protocolo"])

                print(
                    "Cost center:",
                    payment["centro_custo"]
                )

        print("\nAPI USAGE")
        print("=" * 60)
        print("Daily requests:", controller.daily_usage())

    finally:

        connection.close()
        controller.close()        

def test_agent():

    selected_ids = {
        "PED-5610",
        "PED-6333",
        "PED-2748",
        "PED-0866",
        "PED-4785"
    }

    requests = [
        request
        for request in read_all_requests()
        if request["request_id"] in selected_ids
    ]

    with FinancialAgent() as agent:

        results = agent.process_batch(requests)

        print("\nFINANCIAL AGENT TEST")
        print("=" * 60)

        for result in results:

            print(
                json.dumps(
                    result["prediction"],
                    ensure_ascii=False,
                    indent=4
                )
            )

            print(
                "Processing time:",
                result["processing_time"],
                "seconds"
            )

            print("-" * 60)

        print("\nAPI USAGE")

        print(
            "Daily requests:",
            agent.controller.daily_usage()
        )

def main():

    files = find_files(RECEIPTS_DIR)

    all_records = []

    for extension, reader in READERS.items():

        format_files = [
            file
            for file in files
            if file.suffix.lower() == extension
        ]

        format_records = []

        for file in format_files:

            records = reader(file)

            for record in records:
                record["source_format"] = extension[1:]

            format_records.extend(records)

        all_records.extend(format_records)

        status_counts = Counter(
            record["status"]
            for record in format_records
        )

        print(f"\n{extension[1:].upper()} EXTRACTION SUMMARY")
        print("-" * 60)

        print(f"Files: {len(format_files)}")
        print(f"Total records: {len(format_records)}")

        for status in [
            "original",
            "recovered",
            "metadata",
            "rejected"
        ]:
            print(f"{status}: {status_counts[status]}")

    total_counts = Counter(
        record["status"]
        for record in all_records
    )

    extracted_records = [
        record
        for record in all_records
        if record["status"] in {"original", "recovered"}
    ]

    payment_count = (
        total_counts["original"]
        + total_counts["recovered"]
        + total_counts["rejected"]
    )

    extraction_rate = (
        len(extracted_records) / payment_count * 100
        if payment_count else 0
    )

    print("\nCONSOLIDATED EXTRACTION SUMMARY")
    print("=" * 60)

    print(f"Total files: {len(files)}")
    print(f"Total records: {len(all_records)}")
    print(f"Payment records: {payment_count}")

    for status in [
        "original",
        "recovered",
        "metadata",
        "rejected"
    ]:
        print(f"{status}: {total_counts[status]}")

    print(f"Extracted payments: {len(extracted_records)}")
    print(f"Extraction rate: {extraction_rate:.4f}%")


OFFICIAL_OUTPUT_DIR = Path("outputs") / "processamento_oficial"
PREDICTIONS_PATH = Path("outputs") / "predicoes.csv"
TRAINING_PATH = (
    Path("data") / "raw" / "treino" / "respostas_treino.csv"
)
PARTIAL_PREDICTIONS_PATH = OFFICIAL_OUTPUT_DIR / "predicoes_parcial.csv"
TECHNICAL_FAILURES_PATH = OFFICIAL_OUTPUT_DIR / "falhas_tecnicas.csv"
RUN_STATE_PATH = OFFICIAL_OUTPUT_DIR / "estado.json"
ALLOWED_ACTIONS = {"enviar", "pedir_informacao", "escalar"}
DEMO_REQUEST_ORDER = (
    "PED-4785", "PED-5610", "PED-0866", "PED-2748", "PED-6333"
)
DEMO_REQUEST_IDS = set(DEMO_REQUEST_ORDER)


def sanitize_result(result):
    """Persist/export only fields that are safe for the operational flow."""

    decision = result["decision"]
    payment = decision.get("selected_payment")

    return {
        "request_id": result["request_id"],
        "channel": result["channel"],
        "area": result["requester"].get("official_area"),
        "action": decision["action"],
        "reason": decision["reason"],
        "rule": decision["rule"],
        "response": result["response"],
        "candidate_count": result["search"]["candidate_count"],
        "interpretation": result["interpretation"],
        "criteria": result["search"]["criteria"],
        "search_trace": {
            "strategy": result["search"].get("search_strategy", "exact"),
            "supplier_recovery": result["search"].get(
                "supplier_recovery", {}
            )
        },
        "processing_time": result["processing_time"],
        "payment": {
            "protocol": payment["protocolo"],
            "supplier": payment["favorecido"],
            "date": payment["data"],
            "amount_cents": payment["valor_centavos"],
            "source_file": Path(payment["source_file"]).name
        } if payment and decision["action"] == "enviar" else None
    }


def is_temporary_error(error):
    message = str(error).lower()
    return any(token in message for token in (
        "429", "503", "unavailable", "timeout", "connection", "rate limit"
    ))


def process_batch_with_retry(agent, stable_batch, pending_batch):
    """Use stable cache keys, bounded retries and split only transient failures."""

    last_error = None

    for attempt in range(1, 4):
        try:
            cached = get_cached_interpretations(
                stable_batch,
                agent.controller
            )
            if cached is not None:
                pending_ids = {item["request_id"] for item in pending_batch}
                interpretations = [
                    item for item in cached
                    if item["request_id"] in pending_ids
                ]
                return agent.process_batch(
                    pending_batch,
                    interpretations=interpretations
                )

            return agent.process_batch(pending_batch)

        except Exception as error:
            last_error = error
            if not is_temporary_error(error) or attempt == 3:
                break
            time.sleep(2 ** (attempt - 1))

    if is_temporary_error(last_error) and len(pending_batch) > 1:
        midpoint = len(pending_batch) // 2
        left_pending = pending_batch[:midpoint]
        right_pending = pending_batch[midpoint:]
        left_ids = {item["request_id"] for item in left_pending}
        right_ids = {item["request_id"] for item in right_pending}
        left = process_batch_with_retry(
            agent,
            [item for item in stable_batch if item["request_id"] in left_ids],
            left_pending
        )
        right = process_batch_with_retry(
            agent,
            [item for item in stable_batch if item["request_id"] in right_ids],
            right_pending
        )
        return left + right

    return [{
        "technical_failure": True,
        "request_id": item["request_id"],
        "error": str(last_error)
    } for item in pending_batch]


def load_training_ids():

    with TRAINING_PATH.open(
        encoding="utf-8-sig",
        newline=""
    ) as source:

        ids = [
            row["id_pedido"]
            for row in csv.DictReader(source)
        ]

    if (
        len(ids) != 200
        or len(set(ids)) != 200
        or any(not item.strip() for item in ids)
    ):
        raise ValueError(
            "Expected exactly 200 unique training IDs"
        )

    return set(ids)


def write_predictions(request_ids):
    """Export unlabeled predictions after official processing."""

    request_ids = set(request_ids)

    stored = {
        item["request_id"]: item
        for item in list_request_results(
            include_simulations=False
        )
        if item["request_id"] in request_ids
    }

    processed_count = len(stored)
    complete = processed_count == len(request_ids)

    training_ids = load_training_ids()

    if not training_ids.issubset(request_ids):
        raise ValueError(
            "Training IDs outside official request scope"
        )

    rows = []

    for request_id in sorted(stored):

        # Exclude labeled requests from the final deliverable
        if complete and request_id in training_ids:
            continue

        item = stored[request_id]

        if item["action"] not in ALLOWED_ACTIONS:
            raise ValueError(
                f"Invalid action for {request_id}"
            )

        payment = item.get("payment") or {}

        rows.append({
            "id_pedido": request_id,
            "acao": item["action"],
            "protocolo": payment.get("protocol", ""),
            "arquivo": payment.get("source_file", ""),
            "justificativa": item["reason"],
            "resposta_rascunho": item["response"]
        })

    exported_ids = {
        row["id_pedido"] for row in rows
    }

    if len(rows) != len(exported_ids):
        raise ValueError(
            "Duplicated IDs in prediction export"
        )

    if complete:

        expected_ids = request_ids - training_ids

        if (
            len(rows) != 7800
            or exported_ids != expected_ids
        ):
            raise ValueError(
                "Expected exactly 7,800 unlabeled predictions"
            )

    target = (
        PREDICTIONS_PATH
        if complete
        else PARTIAL_PREDICTIONS_PATH
    )

    target.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with target.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as output:

        writer = csv.DictWriter(
            output,
            fieldnames=[
                "id_pedido",
                "acao",
                "protocolo",
                "arquivo",
                "justificativa",
                "resposta_rascunho"
            ]
        )

        writer.writeheader()
        writer.writerows(rows)

    return processed_count, target


def write_run_state(total, processed, failures):
    OFFICIAL_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    RUN_STATE_PATH.write_text(json.dumps({
        "updated_at": datetime.now().astimezone().isoformat(),
        "total_requests": total,
        "persisted_official_results": processed,
        "technical_failures_in_run": failures,
        "complete": processed == total and failures == 0
    }, ensure_ascii=False, indent=2), encoding="utf-8")


def process_official_requests(reprocess_demo=False):
    """Resumable processing command for the 8,000 official requests."""

    all_requests = list(read_all_requests())
    request_ids = [item["request_id"] for item in all_requests]

    if len(all_requests) != 8000 or len(set(request_ids)) != 8000:
        raise ValueError("Expected exactly 8,000 unique official request IDs")

    request_id_set = set(request_ids)
    existing = {
        item["request_id"]: item
        for item in list_request_results(include_simulations=False)
        if item["request_id"] in request_id_set
    }
    forced_ids = DEMO_REQUEST_IDS if reprocess_demo else set()
    failures = []

    OFFICIAL_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with FinancialAgent() as agent:
        usage_before = agent.controller.daily_usage()

        for start in range(0, len(all_requests), 25):
            stable_batch = all_requests[start:start + 25]
            pending_batch = [
                item for item in stable_batch
                if item["request_id"] not in existing
                or item["request_id"] in forced_ids
            ]
            if not pending_batch:
                continue

            batch_results = process_batch_with_retry(
                agent,
                stable_batch,
                pending_batch
            )
            for result in batch_results:
                if result.get("technical_failure"):
                    failures.append(result)
                    continue
                sanitized = sanitize_result(result)
                persisted = save_request_result(
                    sanitized,
                    is_simulation=False,
                    replace=sanitized["request_id"] in forced_ids
                )
                existing[persisted["request_id"]] = persisted

            processed, _ = write_predictions(request_id_set)
            write_run_state(len(all_requests), processed, len(failures))

        usage_after = agent.controller.daily_usage()

    with TECHNICAL_FAILURES_PATH.open(
        "w", encoding="utf-8-sig", newline=""
    ) as output:
        writer = csv.DictWriter(
            output,
            fieldnames=["request_id", "error"]
        )
        writer.writeheader()
        writer.writerows({
            "request_id": item["request_id"],
            "error": item["error"]
        } for item in failures)

    processed, prediction_path = write_predictions(request_id_set)
    write_run_state(len(all_requests), processed, len(failures))
    print(json.dumps({
        "processed": processed,
        "technical_failures": len(failures),
        "api_calls": usage_after - usage_before,
        "prediction_file": str(prediction_path)
    }, ensure_ascii=False))


def check_demo_cache():
    requests_by_id = {
        item["request_id"]: item
        for item in read_all_requests()
    }
    requests = [requests_by_id[item] for item in DEMO_REQUEST_ORDER]
    with FinancialAgent() as agent:
        cached = get_cached_interpretations(requests, agent.controller)
        usage = agent.controller.daily_usage()
    print(json.dumps({
        "demo_requests": len(requests),
        "cached_without_api": cached is not None,
        "api_usage": usage
    }, ensure_ascii=False))


def validate_final_sample():
    """Evaluate only the held-out IDs; reference answers are read afterwards."""

    validation_dir = Path("outputs") / "avaliacao_agente" / "validacao_final"
    split_path = (
        Path("outputs") / "avaliacao_agente"
        / "baseline_pre_recuperacao_fornecedor"
        / "amostra_validacao_final.csv"
    )
    reference_path = Path("data") / "raw" / "treino" / "respostas_treino.csv"
    validation_dir.mkdir(parents=True, exist_ok=True)

    with split_path.open(encoding="utf-8-sig", newline="") as source:
        validation_ids = [row["id_pedido"] for row in csv.DictReader(source)]
    if len(validation_ids) != 60 or len(set(validation_ids)) != 60:
        raise ValueError("Expected exactly 60 unique validation IDs")

    requests_by_id = {
        item["request_id"]: item
        for item in read_all_requests()
    }
    validation_requests = [requests_by_id[item] for item in validation_ids]
    records, failures = [], []

    with FinancialAgent() as agent:
        usage_before = agent.controller.daily_usage()
        for start in range(0, len(validation_requests), 25):
            batch = validation_requests[start:start + 25]
            for result in process_batch_with_retry(agent, batch, batch):
                if result.get("technical_failure"):
                    failures.append(result)
                    continue
                payment = result["decision"].get("selected_payment") or {}
                records.append({
                    "id_pedido": result["request_id"],
                    "acao_prevista": result["decision"]["action"],
                    "protocolo_previsto": payment.get("protocolo", ""),
                    "arquivo_previsto": Path(
                        payment["source_file"]
                    ).name if payment.get("source_file") else "",
                    "justificativa_agente": result["decision"]["reason"],
                    "tempo_processamento": result["processing_time"]
                })
        usage_after = agent.controller.daily_usage()

    with reference_path.open(encoding="utf-8-sig", newline="") as source:
        reference_by_id = {
            row["id_pedido"]: row
            for row in csv.DictReader(source)
        }

    rows = []
    for record in records:
        reference = reference_by_id[record["id_pedido"]]
        rows.append({**record,
            "acao_esperada": reference["acao"],
            "protocolo_esperado": reference["protocolo"],
            "arquivo_esperado": reference["arquivo"]
        })

    with (validation_dir / "resultados_validacao_final.csv").open(
        "w", encoding="utf-8-sig", newline=""
    ) as output:
        writer = csv.DictWriter(output, fieldnames=[
            "id_pedido", "acao_esperada", "acao_prevista",
            "protocolo_esperado", "protocolo_previsto",
            "arquivo_esperado", "arquivo_previsto",
            "justificativa_agente", "tempo_processamento"
        ])
        writer.writeheader()
        writer.writerows(rows)

    actions = ["enviar", "pedir_informacao", "escalar"]
    matrix = {
        expected: {predicted: 0 for predicted in actions}
        for expected in actions
    }
    for row in rows:
        matrix[row["acao_esperada"]][row["acao_prevista"]] += 1

    completed = len(rows)
    by_action = []
    for action in actions:
        true_positive = matrix[action][action]
        false_positive = sum(
            matrix[expected][action]
            for expected in actions if expected != action
        )
        false_negative = sum(
            matrix[action][predicted]
            for predicted in actions if predicted != action
        )
        precision = true_positive / (true_positive + false_positive) if true_positive + false_positive else 0
        recall = true_positive / (true_positive + false_negative) if true_positive + false_negative else 0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0
        by_action.append({
            "acao": action, "precisao": precision,
            "recall": recall, "f1": f1
        })

    protocol_denominator = sum(bool(row["protocolo_esperado"]) for row in rows)
    file_denominator = sum(bool(row["arquivo_esperado"]) for row in rows)
    metrics = {
        "coverage": completed / len(validation_ids),
        "completed": completed,
        "technical_failures": len(failures),
        "accuracy": sum(matrix[action][action] for action in actions) / completed if completed else 0,
        "f1_macro": sum(item["f1"] for item in by_action) / len(actions),
        "unsafe_sends": sum(
            row["acao_prevista"] == "enviar"
            and row["acao_esperada"] != "enviar"
            for row in rows
        ),
        "incorrect_protocol_sends": sum(
            row["acao_prevista"] == "enviar"
            and bool(row["protocolo_esperado"])
            and row["protocolo_previsto"] != row["protocolo_esperado"]
            for row in rows
        ),
        "incorrect_file_sends": sum(
            row["acao_prevista"] == "enviar"
            and bool(row["arquivo_esperado"])
            and row["arquivo_previsto"] != row["arquivo_esperado"]
            for row in rows
        ),
        "exact_protocol_matches": sum(
            bool(row["protocolo_esperado"])
            and row["protocolo_previsto"] == row["protocolo_esperado"]
            for row in rows
        ),
        "protocol_denominator": protocol_denominator,
        "exact_file_matches": sum(
            bool(row["arquivo_esperado"])
            and row["arquivo_previsto"] == row["arquivo_esperado"]
            for row in rows
        ),
        "file_denominator": file_denominator,
        "api_calls": usage_after - usage_before
    }

    with (validation_dir / "metricas.json").open("w", encoding="utf-8") as output:
        json.dump(metrics, output, ensure_ascii=False, indent=2)
    with (validation_dir / "metricas_por_acao.csv").open(
        "w", encoding="utf-8-sig", newline=""
    ) as output:
        writer = csv.DictWriter(output, fieldnames=["acao", "precisao", "recall", "f1"])
        writer.writeheader()
        writer.writerows(by_action)
    with (validation_dir / "matriz_confusao.csv").open(
        "w", encoding="utf-8-sig", newline=""
    ) as output:
        writer = csv.DictWriter(output, fieldnames=["esperada", *actions])
        writer.writeheader()
        for expected in actions:
            writer.writerow({"esperada": expected, **matrix[expected]})
    with (validation_dir / "falhas_tecnicas.csv").open(
        "w", encoding="utf-8-sig", newline=""
    ) as output:
        writer = csv.DictWriter(output, fieldnames=["request_id", "error"])
        writer.writeheader()
        writer.writerows({
            "request_id": item["request_id"],
            "error": item["error"]
        } for item in failures)

    print(json.dumps(metrics, ensure_ascii=False))

def export_official_predictions():

    requests = list(read_all_requests())

    request_ids = {
        item["request_id"]
        for item in requests
    }

    if len(requests) != 8000 or len(request_ids) != 8000:
        raise ValueError(
            "Expected exactly 8,000 unique official requests"
        )

    processed, target = write_predictions(request_ids)

    if processed != 8000:
        raise ValueError(
            "Official processing is incomplete"
        )

    print(json.dumps({
        "processed": processed,
        "exported_predictions": 7800,
        "excluded_training_requests": 200,
        "api_calls": 0,
        "prediction_file": str(target)
    }, ensure_ascii=False))

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--process-official", action="store_true")
    parser.add_argument("--reprocess-demo", action="store_true")
    parser.add_argument("--check-demo-cache", action="store_true")
    parser.add_argument("--validate-final", action="store_true")
    parser.add_argument("--export-predictions", action="store_true")
    arguments = parser.parse_args()

    if arguments.export_predictions:
        export_official_predictions()
    elif arguments.check_demo_cache:
        check_demo_cache()
    elif arguments.validate_final:
        validate_final_sample()
    elif arguments.process_official:
        process_official_requests(
            reprocess_demo=arguments.reprocess_demo
        )
    else:
        parser.print_help()