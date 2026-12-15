from collections import Counter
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


if __name__ == "__main__":
    inspect_excel_epochs()
    test_integrated_normalizer()