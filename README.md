# dbt_duckdb_full_project

A simple dbt project using **DuckDB** on the **Olist** e-commerce dataset.

## How it works

1. Convert the raw Olist CSV files to Parquet.
2. Load the Parquet files into DuckDB under a `raw` schema.
3. Transform them with dbt.

## Project structure

```
dbtProject/
├── data/                # raw Parquet files + dev.duckdb  (gitignored)
├── Scripts/             # Python loader scripts
│   ├── csv_to_parquet.py    # CSV -> Parquet
│   └── ingest_olist.py      # Parquet -> DuckDB (raw schema)
├── analytics/           # the dbt project
│   ├── dbt_project.yml
│   └── models/
└── pyproject.toml       # Python dependencies (managed with uv)
```

## Requirements

- Python 3.12
- [uv](https://docs.astral.sh/uv/) (manages the virtual env and dependencies)

## Setup

```powershell
uv sync
```

## Load the data

```powershell
# CSV -> Parquet (CSVs live in data/raw, or point --raw-dir at them)
uv run python Scripts/csv_to_parquet.py --raw-dir "<path-to-csvs>" --out-dir data/raw

# Parquet -> DuckDB  (creates the raw schema tables)
uv run python Scripts/ingest_olist.py
```

## Run dbt

```powershell
cd analytics
dbt run
dbt test
```

## Database

- Warehouse: `data/dev.duckdb`
- Raw tables: `raw.olist_*`
- dbt profile: `analytics` (in `~/.dbt/profiles.yml`)

## Docs

See [`dbt-command-belt.md`](dbt-command-belt.md) for a guide to the nine core dbt commands.
