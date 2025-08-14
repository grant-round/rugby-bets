from __future__ import annotations

from datetime import datetime, timezone

from ..config import settings
from ..db import Base, engine, session_scope
from ..models import Tournament


def main() -> None:
    Base.metadata.create_all(bind=engine)

    with session_scope() as session:
        existing = {
            (t.source, t.source_tournament_id): t
            for t in session.query(Tournament).all()
        }
        for tid in settings.sofascore_tournament_ids:
            key = ("sofascore", str(tid))
            if key in existing:
                continue
            name = {
                "421": "Rugby World Cup (Men)",
                "423": "Six Nations (Men)",
                "424": "English Premiership (Gallagher)",
            }.get(str(tid), f"Tournament {tid}")
            t = Tournament(
                name=name,
                source="sofascore",
                source_tournament_id=str(tid),
            )
            session.add(t)

    print("DB initialized and tournaments seeded")


if __name__ == "__main__":
    main()