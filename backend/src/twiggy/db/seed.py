"""Create tables and load the dataset. Safe to re-run: uv run python -m twiggy.db.seed"""

import json
from pathlib import Path

from sqlalchemy import func, select, text
from sqlalchemy.dialects.postgresql import insert

from .session import engine
from .models import Base, Dish, Restaurant

DATA = Path(__file__).parents[3] / "data"


def upsert(conn, model, rows):
    columns = model.__table__.columns.keys()
    rows = [{c: row[c] for c in columns} for row in rows]
    for start in range(0, len(rows), 500):
        stmt = insert(model).values(rows[start : start + 500])
        conn.execute(
            stmt.on_conflict_do_update(
                index_elements=["id"],
                set_={c: stmt.excluded[c] for c in columns if c != "id"},
            )
        )


def main():
    Base.metadata.create_all(engine)
    with engine.begin() as conn:
        # Supabase exposes public tables over its Data API. RLS with no policies
        # blocks that; our backend connects as the table owner and is unaffected.
        for table in Base.metadata.tables:
            conn.execute(text(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY'))
        for model, name in ((Restaurant, "restaurants"), (Dish, "dishes")):
            upsert(conn, model, json.loads((DATA / f"{name}.json").read_text()))
            count = conn.scalar(select(func.count()).select_from(model))
            print(f"{name}: {count}")


if __name__ == "__main__":
    main()
