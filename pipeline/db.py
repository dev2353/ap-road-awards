"""Small DuckDB helpers."""
from pathlib import Path

import duckdb

SQL = Path(__file__).resolve().parent / "sql"


def sql_text(name):
    return (SQL / name).read_text(encoding="utf-8")


def quote(path):
    return "'" + str(path).replace("\\", "/").replace("'", "''") + "'"


def connect():
    return duckdb.connect()


def write_parquet(con, relation, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    con.execute(f"COPY {relation} TO {quote(path)} (FORMAT PARQUET)")


def view(con, name, path):
    con.execute(f'CREATE OR REPLACE VIEW "{name}" AS SELECT * FROM read_parquet({quote(path)})')


def silver_views(con, cfg):
    for path in sorted(cfg.silver.glob("*.parquet")):
        view(con, path.stem, path)


def rows(con, query):
    cur = con.execute(query)
    names = [d[0] for d in cur.description]
    return [dict(zip(names, r)) for r in cur.fetchall()]
