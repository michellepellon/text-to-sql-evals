# text-to-sql-evals

An eval-harness pattern for text-to-SQL: golden sets, execution-based scoring, and regression tracking, demonstrated on DuckDB with a bundled synthetic dataset.

The hard part of running text-to-SQL in production is knowing, continuously and mechanically, whether the SQL is right. This repo is the scoring machinery for that. It is a pattern to adapt, not a product to install.

## Quick start

```bash
uv sync

# Check the golden set against the dataset
uv run t2s-evals verify goldens/retail.yaml

# Score a candidate set: a {case_id: sql} YAML produced by any system
uv run t2s-evals run goldens/retail.yaml --candidates my_candidates.yaml --out report.json

# Score live generation via the Claude API
uv add anthropic
ANTHROPIC_API_KEY=... uv run t2s-evals run goldens/retail.yaml --claude --out report.json
```

## Why execution match, not string match

Generated SQL fails in a specific way: it looks correct. It parses, it runs, it returns plausible rows, and it quietly counts the wrong thing, joins on the wrong key, or drops a filter. Reading query text catches some of this; nothing catches it at scale. The signal I trust is executing the query and comparing its results to a reference somebody verified by hand.

So the harness never compares SQL strings. Two very different query texts can be equally correct, and near-identical texts can differ by one predicate and be wrong. Candidate and reference both get executed and their result sets compared: as multisets, unless the question itself fixes an order (`order_matters: true`); floats snapped to a tolerance grid so `0.1 + 0.2` equals `0.3`; `NULL` equal only to `NULL`; dates in ISO form; column count checked but column names ignored, because the question specifies what to return, not what to call it. Failed cases also report row-multiset overlap, so a near-miss with one missing row reads differently from a completely wrong result.

## Golden sets

A golden case is a question, hand-verified reference SQL, tags for reporting, and a recorded row count that anchors re-verification:

```yaml
cases:
  - id: tx_customer_count
    question: How many customers are located in the state of Texas (TX)? Return a single number.
    sql: SELECT COUNT(*) FROM customers WHERE state = 'TX'
    tags: [filter, aggregate]
    expected_rows: 1
```

The shipped set (`goldens/retail.yaml`) holds 24 cases over a small synthetic retail schema — customers, products, orders, order items — covering filters, joins, grouping, subqueries, window functions, and date logic. I ran every reference query and checked its results by hand before recording it, and CI re-executes all 24 on every push. The dataset comes from `data/generate_dataset.py`: seeded, deterministic, no network, no real-world data.

## Reading the report

Console output shows overall and per-tag accuracy plus each failure and its reason; the JSON report is the durable artifact. Track runs over time and diff them:

```bash
uv run t2s-evals run ... --out today.json --baseline yesterday.json
# vs baseline: accuracy -4.2%
# regressions: monthly_orders_2025
```

`--fail-under 0.8` turns the exit code into a CI gate.

## Adapting to your warehouse and your model

Two seams, both small. `DuckDBExecutor` needs only `execute(sql)` and `schema_ddl()`; implement those against Snowflake, BigQuery, or Postgres and the rest carries over. A generator is anything with `generate(question, schema) -> str`. `ClaudeGenerator` is the shipped example, and `LookupGenerator` scores pre-generated SQL from a file, which is how you evaluate an external pipeline, a colleague's attempt, or a previous model version without any API in the loop.

The code is the easy part of adopting this. The work is writing golden cases against your own schema and verifying each one by hand. Budget for that. The golden set you end up with is the executable definition of correct for your data, which is the point.

## License

MIT
