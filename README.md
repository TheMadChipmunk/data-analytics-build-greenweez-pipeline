## Context

In the previous unit, you learned dbt with Jaffle Shop — a clean, simple dataset designed for learning. Today you apply those exact same patterns to **Greenweez**, a real e-commerce company with multiple data sources, business-logic calculations, and messier data.

This is how analytics engineers actually work: learn a pattern on simple data, then apply it independently to production-complexity data. No more hand-holding — you know the patterns. Your job is to figure out how to apply them here.

You'll also work the way a real data team would: using a setup script instead of manual steps, auto-generating boilerplate instead of writing it by hand, and running `dbt build` instead of running and testing separately.

## Objective

Build a complete, tested, documented Greenweez transformation pipeline:

```text
raw_gz_sales ──┐
               ├──► stg_sales ──┐
raw_gz_product ──► stg_product ──┤
                                 ├──► int_orders_margin ──┐
raw_gz_ship ──► stg_ship ────────┘                        ├──► int_orders_operational ──► finance_days
                                                           ┘
```

By the end of this challenge you'll have a production-configured pipeline: staging as views in a `staging` schema, intermediates as views in an `intermediate` schema, and the `finance_days` mart materialised as a table in a `marts` schema — all configured at the folder level in `dbt_project.yml`.

---

## Prerequisites

It will help you in this challenge to have a working dbt project with a complete staging layer from the previous unit.

---

## Section 0: Set Up Your Project

### 0.1 Create the challenge directory structure

Unlike the previous unit, this is a fresh start. Your `greenweez_dbt/` project lives **inside this challenge directory** so it can be tested and committed.

> **Remember:** `dbt` commands always run from **inside** `greenweez_dbt/`. `git` commands always run from the **challenge directory** (one level up). Each block below is labelled so you always know which context you're in.

**📍 In your terminal (challenge directory):**

```bash
dbt init greenweez_dbt
```

When prompted, select **DuckDB** as the database type.

**📝 In VS Code**, open `~/.dbt/profiles.yml` (run `code ~/.dbt/profiles.yml`) and add a `greenweez_dbt` profile:

```yaml
greenweez_dbt:
  target: dev
  outputs:
    dev:
      type: duckdb
      path: dev_database.duckdb
      threads: 4
```

### 0.2 Load the data

A `Makefile` is provided. Instead of manually creating directories and running SQL:

**📍 In your terminal (challenge directory):**

```bash
make setup
```

This creates the shared database directory (`03-Data-Transformation/dbt-shared/`), downloads the three Greenweez Parquet files, loads them into `dbt-shared/greenweez.duckdb` as `raw.raw_gz_sales`, `raw.raw_gz_product`, and `raw.raw_gz_ship`, then creates a symlink at `greenweez_dbt/dev_database.duckdb` pointing to the shared database. The same database will be reused across all Greenweez challenges — no copying or re-loading needed.

```bash
# Verify the symlink was created correctly
ls -l greenweez_dbt/dev_database.duckdb
# Should show: greenweez_dbt/dev_database.duckdb -> ../../../dbt-shared/greenweez.duckdb
```

### 0.3 Verify the connection

**📍 In your terminal (challenge directory → into greenweez_dbt/):**

```bash
cd greenweez_dbt
dbt debug
```

You should see `Connection test: OK`. If not, check your `profiles.yml` path.

You are now inside `greenweez_dbt/`. Stay here for all subsequent `dbt` commands. When you need to run `make` or `pytest` commands, step back up with `cd ..`.

### 0.4 Explore the raw data

**🗄️ In DBeaver**, connect to the shared Greenweez database. Get the absolute path first:

**macOS / Linux:**

```bash
readlink -f greenweez_dbt/dev_database.duckdb
```

**Windows (WSL):**

```bash
wslpath -w $(readlink -f greenweez_dbt/dev_database.duckdb)
```

<details>
<summary markdown="span">**How to create a new DuckDB connection in DBeaver**</summary>

