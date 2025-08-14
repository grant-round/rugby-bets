from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel


class TournamentOut(BaseModel):
    id: int
    name: str
    source: str
    source_tournament_id: str
    country: Optional[str]


class FixtureOut(BaseModel):
    id: int
    tournament_id: int
    kickoff_utc: datetime
    home_team: str
    away_team: str
    venue: Optional[str]
    status: str


class OddsOut(BaseModel):
    bookmaker: str
    market: str
    selection: Literal["home", "draw", "away"]
    price: float
    prob: float


class FairOut(BaseModel):
    p_home: float
    p_draw: float
    p_away: float


class FixtureValueSnapshot(BaseModel):
    fixture: FixtureOut
    fair: FairOut
    best_prices: dict[str, OddsOut]
    value_pct: dict[str, float]
    bet_flags: dict[str, bool]