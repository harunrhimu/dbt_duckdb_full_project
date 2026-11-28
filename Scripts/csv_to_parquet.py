"""Convert the Olist CSV files in data/raw/ into Parquet files.

Parquet is columnar, compressed and type-aware, so files are much smaller and load
faster than CSV. This script writes  <name>.parquet  next to each  <name>.csv  in
data/raw/ (e.g. orders_dataset.csv -> orders_dataset.parquet).

Run it from the repo root (H:\\dbtProject):

    uv run python Scripts/csv_to_parquet.py
    uv run python Scripts/csv_to_parquet.py --compression snappy
    # regenerate Parquet from the untouched originals, straight into data/raw:
    uv run python Scripts/csv_to_parquet.py --raw-dir "H:/Data Analyst/Datasets" --out-dir data/raw

Then load the Parquet files into DuckDB with:
    uv run python Scripts/ingest_olist.py
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import duckdb

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RAW_DIR = PROJECT_ROOT / "data" / "raw"


def sql_path(path: Path) -> str:
    """DuckDB is happiest with forward slashes, even on Windows."""
    return str(path).replace("\\", "/")


def human(num_bytes: float) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if abs(num_bytes) < 1024:
            return f"{num_bytes:,.1f} {unit}"
        num_bytes /= 1024
    return f"{num_bytes:,.1f} TB"


def convert_all(raw_dir: Path, compression: str = "zstd", out_dir: Path | None = None) -> int:
    csv_files = sorted(raw_dir.glob("*.csv"))
    if not csv_files:
        print(f"[!] No CSV files found in: {raw_dir}")
        return 1

    target_dir = out_dir if out_dir is not None else raw_dir
    target_dir.mkdir(parents=True, exist_ok=True)

    print(f"[i] CSV dir     : {raw_dir}")
    print(f"[i] Parquet dir : {target_dir}")
    print(f"[i] Compression : {compression}")
    print(f"[i] Found {len(csv_files)} CSV file(s)\n")

    con = duckdb.connect()  # in-memory: we are only shuffling files
    failures = 0
    total_in = 0
    total_out = 0
    try:
        for csv_path in csv_files:
            parquet_path = target_dir / f"{csv_path.stem}.parquet"
            started = time.perf_counter()
            try:
                con.execute(
                    f"""
                    COPY (
                        SELECT * FROM read_csv_auto('{sql_path(csv_path)}', header = true)
                    ) TO '{sql_path(parquet_path)}'
                        (FORMAT PARQUET, COMPRESSION {compression});
                    """
                )
                in_size = csv_path.stat().st_size
                out_size = parquet_path.stat().st_size
                total_in += in_size
                total_out += out_size
                elapsed = time.perf_counter() - started
                print(
                    f"  [OK] {parquet_path.name:<40} "
                    f"{human(in_size):>10} -> {human(out_size):>10}  ({elapsed:4.2f}s)"
                )
            except Exception as exc:  # noqa: BLE001 - report and keep going
                failures += 1
                print(f"  [XX] {parquet_path.name:<40} FAILED: {exc}")
    finally:
        con.close()

    print()
    if failures:
        print(f"[!] Finished with {failures} failure(s).")
        return 1
    ratio = (total_out / total_in) if total_in else 0
    print(
        f"[OK] Wrote {len(csv_files)} Parquet file(s): "
        f"{human(total_in)} -> {human(total_out)} ({ratio:.0%} of CSV size)."
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Convert Olist CSV files to Parquet.")
    parser.add_argument(
        "--raw-dir",
        type=Path,
        default=DEFAULT_RAW_DIR,
        help=f"Folder containing the CSV files (default: {DEFAULT_RAW_DIR})",
    )
    parser.add_argument(
        "--compression",
        default="zstd",
        choices=["zstd", "snappy", "gzip", "lz4", "uncompressed"],
        help="Parquet compression codec (default: zstd)",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="Where to write the .parquet files (default: same folder as the CSVs)",
    )
    args = parser.parse_args(argv)

    if not args.raw_dir.is_dir():
        print(f"[!] Raw directory does not exist: {args.raw_dir}")
        return 1

    return convert_all(args.raw_dir, args.compression, args.out_dir)


if __name__ == "__main__":
    sys.exit(main())