1. **Launch DBeaver**
1. **Click "New Database Connection"** (plug icon in toolbar)
   <img src="https://wagon-public-datasets.s3.amazonaws.com/data-analytics/03-Data-Transformation/09-Intro-to-DBT/dbeaver-new-db-connection.png" alt="DBeaver new database connection button" width="40%">
1. **Search for and select "DuckDB"**, then click **"Next"**
   <img src="https://wagon-public-datasets.s3.amazonaws.com/data-analytics/03-Data-Transformation/09-Intro-to-DBT/dbeaver-select-duckdb.png" alt="DBeaver database selection showing DuckDB" width="40%">
1. **Paste the path** from the terminal command above into the **Path** field
   <img src="https://wagon-public-datasets.s3.amazonaws.com/data-analytics/03-Data-Transformation/09-Intro-to-DBT/dbeaver-select-devduckdb.png" alt="DBeaver connection settings showing database path" width="40%">
1. **Set "Connection name" to `greenweez_shared`** (select the `Connection Details` tab)
1. **Click "Test Connection"** → should say "Connected", then click **"Finish"**
   <img src="https://wagon-public-datasets.s3.amazonaws.com/data-analytics/03-Data-Transformation/09-Intro-to-DBT/dbeaver-test-connection.png" alt="DBeaver test connection dialog showing Connected status" width="40%">

</details>

This connection points to the shared database file and will work for all subsequent Greenweez challenges — no path updates needed. Spend 10–15 minutes understanding what you're working with. Run quick queries like `SELECT * FROM raw.raw_gz_sales LIMIT 20` against each table, then answer:

- What does a row in `raw_gz_sales` represent?
- How does `raw_gz_sales` relate to `raw_gz_product`? On which columns?
- How does `raw_gz_ship` relate to `raw_gz_sales`? What's the grain?
- Are there NULLs? Duplicates? Unexpected values in key columns?

You need this understanding to write the models correctly. Don't skip it.

> **🔍 Real-world data quality heads-up:** You'll notice two things when you look closely at the raw tables:
>
> 1. `raw_gz_product` has a column called `purchSE_PRICE` (mixed case) and it's stored as a `VARCHAR` string, not a number
> 2. `raw_gz_ship` has five columns — `orders_id`, `shipping_fee`, `shipping_fee_1`, `logCost`, and `ship_cost` — and `ship_cost` is also a `VARCHAR` string
>
> This is real data engineering: raw data is messy. Your staging models will fix both issues — renaming `purchSE_PRICE` to `purchase_price` and casting both columns to `DOUBLE`. You'll see exactly how in Section 3.

---

## Section 1: Configure the Project

Before writing a single model, set up `dbt_project.yml` so your folder-level configuration is correct from the start. This is what professional teams do — configuration first, then models.

**📝 In VS Code**, open `dbt_project.yml` and add a `models:` section that:

- Sets `staging` models to materialise as `view` in schema `staging`
- Sets `intermediate` models to materialise as `view` in schema `intermediate`
- Sets `marts` models to materialise as `table` in schema `marts`

<details>
<summary markdown="span">**💡 Hint: dbt_project.yml structure**</summary>

Add a `models:` block nested under your project name. Fill in the `???` with the correct values:

```yaml
models:
  greenweez_dbt:
    staging:
      +materialized: ???
      +schema: ???
    intermediate:
      +materialized: ???
      +schema: ???
    marts:
      +materialized: ???
      +schema: ???
```

Staging and intermediate should be `view`; marts should be `table`. Schema names match the folder names.

</details>

**📍 In your terminal (inside greenweez_dbt/)**, delete the boilerplate and set up your folder structure:

```bash
rm -rf models/example
mkdir -p models/{staging,intermediate,marts}
touch models/staging/.gitkeep models/intermediate/.gitkeep models/marts/.gitkeep
```

The `.gitkeep` files are empty placeholders — git doesn't track empty directories, so without them your folder structure won't be committed.

### Checkpoint 1: Project Setup

