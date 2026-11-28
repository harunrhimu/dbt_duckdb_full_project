# 🎛️ The dbt Command Belt — 9 Core Commands

A practical guide to the nine commands on the dbt belt: **what each one does, when & why you run it,
and exactly which folders it touches on every run.**

This guide is written for **this repository**, so all paths are the real paths of your machine.

---

## 📍 First, know where things live

| Thing | Path |
|---|---|
| Repo / uv project root | `H:\dbtProject` |
| **dbt project root** (has `dbt_project.yml`) | `H:\dbtProject\analytics` |
| dbt project name | `analytics` |
| dbt profile name | `analytics` |
| Profiles file | `C:\Users\harunrhimu\.dbt\profiles.yml` |
| **Warehouse (dev)** — DuckDB file | `H:\dbtProject\data\dev.duckdb` |
| Build artifacts | `H:\dbtProject\analytics\target\` |
| Run logs | `H:\dbtProject\analytics\logs\dbt.log` |
| Virtual env (uv-managed) | `H:\dbtProject\.venv` |
| dbt version / adapter | `1.12.7` / `duckdb 1.11.1` |

> ⚠️ **The #1 gotcha in this repo:** dbt looks for `dbt_project.yml` **in the folder you are standing in**.
> Your project file lives in `analytics\`, **not** in the repo root. That is why running dbt from
> `H:\dbtProject` fails with *"No dbt_project.yml found at expected path"*.

### ✅ How to run dbt here (pick one)

```powershell
# Option A — cd into the project (recommended)
cd H:\dbtProject\analytics
dbt <command>

