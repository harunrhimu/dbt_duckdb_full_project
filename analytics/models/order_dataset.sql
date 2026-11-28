-- Reads the raw Olist orders Parquet file directly.
-- The folder comes from the `olist_raw_dir` var (see dbt_project.yml), so the path
-- is absolute and works regardless of which directory dbt is run from.
select *
from read_parquet('{{ var("olist_raw_dir") }}/orders_dataset.parquet')