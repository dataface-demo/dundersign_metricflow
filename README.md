# Dundersign on the dbt Semantic Layer

A complete fictional document-signing business, with **51 dbt Charts boards** running
through **MetricFlow 2 semantic SQL**. Clone it, run it locally, and change a metric
in YAML to see that definition reused across boards.

The project includes the original Dundersign example's 49 boards for executives,
revenue operations, product analytics, customer support, and people and recruiting,
plus two focused MetricFlow examples. All data is synthetic. The DuckDB warehouse,
dbt models, semantic definitions, and boards are included; no warehouse account or
hosted dbt subscription is required to run the example.

MetricFlow 2 is an alpha. This example uses its `metricflow-sql` compiler in process,
then executes the compiled SQL against DuckDB. It does not connect to the hosted dbt
Semantic Layer API.

## Explore the public boards

[Browse all 51 rendered boards](https://dataface-demo.github.io/dundersign_metricflow/)
without signing in, or jump straight to:

- [Executive overview](https://dataface-demo.github.io/dundersign_metricflow/executive/overview/state-of-business.html)
- [Billing and collections](https://dataface-demo.github.io/dundersign_metricflow/billing.html)
- [Sales](https://dataface-demo.github.io/dundersign_metricflow/sales.html)

These are public snapshots of the semantic queries' results. Run the project locally
to change filters, query the data, or edit the semantic definitions.

## Run locally

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then:

```bash
git clone https://github.com/dataface-demo/dundersign_metricflow.git
cd dundersign_metricflow
uv venv --python 3.14
uv pip install -r requirements.txt
DO_NOT_TRACK=1 uv run --no-project dct serve
```

Open the local URL printed by `dct serve`. Start at `welcome`, browse the team folders,
or open `sales` and `billing` to see relationships and a cross-table metric set.
The committed warehouse is ready to query; a `dbt build` is not a prerequisite.

Render one board as a standalone HTML file:

```bash
DO_NOT_TRACK=1 uv run --no-project dct render charts/billing.yml --output billing.html
```

Build the complete public snapshot gallery from fresh query results:

```bash
DO_NOT_TRACK=1 uv run --no-project python scripts/build_site.py /tmp/dundersign-site
```

The output is a static site ready for GitHub Pages or another static host. Its board
links work across folders; query-dependent links are disabled and each page explains
how to run the project locally. Use a new output directory for each publication so
removed boards do not survive from an earlier build.

## How it works

`dbt_charts.yml` declares a DuckDB source and requires its semantic bundle:

```yaml
sources:
  db:
    type: duckdb
    path: dundersign.duckdb
    metricflow:
      path: semantics
      required: true
```

Every query on this source passes through MetricFlow. A query naming a warehouse table
outside the bundle is rejected with `ERR-METRICFLOW-OUTSIDE-BUNDLE`.

The bundle is one model in two files. Both describe the same datasets, named for the
warehouse tables they read (`main.invoices`, `main.opportunities`):

- `semantics/business.yaml` declares the 29 tables the original boards read: what one
  row is, the columns, the key, and 73 metrics extracted from those boards.
- `semantics/fragment.yaml` adds what no single board spells out: 43 relationships
  between the tables, the Stripe charge, refund, and signature tables with their
  metrics, and the `billing` constellation.

Each metric is defined once, with a name and a description that states what it counts,
its unit, and any filter it does or does not apply. For example, `win_rate` is won
opportunities over closed ones, while `won_opportunity_share` keeps open opportunities
in the denominator. The original boards labeled both "win rate"; the copies here that
measure the share are relabeled "won share". Rounding and number formats stay in the query
(`ROUND(AGG(win_rate), 4)`), so boards that present a metric differently still share
its definition.

The billing board asks for governed metrics and follows a customer relationship
without spelling out a join:

```sql
SELECT COALESCE(account.industry, 'No matched account') AS industry,
       AGG(invoiced_amount) AS invoiced,
       AGG(collected_amount) AS collected,
       AGG(failed_charge_amount) AS failed_attempts
FROM billing
GROUP BY 1
ORDER BY 2 DESC
```

`billing` is a constellation. An invoice can take a second charge attempt, so joining
the two tables row to row would count an invoice once per attempt. The constellation
aggregates each side on its own and lines them up by account and month.

Relationships chain, and a key need not be an ID column. A recipient reaches the plan
of the user who owns its document in two steps, and an opportunity reaches its sales
rep through the rep's Salesforce user ID:

```sql
SELECT document.owner.plan AS owner_plan,
       AGG(signer_sign_rate) AS signer_sign_rate
FROM main.document_recipients
GROUP BY 1

SELECT owner.business_title AS rep_title,
       AGG(won_amount) AS won,
       AGG(win_rate) AS win_rate
FROM main.opportunities
GROUP BY 1
```

A path keeps rows whose key is empty in an empty group instead of dropping them. More
than half of the failed charge attempts have no account, so the billing board shows
them as `No matched account` and does not filter them away.

### What the semantic layer governs here, and what it does not

The 49 original boards are copied from the plain-SQL Dundersign example. Their
aggregates over a single table became named metrics: 112 of the project's 272 queries
use `AGG()`. The rest remain authored SQL that MetricFlow compiles and checks against
the bundle's tables and columns: row-level detail, window functions, rankings, date
boundaries, and queries that join tables by hand. Those joins were kept as written so
every result can be compared with the original board. Most could be rewritten onto
the relationships above. Two are left undeclared on purpose. A ticket's assigned agent has no employee record
for three in ten tickets. A ticket reaches the user who raised it only by adding a
prefix to the Zendesk ID, and MetricFlow cannot check a hand-written join against a
relationship keyed on an expression, so declaring it would put a warning on the board
that writes that join.

Three rules decide what becomes a metric when a board is copied:

- The metric is the plain aggregate. Rounding, casts, and sign stay in the query.
- A figure for one chart stays authored SQL: an extreme such as the slowest deal, a
  range, a count of categories, a date boundary.
- When the query's filter matches a metric that already carries it, the copy reads
  that metric. An opportunity sum under `WHERE NOT is_closed` reads
  `open_pipeline_amount`, and a won share under `WHERE is_closed` reads `win_rate`.

Where an original board's wording disagreed with the metric it reads, the copy is
relabeled: "win rate" over every opportunity is "won share", a sum of daily active
users is "active user-days", and won amounts dated by opportunity creation say so.

Four things to know before trusting a number:

- A metric applies to the rows the query selects. `subscription_count` counts canceled
  subscriptions too unless the query filters `status = 'active'`; each description
  says so.
- Aggregate a related table's amounts with `AGG()`, not a raw `SUM`. From charges,
  `AGG(invoice.invoiced_amount)` counts each invoice once; `SUM(invoice.total)` counts
  it once per charge attempt.
- `main_serving.daily_metrics` is a daily rollup the original boards read for speed, so
  several of its metrics repeat a base table's (`session_count`, `created_document_count`).
  It dates everything by creation. `won_amount_by_created_date`
  is not bookings by close date, and `canceled_subscriptions_by_start_date` is not
  cancellations in the period. Recent creation months also read low until their
  opportunities close; the boards built on them say so. `active_user_days` adds daily
  counts, so it is not distinct users.
- Monthly recurring revenue has one governed form, `list_price_mrr`, a price-book
  estimate. The MRR movement board's new, churned, and running totals are authored SQL
  built on the same prices, and the subscriptions watch board reads billed amounts
  from invoice lines instead.

`scripts/verify.py`, in the dbt Charts repository, checks the model against the
warehouse: every key is unique, every relationship's keys find their rows, the billing
constellation's totals equal the tables' own, and all 266 original queries return the
same rows through the semantic layer.

`schema_version: v1` in the fragments is the bundle serialization format; it does
not mean the example uses the original MetricFlow engine.

Existing dbt `semantic_models:` and `metrics:` require conversion to MetricFlow 2
fragments before dbt Charts can read them. Upstream `metricflow-sql` 0.7.0 includes
converters; see the [migration instructions](https://docs.dbtcharts.com/sources/#existing-dbt-semantic-models-and-metrics).
dbt Charts does not automatically read legacy definitions unchanged.

## Warehouse verification

The included project and all 51 boards run on DuckDB. Additional read-only checks
used the existing faketran Dundersign tables on four live warehouses, with
unreleased dbt Charts source, MetricFlow SQL 0.7.0, and SQLGlot 30.40.0. The
Snowflake and Redshift integration fixes used by those checks are not included in
the dbt Charts 0.13.0 pin above; that pin runs the DuckDB example. The checks covered keys, relationships,
individual metrics, native SQL comparisons, the billing and sales queries,
nondefault filters, required-bundle rejection, and legacy conversion.

| Warehouse | Result | Limit |
|---|---|---|
| Snowflake | 225 checks pass with a Snowflake-dialect bundle | Author the bundle in Snowflake's dialect; changing table locations in the DuckDB bundle is insufficient. |
| Databricks | 225 checks pass | The 49 copied boards were not ported or run there. |
| BigQuery | 222 checks pass, 3 fail | The two `MEDIAN` metrics and their comparison fail because BigQuery has no `MEDIAN` aggregate. |
| Redshift | 222 checks pass, 3 fail | The two `ISODOW` metrics and their comparison compile to unsupported `dayofweek_iso`. |

The live tables are a newer faketran snapshot than the included DuckDB file;
comparisons use native SQL on the same live rows. Passing metric execution checks
does not establish numeric parity for every metric. The harness separately compares
representative semantic queries with independent native SQL. It does not establish
that all 49 copied DuckDB boards run on these warehouses.

## Explore and change it

- Change a metric's `expr` in `semantics/business.yaml` or
  `semantics/fragment.yaml`, then reload a board that uses it.
- Run `dct semantics db main.opportunities` to list a dataset's metrics and
  relationships. Their descriptions are in the two `semantics/` files.
- Add a board under `charts/`, naming the datasets and calculations in `semantics/`.
- Inspect `models/` to see the dbt transformations behind the synthetic warehouse.
  `dbt_project.yml`, `profiles.yml`, and `packages.yml` are included as source
  documentation. Rebuilding them requires the listed dbt packages and the matching
  DuckDB adapter; running the boards does not.

The synthetic business starts with source-shaped Salesforce, Stripe, HubSpot,
Zendesk, Workday, Greenhouse, and product data generated by
[faketran](https://github.com/fivetran/faketran). dbt transformations build canonical
business entities and serving models. The warehouse is a committed snapshot, so the
boards show the same business history on every machine.

Our example code, models, board YAML, and synthetic data are available under the
[Apache License 2.0](LICENSE). Installed dependencies retain their own licenses.

## Contributing

This repository is an automatically generated mirror. Maintainers make changes in
`fivetran/dataface`, under `examples/dundersign_metricflow`; the next sync overwrites
direct edits here. Please open an issue in this public repository to request changes.
