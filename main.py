from collections import Counter

from src.readers import (
    RECEIPTS_DIR,
    find_files,
    read_xlsx
)


def main():

    files = [
        file
        for file in find_files(RECEIPTS_DIR)
        if file.suffix.lower() == ".xlsx"
    ]

    records = []

    for file in files:

        records.extend(read_xlsx(file))

    status_counts = Counter(
        record["status"]
        for record in records
    )

    classification_counts = Counter(
        record["classification"]
        for record in records
    )

    missing_fields_counts = Counter(
        field
        for record in records
        for field in record["missing_fields"]
    )

    rejection_counts = Counter(
        record["error"]
        for record in records
        if record["status"] == "rejected"
    )

    print("\nXLSX EXTRACTION SUMMARY")
    print("-" * 60)

    print(f"Files: {len(files)}")
    print(f"Total records: {len(records)}")

    for status in [
        "original",
        "recovered",
        "metadata",
        "rejected"
    ]:

        print(f"{status}: {status_counts[status]}")

    print("\nRECORD CLASSIFICATION")
    print("-" * 60)

    for classification, count in classification_counts.most_common():

        print(f"{classification}: {count}")

    print("\nMISSING FIELDS")
    print("-" * 60)

    for field, count in missing_fields_counts.most_common():

        print(f"{field}: {count}")

    print("\nREJECTION REASONS")
    print("-" * 60)

    if rejection_counts:

        for reason, count in rejection_counts.most_common():

            print(f"{reason}: {count}")

    else:

        print("No rejected records")


if __name__ == "__main__":
    main()