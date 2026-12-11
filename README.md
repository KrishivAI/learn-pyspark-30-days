# Learn PySpark in 30 days, with Krishiv

Learn real PySpark with no Java and no cluster. One `pip install`, and every lesson runs in a notebook on your laptop.

The lessons use [Krishiv](https://github.com/KrishivAI/krishiv-engine), an open-source engine written in Rust that runs
inside your Python process. The code is standard PySpark, so what you learn carries over to Apache Spark and
Databricks. Where Krishiv differs from Spark for a lesson, the lesson says so.

[![notebooks](https://github.com/KrishivAI/learn-pyspark-30-days/actions/workflows/notebooks.yml/badge.svg)](https://github.com/KrishivAI/learn-pyspark-30-days/actions/workflows/notebooks.yml)

## How to run

You need Python 3.11 or newer.

```bash
git clone https://github.com/KrishivAI/learn-pyspark-30-days.git
cd learn-pyspark-30-days
python -m venv .venv && source .venv/bin/activate   # on Windows: .venv\Scripts\activate
pip install "krishiv[pyarrow,pandas]" "pandas<3" "pyspark-client==4.1.0" jupyter
jupyter notebook day-01/day-01-first-dataframe.ipynb
```

Every notebook is run in CI against the latest Krishiv release on PyPI, on every change and once a day, and every
output is compared with the one stored in the notebook. Each notebook says which release its outputs were last refreshed on; a newer release that shows the same output
leaves that line as it is. The datasets in `data/` are small and invented for these lessons.

## For maintainers

```bash
pip install -r requirements.txt
python tools/lessons.py check                       # run every lesson, compare each output with the stored one
python tools/lessons.py refresh day-02/*.ipynb      # rerun a lesson in place and stamp its "Tested on" line
```

A lesson's outputs are the real outputs of a run: never edit them by hand, run `refresh`. When a new Krishiv release
changes what a lesson shows, the daily CI run fails and opens an issue with the difference; fix the lesson text if
needed, `refresh` the notebook and open a PR. In a notebook, the markdown cell tagged `tested-on` holds the
"Tested on" line, a cell tagged `varies` (the version print, timings and analyzed plans) is run but not compared, and a cell that fails on
purpose is tagged `raises-exception` (its error is compared, so a release where it stops failing is flagged).
Temporary folders and generated file ids are masked as `<tmp>` and `<uuid>` before comparing, so cells that print
them need no tag. CI also runs `ruff check` on the notebooks and `tools/`.

## Lessons

A new lesson appears as it is published. A lesson without a link is not out yet.

| Day | Lesson |
|---:|---|
| 1 | [Install and your first DataFrame](day-01/day-01-first-dataframe.ipynb) |
| 2 | [`select`, `filter` and `where`](day-02/day-02-select-filter-where.ipynb) |
| 3 | [Columns and expressions](day-03/day-03-columns-and-expressions.ipynb) |
| 4 | [Reading CSV, JSON and Apache Parquet](day-04/day-04-reading-csv-json-parquet.ipynb) |
| 5 | [Schemas and types](day-05/day-05-schemas-and-types.ipynb) |
| 6 | [Joins](day-06/day-06-joins.ipynb) |
| 7 | [`groupBy` and `agg`](day-07/day-07-groupby-agg.ipynb) |
| 8 | [Window functions](day-08/day-08-window-functions.ipynb) |
| 9 | [Nulls](day-09/day-09-nulls.ipynb) |
| 10 | [Dates and times](day-10/day-10-dates-and-times.ipynb) |
| 11 | [Strings and regular expressions](day-11/day-11-strings-and-regex.ipynb) |
| 12 | [Arrays, maps and `explode`](day-12/day-12-arrays-maps-explode.ipynb) |
| 13 | [Spark SQL and temporary views](day-13/day-13-spark-sql-temp-views.ipynb) |
| 14 | [CTEs and subqueries](day-14/day-14-ctes-and-subqueries.ipynb) |
| 15 | [Writing Parquet and partitioning](day-15/day-15-writing-parquet-and-partitioning.ipynb) |
| 16 | [Delta Lake tables](day-16/day-16-delta-lake-tables.ipynb) |
| 17 | [Apache Iceberg tables](day-17/day-17-apache-iceberg-tables.ipynb) |
| 18 | [`MERGE` and upserts](day-18/day-18-merge-and-upserts.ipynb) |
| 19 | [UDFs](day-19/day-19-udfs.ipynb) |
| 20 | [pandas UDFs and Apache Arrow](day-20/day-20-pandas-udfs-and-arrow.ipynb) |
| 21 | [`explain()` and query plans](day-21/day-21-explain-and-query-plans.ipynb) |
| 22 | [Caching and performance basics](day-22/day-22-caching-and-performance.ipynb) |
| 23 | [Working with pandas](day-23/day-23-working-with-pandas.ipynb) |
| 24 | [Testing PySpark code](day-24/day-24-testing-pyspark-code.ipynb) |
| 25 | [Project: sales analysis](day-25/day-25-sales-analysis.ipynb) |
| 26 | [Project: log processing](day-26/day-26-log-processing.ipynb) |
| 27 | [Project: a small ETL pipeline](day-27/day-27-small-etl-pipeline.ipynb) |
| 28 | [Project: a Spark Connect client against `krishiv server`](day-28/day-28-spark-connect-krishiv-server.ipynb) |
| 29 | [Project: moving the same code to a cluster](day-29/day-29-moving-code-to-a-cluster.ipynb) |
| 30 | [Wrap-up and next steps](day-30/day-30-wrap-up-next-steps.ipynb) |

## License

[Apache License 2.0](LICENSE). The notebooks, the text and the datasets in this repository are covered by it.

---

PySpark, Apache Spark, Apache Arrow, Apache Parquet, Apache Iceberg, Delta Lake and Databricks are trademarks of their respective owners.
This series is independent: it is not an official Apache resource and is not endorsed by the Apache Software Foundation,
the Linux Foundation or Databricks.
