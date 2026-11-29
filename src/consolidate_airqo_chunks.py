"""
Consolidate original AirQo PM2.5 CSV chunks into a single master dataset.

Safety features:
- Does not modify source chunks.
- Dry-run is the default.
- Requires --write to save the output.
- Refuses to overwrite an existing output file.
- Validates column consistency.
- Records the source chunk filename for traceability.
"""

import argparse
from pathlib import Path
import sys

import pandas as pd


REQUIRED_COLUMNS = {
    "site_name",
    "latitude",
    "longitude",
    "pm2_5_calibrated_value",
    "pm2_5",
    "datetime",
    "site_id",
    "network",
    "device_name",
    "frequency",
}


def consolidate_chunks(input_dir: Path, output_file: Path, write: bool = False):
    input_dir = Path(input_dir)
    output_file = Path(output_file)

    files = sorted(input_dir.glob("chunk_*.csv"))

    if not files:
        raise FileNotFoundError(f"No chunk CSV files found in: {input_dir}")

    print(f"Chunk files found: {len(files)}")
    print(f"Output destination: {output_file}")
    print(f"Mode: {'WRITE' if write else 'DRY RUN'}")
    print("-" * 60)

    dataframes = []
    reference_columns = None
    total_rows = 0

    for i, file in enumerate(files, start=1):
        df = pd.read_csv(file)

        current_columns = set(df.columns)

        missing_required = REQUIRED_COLUMNS - current_columns
        if missing_required:
            raise ValueError(
                f"Required columns missing in {file.name}: "
                f"{sorted(missing_required)}"
            )

        if reference_columns is None:
            reference_columns = list(df.columns)
        elif current_columns != set(reference_columns):
            raise ValueError(
                f"Column mismatch detected in {file.name}. "
                "Consolidation stopped."
            )

        df["source_chunk"] = file.name
        dataframes.append(df)
        total_rows += len(df)

        if i % 25 == 0 or i == len(files):
            print(f"Processed for validation: {i}/{len(files)} chunks")

    master_df = pd.concat(dataframes, ignore_index=True)

    print("\nVALIDATION SUMMARY")
    print("-" * 60)
    print(f"Chunks: {len(files):,}")
    print(f"Total records: {len(master_df):,}")
    print(f"Total columns: {len(master_df.columns)}")
    print(f"Source chunks recorded: {master_df['source_chunk'].nunique():,}")
    print(f"Rows accounted for: {total_rows == len(master_df)}")

    if master_df["source_chunk"].nunique() != len(files):
        raise ValueError("Source chunk traceability validation failed.")

    if len(master_df) != total_rows:
        raise ValueError("Record count validation failed.")

    if not write:
        print("\nDRY RUN COMPLETE.")
        print("No output file was written.")
        print("Use --write to create the master CSV.")
        return master_df

    if output_file.exists():
        raise FileExistsError(
            f"Output already exists; refusing to overwrite:\n{output_file}"
        )

    output_file.parent.mkdir(parents=True, exist_ok=True)
    master_df.to_csv(output_file, index=False)

    print("\nOUTPUT CREATED")
    print("-" * 60)
    print(f"File: {output_file}")
    print(f"Size: {output_file.stat().st_size:,} bytes")

    return master_df


def main():
    parser = argparse.ArgumentParser(
        description="Safely consolidate AirQo PM2.5 CSV chunks."
    )

    parser.add_argument(
        "--input-dir",
        required=True,
        help="Directory containing chunk_*.csv files",
    )

    parser.add_argument(
        "--output",
        required=True,
        help="Destination master CSV file",
    )

    parser.add_argument(
        "--write",
        action="store_true",
        help="Write output. Without this flag, only a dry run is performed.",
    )

    args = parser.parse_args()

    try:
        consolidate_chunks(
            input_dir=Path(args.input_dir),
            output_file=Path(args.output),
            write=args.write,
        )
    except Exception as exc:
        print(f"\nERROR: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
