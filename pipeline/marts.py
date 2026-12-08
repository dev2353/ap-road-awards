"""Gold: one Parquet file per query in sql/marts/."""
from .db import SQL, connect, silver_views, view, write_parquet


def build_marts(cfg):
    con = connect()
    silver_views(con, cfg)
    cfg.gold.mkdir(parents=True, exist_ok=True)
    names = []
    for query in sorted((SQL / "marts").glob("*.sql")):
        name = query.stem
        path = cfg.gold / f"{name}.parquet"
        write_parquet(con, "(" + query.read_text(encoding="utf-8") + "\n)", path)
        names.append(name)
    for name in names:
        view(con, name, cfg.gold / f"{name}.parquet")
    return con, names