**📍 In your terminal, run the checkpoint 1 tests (challenge directory — run `cd ..` first if you're inside greenweez_dbt/):**

```bash
pytest tests/test_project_setup.py -v
```

**If tests pass, commit and push:**

```bash
git add greenweez_dbt/dbt_project.yml greenweez_dbt/models/
git commit -m "Project setup complete"
git push origin master
```

The project skeleton is in place: folder structure, materialisations, and gitignore configured. Now you'll define the sources so dbt knows where the raw Greenweez data lives.

---

## Section 2: Define Sources

dbt needs to know where your raw data lives before it can reference it.

> **ℹ️ Real-world note:** In production, many teams use **dbt-codegen** — a package that auto-generates `sources.yml` boilerplate from your database schema. It's worth knowing it exists. However, it has a known incompatibility with DuckDB (it always prepends the database name when querying `information_schema.tables`, which DuckDB doesn't support), so we'll write the file by hand here — which is also the better way to learn what each field actually means.

### 2.1 Write sources.yml

**📝 In VS Code**, create `models/staging/sources.yml`.

The structure should declare:

- A source named `raw`
- All three Greenweez tables: `raw_gz_sales`, `raw_gz_product`, `raw_gz_ship`
- A `description` for each table and each column (use what you learned in Section 0.4)
- `tests` on the appropriate columns

<details>
<summary markdown="span">**💡 Hint: sources.yml skeleton**</summary>

Fill in the `???` with descriptions and column names from your DBeaver exploration:

```yaml
version: 2

sources:
  - name: raw
    description: "???"
    schema: raw
    tables:
      - name: raw_gz_sales
        description: "???"
        columns:
          - name: date_date
            description: "???"
          - name: orders_id
            description: "???"
          - name: pdt_id
            description: "???"
          - name: revenue
            description: "???"
          - name: quantity
            description: "???"

      - name: raw_gz_product
        description: "???"
        columns:
          - name: products_id
            description: "???"
            tests:
              - ???
              - ???
          - name: purchSE_PRICE
            description: "???"

      - name: raw_gz_ship
        description: "???"
        columns:
          - name: orders_id
            description: "???"
          - name: shipping_fee
            description: "???"
          - name: shipping_fee_1
            description: "???"
          - name: logCost
            description: "???"
          - name: ship_cost
            description: "???"
```

> **⚠️ Don't include a `database:` key** — DuckDB resolves the database from the connection and a hardcoded value causes a `Could not resolve database` error.

</details>

<details>
<summary markdown="span">**💡 Hint: which tests to add**</summary>

Primary keys should be `unique` and `not_null`. Foreign keys should be `not_null`.

For Greenweez: `orders_id` in `raw_gz_sales` is a transaction identifier (not an order PK — one order can have multiple products). `products_id` in `raw_gz_product` is a product PK.

</details>

### Checkpoint 2: Source Definitions

**Run the checkpoint 2 tests:**

```bash
pytest tests/test_sources.py -v
```

**Expected:**

- 5 passed

**If tests pass, commit and push:**

