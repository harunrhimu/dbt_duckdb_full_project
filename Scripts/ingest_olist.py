"""Load the Olist raw files into the DuckDB warehouse, under the `raw` schema.

Supports BOTH Parquet and CSV inputs. For each table it PREFERS the Parquet file
(smaller + faster) and falls back to the CSV automatically if no Parquet exists.

Pipeline:
    Scripts/csv_to_parquet.py   ->  creates  data/raw/<name>.parquet
    Scripts/ingest_olist.py     ->  loads  data/raw/<name>.(parquet|csv)  into DuckDB

Run from the repo root (H:\\dbtProject):

    uv run python Scripts/ingest_olist.py
    uv run python Scripts/ingest_olist.py --prefer csv
    uv run python Scripts/ingest_olist.py --raw-dir "H:/Data Analyst/Datasets"

Table name mapping (derived from the file stem):
    orders_dataset.(parquet|csv)                  ->  raw.olist_orders
    product_category_name_translation.parquet      ->  raw.olist_product_category_name_translation
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import duckdb

# --- paths resolve relative to this file, so the script works from anywhere ---
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RAW_DIR = PROJECT_ROOT / "data" / "raw"
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "dev.duckdb"
TABLE_PREFIX = "olist_"


def table_name_for(path: Path, prefix: str = TABLE_PREFIX) -> str:
    """Turn a raw file name into a table name: <entity>_dataset.* -> olist_<entity>."""
    stem = path.stem
    if stem.endswith("_dataset"):
        stem = stem[: -len("_dataset")]
    return f"{prefix}{stem}"


def sql_path(path: Path) -> str:
    """DuckDB is happiest with forward slashes, even on Windows."""
    return str(path).replace("\\", "/")


def reader_sql(path: Path) -> str:
    """DuckDB table function for the given file format."""
    if path.suffix.lower() == ".parquet":
        return f"read_parquet('{sql_path(path)}')"
    return f"read_csv_auto('{sql_path(path)}', header = true)"


def discover(raw_dir: Path) -> dict[str, dict[str, Path]]:
    """Map each table name to the available file(s) by format, e.g.
    {'olist_orders': {'parquet': ...orders_dataset.parquet, 'csv': ...orders_dataset.csv}}"""
    found: dict[str, dict[str, Path]] = {}
    for pattern, kind in (("*.parquet", "parquet"), ("*.csv", "csv")):
        for path in sorted(raw_dir.glob(pattern)):
            found.setdefault(table_name_for(path), {})[kind] = path
    return found


def load_all(
    raw_dir: Path,
    db_path: Path,
    schema: str = "raw",
    prefer: str = "parquet",
) -> int:
    files = discover(raw_dir)
    if not files:
        print(f"[!] No .parquet or .csv files found in: {raw_dir}")
        return 1

    print(f"[i] Raw dir  : {raw_dir}")
    print(f"[i] Database : {db_path}")
    print(f"[i] Schema   : {schema}")
    print(f"[i] Prefer   : {prefer}")
    print(f"[i] Found {len(files)} table(s)\n")

    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(db_path))
    failures = 0
    try:
        con.execute(f"CREATE SCHEMA IF NOT EXISTS {schema};")

        for table in sorted(files):
            kinds = files[table]
            chosen_kind = prefer if prefer in kinds else next(iter(kinds))
            src = kinds[chosen_kind]
            target = f"{schema}.{table}"
            started = time.perf_counter()
            try:
                con.execute(
                    f"CREATE OR REPLACE TABLE {target} AS "
                    f"SELECT * FROM {reader_sql(src)};"
                )
                rows = con.execute(f"SELECT count(*) FROM {target};").fetchone()[0]
                elapsed = time.perf_counter() - started
                print(
                    f"  [OK] {target:<48} {rows:>10,} rows  "
                    f"[{chosen_kind}: {src.name}]  ({elapsed:4.2f}s)"
                )
            except Exception as exc:  # noqa: BLE001 - report and keep going
                failures += 1
                print(f"  [XX] {target:<48} FAILED: {exc}")

        print()
        if failures:
            print(f"[!] Finished with {failures} failure(s).")
            return 1
        print(f"[OK] Loaded {len(files)} table(s) into the '{schema}' schema.")
        return 0
    finally:
        con.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Load Olist raw files (Parquet preferred, CSV fallback) into the DuckDB 'raw' schema."
    )
    parser.add_argument(
        "--raw-dir",
        type=Path,
        default=DEFAULT_RAW_DIR,
        help=f"Folder containing the .parquet/.csv files (default: {DEFAULT_RAW_DIR})",
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DB_PATH,
        help=f"DuckDB database file (default: {DEFAULT_DB_PATH})",
    )
    parser.add_argument(
        "--schema",
        default="raw",
        help="Target schema name (default: raw)",
    )
    parser.add_argument(
        "--prefer",
        default="parquet",
        choices=["parquet", "csv"],
        help="Which format to prefer when both exist (default: parquet)",
    )
    args = parser.parse_args(argv)

    if not args.raw_dir.is_dir():
        print(f"[!] Raw directory does not exist: {args.raw_dir}")
        return 1

    return load_all(args.raw_dir, args.db, args.schema, args.prefer)


if __name__ == "__main__":
    sys.exit(main())
