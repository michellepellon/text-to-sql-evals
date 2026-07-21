# text-to-sql-evals

An eval-harness pattern for text-to-SQL systems: golden sets, execution-based
scoring, and regression tracking, demonstrated on DuckDB with a bundled
synthetic dataset.

This repo is a pattern, not a product. It exists because the hard part of
running text-to-SQL in production is not generating SQL — it is knowing,
continuously and mechanically, whether the SQL is right. You cannot govern
what you cannot score.

## Why text-to-SQL needs evals

Generated SQL fails in a specific, dangerous way: it looks correct. It parses,
it executes, it returns plausible rows — and it quietly counts the wrong
thing, joins on the wrong key, or drops a filter. A human reviewing query text
catches some of this; nobody reviewing query text catches it at scale. The
only trustworthy signal is executing the query and comparing its results to a
reference you have verified by hand.

## Scoring philosophy: execution match, not string match

Two very different query texts can be equally correct, and near-identical
texts can differ by one predicate and be wrong. So this harness never compares
SQL strings. It executes the candidate and the reference and compares result
sets:

- **Multiset semantics** — row order is ignored unless the question itself
  fixes an order (`order_matters: true`), in which case sequence is enforced.
- **Float tolerance** — numeric cells are snapped to a tolerance grid before
  comparison, so `0.1 + 0.2` equals `0.3` and decimals equal floats.
- **Nulls and types** — `NULL` only equals `NULL`; dates are compared in ISO
  form; column *count* must match, column *names* are ignored (the question
  specifies what to return, not what to call it).
- **Jaccard diagnostic** — failed cases report row-multiset overlap, so a
  near-miss (one missing row) reads differently from a completely wrong result.

## Golden-set format

A golden case is a question, hand-verified reference SQL, tags for reporting,
and a recorded row count that anchors verification:

```yaml
cases:
  - id: tx_customer_count
    question: How many customers are located in the state of Texas (TX)? Return a single number.
    sql: SELECT COUNT(*) FROM customers WHERE state = 'TX'
    tags: [filter, aggregate]
    expected_rows: 1
```

The shipped set (`goldens/retail.yaml`) holds 24 cases over a small synthetic
retail schema — customers, products, orders, order items — spanning filters,
joins, grouping, subqueries, window functions, and date logic. Every reference
query was executed and its results reviewed by hand. The dataset itself is
generated deterministically by `data/generate_dataset.py` (seeded, no network,
no real-world data).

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

## Reading the report

The console output shows overall and per-tag accuracy plus each failure and
its reason; the JSON report is the durable artifact. Track runs over time and
diff them:

```bash
uv run t2s-evals run ... --out today.json --baseline yesterday.json
# vs baseline: accuracy -4.2%
# regressions: monthly_orders_2025
```

`--fail-under 0.8` turns the exit code into a CI gate.

## Adapting to your warehouse and your model

Two seams, both small:

- **Execution**: `DuckDBExecutor` needs only `execute(sql)` and
  `schema_ddl()`. Implement those two methods against Snowflake, BigQuery, or
  Postgres and everything else carries over.
- **Generation**: a generator is anything with
  `generate(question, schema) -> str`. `ClaudeGenerator` is the shipped
  example; `LookupGenerator` scores pre-generated SQL from a file, which is
  how you evaluate an external pipeline, a colleague's attempt, or a previous
  model version without any API in the loop.

The real work of adopting this pattern is none of the code — it is writing
golden cases against your own schema and verifying each one by hand. Budget
for that. It is also where the value is: the golden set becomes the executable
definition of "correct" for your data.

## License

MIT
