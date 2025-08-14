from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Dict, List

from fastapi import Depends, FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from ..config import settings
from ..db import SessionLocal, Base, engine, session_scope
from ..model.fair import FairParams, compute_win_draw_probs, prob_to_decimal_odds
from ..models import FairPrice, Fixture, OddsQuote, Tournament
from ..schemas import FairOut, FixtureOut, FixtureValueSnapshot, OddsOut, TournamentOut
from ..services.value import compute_value_metrics, is_bet


app = FastAPI(title="Rugby Value Finder API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)
    # Seed tournaments if missing
    with session_scope() as session:
        existing = {(t.source, t.source_tournament_id) for t in session.query(Tournament).all()}
        for tid in settings.sofascore_tournament_ids:
            key = ("sofascore", str(tid))
            if key in existing:
                continue
            name = {
                "421": "Rugby World Cup (Men)",
                "423": "Six Nations (Men)",
                "424": "English Premiership (Gallagher)",
            }.get(str(tid), f"Tournament {tid}")
            session.add(
                Tournament(
                    name=name,
                    source="sofascore",
                    source_tournament_id=str(tid),
                )
            )


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "time": datetime.now(timezone.utc).isoformat()}


@app.get("/tournaments", response_model=List[TournamentOut])
def list_tournaments(db: Session = Depends(get_db)):
    rows = db.execute(select(Tournament)).scalars().all()
    return [
        TournamentOut(
            id=t.id,
            name=t.name,
            source=t.source,
            source_tournament_id=t.source_tournament_id,
            country=t.country,
        )
        for t in rows
    ]


@app.get("/fixtures", response_model=List[FixtureValueSnapshot])
def fixtures_snapshot(
    days: int = Query(14, ge=1, le=30),
    db: Session = Depends(get_db),
):
    now_utc = datetime.now(timezone.utc)
    horizon = now_utc + timedelta(days=days)

    fixtures: List[Fixture] = (
        db.execute(
            select(Fixture)
            .where(and_(Fixture.kickoff_utc >= now_utc, Fixture.kickoff_utc <= horizon))
            .order_by(Fixture.kickoff_utc.asc())
        )
        .scalars()
        .all()
    )

    snapshots: List[FixtureValueSnapshot] = []
    for fx in fixtures:
        latest_fair: FairPrice | None = (
            db.execute(
                select(FairPrice)
                .where(FairPrice.fixture_id == fx.id)
                .order_by(FairPrice.created_at.desc())
                .limit(1)
            )
            .scalars()
            .first()
        )

        if latest_fair is None:
            # Compute a naive fair if none stored
            fair_params = FairParams(home_field_advantage_points=2.0, draw_prior=_draw_prior_for_tournament(db, fx.tournament_id))
            p_home, p_draw, p_away = compute_win_draw_probs(1500.0, 1500.0, fair_params)
        else:
            p_home = float(latest_fair.p_home)
            p_draw = float(latest_fair.p_draw)
            p_away = float(latest_fair.p_away)

        fair_out = FairOut(p_home=p_home, p_draw=p_draw, p_away=p_away)

        # Get latest odds per selection across bookmakers
        subq = (
            select(
                OddsQuote.selection,
                func.max(OddsQuote.fetched_at).label("latest_time"),
            )
            .where(and_(OddsQuote.fixture_id == fx.id, OddsQuote.market == "match_result"))
            .group_by(OddsQuote.selection)
            .subquery()
        )
        latest_odds_rows = (
            db.execute(
                select(OddsQuote)
                .join(
                    subq,
                    and_(
                        OddsQuote.selection == subq.c.selection,
                        OddsQuote.fetched_at == subq.c.latest_time,
                    ),
                )
                .where(and_(OddsQuote.fixture_id == fx.id, OddsQuote.market == "match_result"))
            )
            .scalars()
            .all()
        )

        best_prices: Dict[str, OddsOut] = {}
        for oq in latest_odds_rows:
            sel = oq.selection
            exists = best_prices.get(sel)
            if exists is None or float(oq.price) > exists.price:
                best_prices[sel] = OddsOut(
                    bookmaker=oq.bookmaker,
                    market=oq.market,
                    selection=sel,  # type: ignore[arg-type]
                    price=float(oq.price),
                    prob=float(oq.prob),
                )

        fair_probs = {"home": p_home, "draw": p_draw, "away": p_away}
        value_pct: Dict[str, float] = {}
        bet_flags: Dict[str, bool] = {}
        for sel, fair_prob in fair_probs.items():
            odds = best_prices.get(sel)
            if odds is None:
                continue
            v, edge = compute_value_metrics(odds.price, fair_prob)
            value_pct[sel] = v
            bet_flags[sel] = is_bet(v, edge)

        snapshots.append(
            FixtureValueSnapshot(
                fixture=FixtureOut(
                    id=fx.id,
                    tournament_id=fx.tournament_id,
                    kickoff_utc=fx.kickoff_utc,
                    home_team=fx.home_team,
                    away_team=fx.away_team,
                    venue=fx.venue,
                    status=fx.status,
                ),
                fair=fair_out,
                best_prices=best_prices,
                value_pct=value_pct,
                bet_flags=bet_flags,
            )
        )

    return snapshots


def _draw_prior_for_tournament(db: Session, tournament_id: int) -> float:
    tournament: Tournament | None = db.get(Tournament, tournament_id)
    if not tournament:
        return 0.05
    tid = tournament.source_tournament_id
    if tid == "424":  # Premiership
        return 0.05
    if tid in {"421", "423"}:  # World Cup or Six Nations
        return 0.07
    return 0.05