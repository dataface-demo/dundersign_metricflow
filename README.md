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
or open `sales` and `billing` to see relationship paths and a cross-dataset metric set.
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

The bundle has two fragments:

- `semantics/business.yaml` declares the original boards' 29 datasets, their columns
  and verified keys, and 103 shared calculations extracted from the boards.
- `semantics/fragment.yaml` adds relationship paths, entity attributes, and the
  `billing` constellation used by the two focused examples.

For example, the billing board queries a governed calculation and follows a customer
relationship without spelling out a join:

```sql
SELECT account.industry AS industry,
       AGG(invoiced_total) AS invoiced,
       AGG(paid_total) AS paid,
       AGG(collection_rate) AS collection_rate
FROM invoices
GROUP BY 1
ORDER BY 2 DESC
```

The original team boards keep their `main` and `main_serving` namespaces. Those names
now resolve to semantic datasets in the bundle, whose physical sources are fully
qualified DuckDB tables. Repeated single-dataset aggregates and rates are named
calculations consumed with `AGG()`. Row-level detail, joins, window functions,
rankings, and presentation math remain SQL and also compile through MetricFlow.
This is a governed SQL project, not a claim that every analytical expression is a
reusable metric.

`schema_version: v1` in the fragments is the bundle serialization format; it does
not mean the example uses the original MetricFlow engine.

## Explore and change it

- Change a calculation's `expr` in `semantics/business.yaml` or
  `semantics/fragment.yaml`, then reload a board that uses it.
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