**📍 In your terminal (challenge directory — run `cd ..` first if you're inside greenweez_dbt/):**

```bash
git add greenweez_dbt/models/staging/sources.yml
git commit -m "Source definitions complete"
git push origin master
```

Sources are defined and tested. Now comes the build — three staging models and the two intermediate + mart models that produce the `finance_days` output.

---

## Section 3: Build the Staging Layer

One model per source table. Staging models clean and standardise raw data — they don't apply business logic.

### Your brief

**`stg_sales`** — source: `raw_gz_sales`

- Rename `pdt_id` → `products_id` for consistency
- Filter out rows where `revenue` is NULL or `quantity` ≤ 0

**`stg_product`** — source: `raw_gz_product`

- Rename `purchSE_PRICE` → `purchase_price` and cast to `DOUBLE`
- Filter out NULL rows

**`stg_ship`** — source: `raw_gz_ship`

- Cast `ship_cost` from `VARCHAR` to `DOUBLE`
- Select only `orders_id` and `ship_cost`

All staging models use `{{ source('raw', 'raw_gz_...') }}` — no hardcoded table names.

**📝 In VS Code**, create each of the three files in `models/staging/`.

<details>
<summary markdown="span">**💡 Hint: stg_sales.sql skeleton**</summary>

```sql
SELECT
    date_date,
    orders_id,
    ??? AS products_id,
    revenue,
    quantity
FROM {{ source('raw', '???') }}
WHERE ??? IS NOT NULL
  AND ??? > 0
```

</details>

<details>
<summary markdown="span">**💡 Hint: stg_product.sql skeleton**</summary>

`purchSE_PRICE` is mixed-case, so you must quote it. DuckDB also stores it as `VARCHAR` — cast it to `DOUBLE`:

```sql
SELECT
    products_id,
    CAST(??? AS DOUBLE) AS purchase_price
FROM {{ source('raw', '???') }}
WHERE ??? IS NOT NULL
```

</details>

<details>
<summary markdown="span">**💡 Hint: stg_ship.sql skeleton**</summary>

```sql
SELECT
    orders_id,
    CAST(??? AS DOUBLE) AS ship_cost
FROM {{ source('raw', '???') }}
```

</details>

After writing your models:

**📍 In your terminal (inside greenweez_dbt/):**

```bash
dbt build --select staging
```

`dbt build` runs the models **and** their tests in dependency order. Get used to it — it's what you'll use in production pipelines.

<details>
<summary markdown="span">**💡 Hint: stg_sales row count**</summary>

After filtering, `stg_sales` should have fewer rows than `raw_gz_sales`. Check:

```sql
SELECT COUNT(*) FROM main_staging.stg_sales;
```

If the count matches `raw_gz_sales` exactly, your filters aren't working.

</details>

---

## Section 4: Build the Intermediate Layer

Intermediate models apply business logic and join data. They reference staging models using `{{ ref() }}`.

### Intermediate model briefs

**`int_orders_margin`**

Join `stg_sales` and `stg_product` to calculate the cost and margin of each line item.

- `purchase_cost` = `quantity × purchase_price`
- `margin` = `revenue − purchase_cost`

Think carefully about join type. What happens to a sale if its product has no entry in `stg_product`? Should you keep it or drop it?

**`int_orders_operational`**

Join `int_orders_margin` with `stg_ship` to add shipping costs and calculate operational margin.

- `operational_margin` = `margin − ship_cost`

Not every order has shipping data. How should you handle missing `ship_cost` values so they don't produce NULL operational margins?

**📝 In VS Code**, create both files in `models/intermediate/`.

<details>
<summary markdown="span">**💡 Hint: int_orders_margin.sql skeleton**</summary>

```sql
SELECT
    s.date_date,
    s.orders_id,
    s.products_id,
    s.revenue,
    s.quantity,
    p.purchase_price,
    s.quantity * p.??? AS purchase_cost,
    s.revenue - (s.quantity * p.???) AS margin
FROM {{ ref('???') }} s
??? JOIN {{ ref('???') }} p
    ON s.??? = p.???
```

Think carefully about `???` JOIN — should a sale with no matching product be kept or dropped?

</details>

<details>
<summary markdown="span">**💡 Hint: int_orders_operational.sql skeleton**</summary>

`COALESCE(ship_cost, 0)` treats a missing shipping record as zero rather than propagating NULL:

```sql
SELECT
    m.date_date,
    m.orders_id,
    m.products_id,
    m.revenue,
    m.quantity,
    m.purchase_price,
    m.purchase_cost,
    m.margin,
    sh.ship_cost,
    m.margin - COALESCE(sh.???, 0) AS operational_margin
FROM {{ ref('???') }} m
??? JOIN {{ ref('???') }} sh
    ON m.??? = sh.???
```

</details>

**📍 In your terminal (inside greenweez_dbt/):**

```bash
dbt build --select intermediate
```

---

## Section 5: Build the Mart

Marts are analytics-ready. The finance team needs a **daily** rollup — one row per day — for their executive dashboard.

### Mart model brief

**`finance_days`**

Source: `int_orders_operational`
Grain: one row per `date_date`

- `nb_transactions` — count of distinct `orders_id`
- `revenue` — sum of `revenue`
- `average_basket` — `SUM(revenue) / COUNT(DISTINCT orders_id)` (average order value in EUR)
- `purchase_cost` — sum of `purchase_cost`
- `margin` — sum of `margin`
- `operational_margin` — sum of `operational_margin`
- `margin_percent` — `SUM(margin) / SUM(revenue) × 100`, rounded to 2dp
- `operational_margin_percent` — `SUM(operational_margin) / SUM(revenue) × 100`, rounded to 2dp

The `finance_days` model is queried every time the dashboard loads. The folder-level config in `dbt_project.yml` already materialises it as a `table` — no model-level `config()` block needed.

Protect against division by zero in percentage calculations.

**📝 In VS Code**, create `models/marts/finance_days.sql` and `models/marts/schema.yml`.

<details>
<summary markdown="span">**💡 Hint: finance_days.sql skeleton**</summary>

`NULLIF(value, 0)` prevents division-by-zero errors by returning NULL instead of crashing:

```sql
SELECT
    date_date,
    COUNT(DISTINCT ???)                                      AS nb_transactions,
    SUM(???)                                                 AS revenue,
    ROUND(SUM(???) / NULLIF(COUNT(DISTINCT ???), 0), 2)      AS average_basket,
    SUM(???)                                                 AS purchase_cost,
    SUM(???)                                                 AS margin,
    SUM(???)                                                 AS operational_margin,
    ROUND(SUM(???) / NULLIF(SUM(???), 0) * 100, 2)           AS margin_percent,
    ROUND(SUM(???) / NULLIF(SUM(???), 0) * 100, 2)           AS operational_margin_percent
FROM {{ ref('???') }}
GROUP BY ???
ORDER BY ???
```

</details>

**📍 In your terminal (inside greenweez_dbt/):**

```bash
dbt build
```

Running `dbt build` with no selector runs and tests the complete pipeline in dependency order.

<details>
<summary markdown="span">**💡 Hint: expected mart size**</summary>

`finance_days` aggregates to daily grain. If the raw data spans ~1 year, you should see ~365 rows. If you see 62,000 rows, you forgot the `GROUP BY`.

</details>

### Checkpoint 3: Pipeline Models

**📍 In your terminal, run the checkpoint 3 tests (challenge directory — run `cd ..` first if you're inside greenweez_dbt/):**

```bash
pytest tests/test_pipeline.py -v
```

**If tests pass, then commit and push:**

```bash
git add greenweez_dbt/models/staging/*.sql greenweez_dbt/models/intermediate/*.sql greenweez_dbt/models/marts/
git commit -m "Pipeline models complete"
git push origin master
```

All models are built and passing. The `dbt build` at the end confirms the full pipeline runs end-to-end in dependency order.

## 🎉 Challenge Complete

You've built a production-configured Greenweez pipeline using the same patterns you learned with Jaffle Shop.

### What you built

```text
raw.raw_gz_sales ──┐
                   ├──► main_staging.stg_sales ──┐
raw.raw_gz_product ──► main_staging.stg_product ──┤
                                                  ├──► main_intermediate.int_orders_margin ──┐
raw.raw_gz_ship ──► main_staging.stg_ship ─────────┘                                         ├──► main_intermediate.int_orders_operational ──► main_marts.finance_days
                                                                                              ┘
```

### Key takeaways

- **Configure before you code** — set folder-level materialisation in `dbt_project.yml` first, so models land in the right schema automatically
- **Brief-driven development** — a stakeholder gives you a grain and metrics; the real skill is asking the right questions before you write any SQL
- **`dbt build` = run + test together** — it runs the full pipeline in dependency order and fails fast on broken tests; use it as your default
