from __future__ import annotations

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


class Tournament(Base):
    __tablename__ = "tournaments"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(Text, nullable=False, default="sofascore")
    source_tournament_id: Mapped[str] = mapped_column(Text, nullable=False)
    country: Mapped[str | None] = mapped_column(Text, nullable=True)

    fixtures: Mapped[list[Fixture]] = relationship("Fixture", back_populates="tournament")

    __table_args__ = (
        Index("ix_tournaments_source_sourceid", "source", "source_tournament_id", unique=True),
    )


class Fixture(Base):
    __tablename__ = "fixtures"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"))
    sofascore_event_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    kickoff_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    home_team: Mapped[str] = mapped_column(Text, nullable=False)
    away_team: Mapped[str] = mapped_column(Text, nullable=False)
    venue: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="scheduled")

    tournament: Mapped[Tournament] = relationship("Tournament", back_populates="fixtures")
    odds_quotes: Mapped[list[OddsQuote]] = relationship("OddsQuote", back_populates="fixture")
    fair_prices: Mapped[list[FairPrice]] = relationship("FairPrice", back_populates="fixture")

    __table_args__ = (
        Index("ix_fixtures_tournament_kickoff", "tournament_id", "kickoff_utc"),
    )


class OddsQuote(Base):
    __tablename__ = "odds_quotes"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    fixture_id: Mapped[int] = mapped_column(ForeignKey("fixtures.id"))
    bookmaker: Mapped[str] = mapped_column(Text, nullable=False)
    market: Mapped[str] = mapped_column(Text, nullable=False)
    selection: Mapped[str] = mapped_column(Text, nullable=False)
    price: Mapped[float] = mapped_column(Numeric(8, 2), nullable=False)
    prob: Mapped[float] = mapped_column(Numeric(6, 4), nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    fixture: Mapped[Fixture] = relationship("Fixture", back_populates="odds_quotes")

    __table_args__ = (
        Index(
            "ix_odds_fixture_market_selection_time",
            "fixture_id",
            "market",
            "selection",
            "fetched_at",
        ),
        Index("ix_odds_fixture_book_time", "fixture_id", "bookmaker", "fetched_at"),
    )


class Rating(Base):
    __tablename__ = "ratings"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    team: Mapped[str] = mapped_column(Text, nullable=False)
    competition_scope: Mapped[str] = mapped_column(Text, nullable=False)
    rating: Mapped[float] = mapped_column(Numeric(10, 4), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    __table_args__ = (
        Index("ix_ratings_team_scope", "team", "competition_scope", unique=True),
    )


class FairPrice(Base):
    __tablename__ = "fair_prices"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    fixture_id: Mapped[int] = mapped_column(ForeignKey("fixtures.id"))
    p_home: Mapped[float] = mapped_column(Numeric(10, 6), nullable=False)
    p_draw: Mapped[float] = mapped_column(Numeric(10, 6), nullable=False)
    p_away: Mapped[float] = mapped_column(Numeric(10, 6), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    fixture: Mapped[Fixture] = relationship("Fixture", back_populates="fair_prices")

    __table_args__ = (
        Index("ix_fair_fixture_time", "fixture_id", "created_at"),
    )


class ValueFlag(Base):
    __tablename__ = "value_flags"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    fixture_id: Mapped[int] = mapped_column(ForeignKey("fixtures.id"))
    bookmaker: Mapped[str] = mapped_column(Text, nullable=False)
    selection: Mapped[str] = mapped_column(Text, nullable=False)
    fair_price: Mapped[float] = mapped_column(Numeric(10, 4), nullable=False)
    book_price: Mapped[float] = mapped_column(Numeric(10, 4), nullable=False)
    value_pct: Mapped[float] = mapped_column(Numeric(10, 4), nullable=False)
    is_bet: Mapped[bool] = mapped_column(nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    __table_args__ = (
        Index("ix_value_fixture_time", "fixture_id", "created_at"),
    )