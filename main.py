from collections import Counter

from src.readers import (
    find_files,
    read_txt,
    decode_txt,
    RECEIPTS_DIR
)


def main():
    files = [
        file for file in find_files(RECEIPTS_DIR)
        if file.suffix.lower() == ".txt"
    ]

    records = []

    print("\nFILE COUNT DIFFERENCES")
    print("-" * 60)

    for file in files:
        file_records = read_txt(file)
        records.extend(file_records)

        try:
            text = file.read_bytes().decode("utf-8")
        except UnicodeDecodeError:
            text = file.read_bytes().decode("latin-1")

        lines = [
            line for line in text.splitlines()
            if line.strip()
        ]

        has_header = bool(
            lines and
            lines[0].lower().startswith("protocolo;")
        )

        expected = len(lines) - int(has_header)
        extracted = len(file_records)

        if expected != extracted:
            print(f"\nFile: {file.name}")
            print(f"Expected: {expected}")
            print(f"Extracted: {extracted}")
            print(f"Difference: {extracted - expected}")

    print("\nTXT EXTRACTION SUMMARY")
    print("-" * 60)

    print(f"Files: {len(files)}")
    print(f"Total records: {len(records)}")

    status = Counter(
        record["status"]
        for record in records
    )

    for name, count in status.items():
        print(f"{name}: {count}")

    print("\nSTATUS BY LAYOUT")
    print("-" * 60)

    layout_status = Counter(
        (record["layout"], record["status"])
        for record in records
    )

    for (layout, status), count in sorted(
        layout_status.items()
    ):
        print(f"{layout} | {status}: {count}")

    print("\nDELIMITER RECOVERY FAILURES")
    print("-" * 60)

    failures = [
        record for record in records
        if record["error"] ==
        "No unambiguous delimiter recovery"
    ]

    print(f"Total failures: {len(failures)}")

    for record in failures[:20]:
        print(f"\nFile: {record['source_file']}")
        print(f"Line: {record['record_index']}")
        print(f"Content: {record['raw_data']}")


if __name__ == "__main__":
    main()