# Option B — stay at the root and point dbt at the project
cd H:\dbtProject
uv run dbt --project-dir analytics <command>
```

Everything below assumes **Option A** (you are inside `H:\dbtProject\analytics`).

---

## 🗺️ Folder impact map (who reads / writes what)

| Folder / file | Read by | Written / deleted by |
|---|---|---|
| `analytics\models\` | init(new), ls, run, test, show, compile | *(only you write source .sql here)* |
| `analytics\seeds\` | seed | *(only you add .csv here)* |
| `analytics\snapshots\` | snapshot* | *(only you)* |
| `analytics\tests\` | test | *(only you)* |
| `analytics\macros\` | ls, run, test, show, compile | *(only you)* |
| `analytics\analyses\` | compile | *(only you)* |
| `analytics\dbt_project.yml` | **every** command | init (creates it) |
| `analytics\target\` | *(rarely)* | ls, seed, run, test, show, compile → write; **clean → deletes** |
| `analytics\dbt_packages\` | run, test, etc. (if packages) | deps → creates; **clean → deletes** |
| `analytics\logs\dbt.log` | *(you read it)* | **every** command appends |
| `C:\Users\harunrhimu\.dbt\profiles.yml` | debug, run, seed, test, show, compile | init (creates/updates) |
| `H:\dbtProject\data\dev.duckdb` (warehouse) | test, show (SELECT) | **seed → tables**, **run → views/tables** |

\* `dbt snapshot` isn't one of the nine, but it's listed for completeness.

---

## ⚡ TL;DR cheat sheet

| # | Command | One-liner | Touches warehouse DB? | Main folder effect |
|---|---|---|---|---|
| 1 | `dbt init` | Scaffold a brand-new project | No | Creates a new project folder + `models/…`, `dbt_project.yml` |
| 2 | `dbt ls` | List everything in the project | No (read-only) | Writes `target/manifest.json`, `logs/` |
| 3 | `dbt debug` | Config + connection smoke test | No (connection only) | Writes `logs/` only |
| 4 | `dbt seed` | Load `seeds/*.csv` as tables | **Yes — creates tables** | Writes DB + `target/`, `logs/` |
| 5 | `dbt run` | Build every model (view/table) | **Yes — creates views/tables** | Writes `target/compiled`, `target/run`, DB, `logs/` |
| 6 | `dbt test` | Run declared data tests | No (runs SELECTs) | Writes `target/`, `logs/` |
| 7 | `dbt show` | Preview a model's rows | No (runs SELECT) | Writes `target/compiled`, `logs/` |
| 8 | `dbt compile` | Render SQL, run nothing | No* | Writes `target/compiled`, `target/manifest.json`, `logs/` |
| 9 | `dbt clean` | Wipe build artifacts | No | **Deletes** `target/` and `dbt_packages/` |

\* `dbt compile` may open a connection for "introspective" queries but does not build models.

---

# The Nine Commands

---

## 1. 🏗️ `dbt init` — scaffold a brand-new dbt project

**What it does**
Creates a fresh, ready-to-use dbt project folder with the standard skeleton (`models/`, `seeds/`,
`snapshots/`, `macros/`, `analyses/`, `tests/`, a `dbt_project.yml`, a `README.md`, and a `.gitignore`).
It also walks you through choosing an adapter and writes/updates your `profiles.yml`.

**When to run it**
**Once per project**, at the very beginning. In this repo you already ran it (`dbt init analytics`),
which is exactly where `H:\dbtProject\analytics\` came from. You normally never run it again here.

**Why**
It saves you from hand-building the folder structure and generates a valid starting `dbt_project.yml`.

**Folders it impacts**
- **Creates:** a new folder `analytics\` containing `models\example\` (with sample `.sql` + `schema.yml`),
  `seeds\`, `snapshots\`, `macros\`, `analyses\`, `tests\`, `dbt_project.yml`, `README.md`, `.gitignore`.
- **Creates/updates:** `C:\Users\harunrhimu\.dbt\profiles.yml` (added the `analytics:` profile you now use).
- **Warehouse:** none — it does not touch `data\dev.duckdb`.

**Example**
```powershell
# from the repo root, so the project lands in H:\dbtProject\analytics
cd H:\dbtProject
dbt init analytics
```

**Gotcha:** it's interactive (asks for the adapter, e.g. `duckdb`). It only creates the `example`
sample models — it does **not** create `staging/`, `marts/`, etc. Those are conventions you add yourself.

---

## 2. 📋 `dbt ls` — list everything the project contains

**What it does**
Prints the resources dbt can see (models, seeds, tests, snapshots, sources…) as a list of unique names
like `analytics.example.my_first_dbt_model`. `dbt list` is the long form; `dbt ls` is the alias.

**When to run it**
- To confirm dbt is discovering your models at all.
- To test `--select` / `--exclude` syntax before running the real thing.
- When a model "isn't running" and you need to see whether dbt even sees it.

**Why**
It's a fast, cheap, **read-only** way to inspect the project graph without changing anything.

**Folders it impacts**
- **Reads:** `models\`, `seeds\`, `snapshots\`, `tests\`, `macros\`, `dbt_project.yml`.
- **Writes:** `target\manifest.json` and `target\partial_parse.msgpack` (parse cache) + `logs\dbt.log`.
- **Warehouse:** **none**. It never connects to or changes `data\dev.duckdb`.

**Example**
```powershell
dbt ls                       # everything
dbt ls --resource-type model # models only
dbt ls --select my_first_dbt_model
dbt ls --output json         # machine-readable
```

---

## 3. 🩺 `dbt debug` — config + connection smoke test

**What it does**
A health check: reports dbt version, Python, OS, which `profiles.yml` and `dbt_project.yml` it found,
the adapter, the resolved connection, and finally a live connection test to the warehouse.

**When to run it**
**First**, right after setup, and **any time something breaks** — especially the
*"No dbt_project.yml found"* or profile/connection errors. It tells you instantly **which folder**
dbt is reading and whether the DB connection works.

**Why**
It isolates *environment/config* problems from *SQL/model* problems. "All checks passed!" means the
plumbing is fine and any remaining error is in your SQL.

**Folders it impacts**
- **Reads:** `analytics\dbt_project.yml`, `C:\Users\harunrhimu\.dbt\profiles.yml`.
- **Writes:** `logs\dbt.log` only. (Effectively no `target\` changes.)
- **Warehouse:** opens and immediately closes a connection to `data\dev.duckdb`. **No data changes.**

**Real output from this repo (note the "using" lines — they show *what* dbt resolved):**
```text
Using profiles.yml file at  C:\Users\harunrhimu\.dbt\profiles.yml
Using dbt_project.yml file at H:\dbtProject\analytics\dbt_project.yml
adapter type: duckdb
adapter version: 1.11.1
  profiles.yml file [OK found and valid]
  dbt_project.yml file [OK found and valid]
  - git [OK found]
Connection:
  database: dev
  schema: main
  path: ../data/dev.duckdb          # → resolves to H:\dbtProject\data\dev.duckdb
  Connection test: [OK connection ok]
All checks passed!
```

**Example**
```powershell
dbt debug
```

---

## 4. 🌱 `dbt seed` — load `seeds\*.csv` as tables

**What it does**
Reads every `.csv` file in `seeds\` and loads it into the warehouse as a table (by default in the `main`
schema, named after the file). It's for small, static reference data — country codes, currency maps,
lookup tables — that you want to version-control alongside your models.

**When to run it**
- When you add or change a `.csv` in `seeds\`.
- **Before** `dbt run` if any model references a seed via `{{ ref('my_seed') }}`.
- Whenever you change seed data and want the table refreshed.

**Why**
Keeps small lookup data in your repo (source-controlled) instead of manually importing it.

**Folders it impacts**
- **Reads:** `seeds\*.csv` and the `seeds:` config in `dbt_project.yml` (e.g. `+column_types`, `+schema`).
- **Writes:** `target\` run artifacts + `target\manifest.json` + `target\run_results.json`; appends `logs\dbt.log`.
- **Warehouse:** **creates/replaces tables** in `H:\dbtProject\data\dev.duckdb` (schema `main`).

**Example**
```powershell
dbt seed                          # load all seeds
dbt seed --select country_codes   # just one
dbt seed --full-refresh           # drop & recreate from scratch
```

> ⚠️ **Right now:** `analytics\seeds\` contains only `.gitkeep` — **there are no CSVs yet**, so
> `dbt seed` reports nothing to load. Drop a `my_lookup.csv` in `analytics\seeds\` and re-run to get
> the `main.my_lookup` table. The table name always comes from the CSV file name.

---

## 5. ⚙️ `dbt run` — build every model into the warehouse

**What it does**
Compiles each model (`models\**\*.sql`), turns the Jinja/`ref()` into real SQL, and **executes it** in the
warehouse — creating or replacing the model as a **view** or **table** (per your `dbt_project.yml` config).

**When to run it**
- After you add or edit a model.
- After `dbt seed` when models depend on seeds.
- As the main "build the transformation layer" command. This is the one you run most often.

**Why**
It's the heart of dbt: it materializes your analytics logic as queryable objects in the database.

**Folders it impacts**
- **Reads:** `models\`, `macros\`, `dbt_project.yml`, and the warehouse tables/seeds models reference.
- **Writes:**
  - `analytics\target\compiled\` → the rendered (Jinja-resolved) SQL
  - `analytics\target\run\` → the exact SQL that was executed
  - `analytics\target\manifest.json`, `run_results.json`, `graph_summary.json`, `semantic_manifest.json`
  - `analytics\logs\dbt.log`
- **Warehouse:** **creates/replaces views & tables** in `H:\dbtProject\data\dev.duckdb` (schema `main`).

**Example**
```powershell
dbt run                                    # everything
dbt run --select my_first_dbt_model        # one model
dbt run --select my_first_dbt_model+       # that model + everything downstream
dbt run --exclude my_second_dbt_model      # all except one
dbt run --full-refresh                     # rebuild incremental models from scratch
```

**Gotcha:** changing a model's materialization (e.g. view → table) takes effect on the next `dbt run`;
incremental models may need `--full-refresh`.

---

## 6. 🧪 `dbt test` — run the tests the project declares

**What it does**
Executes your data-quality tests. Two kinds:
- **Generic tests** declared in a `schema.yml` (e.g. `not_null`, `unique`, `accepted_values`, `relationships`)
- **Singular tests** — standalone SQL files in `tests\` that should return **zero** rows to pass

**When to run it**
- **After** `dbt run` (tests assume the models exist).
- Before trusting/publishing data, or in CI.
- After loading new data, to catch broken keys, nulls, duplicates, orphaned relationships.

**Why**
It turns "I think the data is fine" into "the data is verified" — automatically.

**Folders it impacts**
- **Reads:** `models\` + `schema.yml` (generic tests), `tests\` (singular tests), `macros\`.
- **Writes:** `target\run\` + `target\run_results.json` + `target\manifest.json`; appends `logs\dbt.log`.
- **Warehouse:** runs **SELECT** queries against `data\dev.duckdb`. **Creates no tables** — it only reads.

**Example**
```powershell
dbt test                             # all tests
dbt test --select my_first_dbt_model # tests for one model
dbt test --select source:raw         # tests for a source
```

> 💡 Bonus (not one of the nine, but very common): `dbt build` = `seed` + `run` + `test`
> (+ `snapshot`) **in dependency order**, and skips downstream steps for any node that fails.

---

## 7. 👁️ `dbt show` — preview a model's rows in the terminal

**What it does**
Compiles the chosen model (or an inline query), runs it against the warehouse wrapped in a
`SELECT ... LIMIT n`, and **prints the rows right in your terminal**. It builds nothing.

**When to run it**
- Quick sanity check: "does this model return what I expect?" without opening DuckDB.
- Spot-check a model right after editing it.
- Debug a surprising result while iterating.

**Why**
Fastest feedback loop — you see real data without materializing a table or leaving the CLI.

**Folders it impacts**
- **Reads:** the model's `.sql` + anything it `ref()`s.
- **Writes:** `target\compiled\` + `logs\dbt.log`.
- **Warehouse:** runs a **read-only** query on `data\dev.duckdb`. **Creates no tables.**

**Example**
```powershell
dbt show --select my_first_dbt_model     # preview a model
dbt show --select my_first_dbt_model --limit 25
dbt show --inline "select 1 as x"        # ad-hoc query
dbt show --select my_first_dbt_model --limit 0   # no limit (all rows)
```

> ⚠️ Two gotchas:
> 1. `dbt show` **requires** `--select` or `--inline` — a bare `dbt show` will error.
> 2. It must run **from the project folder** (`analytics\`), or it hits the *"No dbt_project.yml found"* error.
>    Default preview size is 5 rows; use `--limit` to change it (`0` = all).

---

## 8. 🖊️ `dbt compile` — write the SQL, run nothing

**What it does**
Renders the Jinja `{{ ... }}`, `ref()`, `source()`, macros etc. into pure, executable SQL and writes it to
`target\compiled\`. It **does not execute** the models — no tables/views are built.

**When to run it**
- To inspect exactly what SQL dbt generates from your model (great for learning Jinja/`ref`).
- To debug macros or unexpected SQL.
- To generate SQL for an external tool/scheduler that will run it itself.
- When you want to validate a model compiles without paying the cost of running it.

**Why**
Separates "is my SQL correct?" from "did it run successfully?" — a free, no-side-effect check.

**Folders it impacts**
- **Reads:** `models\`, `macros\`, `analyses\`, `dbt_project.yml`.
- **Writes:** `analytics\target\compiled\**` + `target\manifest.json` + `logs\dbt.log`.
- **Warehouse:** **no models built**. (dbt may open a connection for small "introspective" metadata
  queries; use `--no-introspect` on a target with no DB if needed.)

**Example**
```powershell
dbt compile                              # everything
dbt compile --select my_first_dbt_model  # one model
# then open:  analytics\target\compiled\analytics\models\example\my_first_dbt_model.sql
```

---

## 9. 🧹 `dbt clean` — wipe the build artifacts

**What it does**
Deletes the directories listed under `clean-targets` in `dbt_project.yml`. In this project that is:

```yaml
clean-targets:
  - "target"
  - "dbt_packages"
```

**When to run it**
- When `target\` looks stale/corrupt or behaves oddly ("it's still using the old model").
- Before committing, to keep build artifacts out of the way (they're regenerated anyway).
- Before a clean dependency reinstall (`dbt clean` → `dbt deps`).

**Why**
`target\` and `dbt_packages\` are **disposable** — everything in them is rebuilt by `dbt run`/`dbt deps`.
Removing them forces a fresh, from-scratch build.

**Folders it impacts**
- **Deletes:** `analytics\target\` and `analytics\dbt_packages\` (this project has no `dbt_packages\` yet).
- **Does NOT touch:** `models\`, `seeds\`, `snapshots\`, `macros\`, `dbt_project.yml`, the warehouse DB, or `logs\`.
- **Warehouse:** none.

**Example**
```powershell
dbt clean          # remove target/ + dbt_packages/
dbt deps           # (optional) reinstall packages afterwards
dbt run            # rebuild target/ from scratch
```

> **Note:** `dbt clean` is safe for your work — your models, seeds and SQL are never deleted. It only removes
> generated build output.

---

# 🔁 Putting it together — a typical workflow

```text
1. (once)      dbt init analytics          → scaffold the project
2. (once/name) dbt debug                   → confirm config + connection   ✅ All checks passed!
3.             dbt seed                    → load reference CSVs as tables  (when you have seeds)
4.  edit  ───► models\...\my_model.sql     → your SQL lives here
5.             dbt compile                 → eyeball the generated SQL (no run)
6.             dbt show --select my_model  → preview rows in the terminal
7.             dbt run                     → build views/tables into DuckDB
8.             dbt test                    → verify data quality
9.  trouble?   dbt clean                   → nuke target/ and rebuild
   anytime     dbt ls                      → see everything dbt knows about
```

## 🧭 Which command for which situation?

| You want to… | Run |
|---|---|
| Start a new project | `dbt init` |
| Fix "nothing works / can't connect" | `dbt debug` |
| Check what dbt sees | `dbt ls` |
| Load reference CSVs | `dbt seed` |
| Build/refresh your models | `dbt run` |
| Validate the data | `dbt test` |
| Peek at a model's output | `dbt show --select …` |
| See the raw generated SQL | `dbt compile` |
| Clear stale build files | `dbt clean` |

## 📌 Golden rules for this repo

1. **Run dbt from `H:\dbtProject\analytics`** (or pass `--project-dir analytics`). The `dbt_project.yml`
   lives there — not in the repo root.
2. **The warehouse is `H:\dbtProject\data\dev.duckdb`** (from `path: ../data/dev.duckdb` in your profile).
3. **`target\`, `logs\`, `dbt_packages\` are generated** — never hand-edit them; they're safe to delete.
4. **`dbt seed` currently has nothing to load** — `analytics\seeds\` has no CSVs yet.



