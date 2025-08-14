from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Iterable, List, Optional

import httpx
from bs4 import BeautifulSoup, FeatureNotFound
from dateutil import parser as dateparser
from tenacity import retry, stop_after_attempt, wait_exponential

from ..config import settings
from ..db import session_scope
from ..models import Fixture, Tournament


@retry(wait=wait_exponential(min=1, max=10), stop=stop_after_attempt(3))
async def _fetch_html(client: httpx.AsyncClient, url: str) -> str:
    resp = await client.get(url, timeout=20.0)
    resp.raise_for_status()
    return resp.text


def _tournament_url(tid: str) -> str:
    slug = {
        "421": "world-cup",
        "423": "six-nations",
        "424": "english-premiership",
    }.get(tid, tid)
    return f"https://www.sofascore.com/tournament/rugby/rugby-union/{slug}/{tid}"


def _parse_fixtures_from_html(html: str) -> List[dict]:
    try:
        soup = BeautifulSoup(html, "lxml")
    except FeatureNotFound:
        soup = BeautifulSoup(html, "html.parser")
    # Try to find embedded JSON data
    scripts = soup.find_all("script")
    for script in scripts:
        text = script.string or ""
        if not text:
            continue
        if "__NEXT_DATA__" in text or "window.__APOLLO_STATE__" in text:
            try:
                json_text = text.split("=", 1)[-1].strip()
                if json_text.endswith(";"):
                    json_text = json_text[:-1]
                data = json.loads(json_text)
                fixtures = []
                stack = [data]
                while stack:
                    item = stack.pop()
                    if isinstance(item, dict):
                        if {"homeTeam", "awayTeam", "startTimestamp"}.issubset(item.keys()):
                            fixtures.append(item)
                        else:
                            stack.extend(item.values())
                    elif isinstance(item, list):
                        stack.extend(item)
                if fixtures:
                    return fixtures
            except Exception:
                continue
    return []


async def load_upcoming(days: int = 14) -> int:
    now_utc = datetime.now(timezone.utc)
    horizon = now_utc + timedelta(days=days)
    created_count = 0

    async with httpx.AsyncClient(headers={"User-Agent": "rvf/0.1"}) as client:
        for tid in settings.sofascore_tournament_ids:
            url = _tournament_url(tid)
            try:
                html = await _fetch_html(client, url)
            except Exception:
                continue
            raw_items = _parse_fixtures_from_html(html)
            if not raw_items:
                continue

            with session_scope() as session:
                tournament: Optional[Tournament] = (
                    session.query(Tournament)
                    .filter(
                        Tournament.source == "sofascore",
                        Tournament.source_tournament_id == str(tid),
                    )
                    .one_or_none()
                )
                if tournament is None:
                    tournament = Tournament(
                        name=f"Tournament {tid}", source="sofascore", source_tournament_id=str(tid)
                    )
                    session.add(tournament)
                    session.flush()

                for item in raw_items:
                    try:
                        start_ts = item.get("startTimestamp")
                        kickoff = (
                            datetime.fromtimestamp(start_ts, tz=timezone.utc)
                            if isinstance(start_ts, (int, float))
                            else dateparser.parse(item.get("startDate", ""))
                        )
                        if kickoff is None:
                            continue
                        if not (now_utc <= kickoff <= horizon):
                            continue
                        home = item.get("homeTeam", {}).get("name") or item.get("home", {}).get("name")
                        away = item.get("awayTeam", {}).get("name") or item.get("away", {}).get("name")
                        if not home or not away:
                            continue
                        venue = item.get("venue", {}).get("city") or None
                        event_id = str(item.get("id") or item.get("eventId") or "") or None
                    except Exception:
                        continue

                    exists: Optional[Fixture] = (
                        session.query(Fixture)
                        .filter(
                            Fixture.tournament_id == tournament.id,
                            Fixture.kickoff_utc == kickoff,
                            Fixture.home_team == home,
                            Fixture.away_team == away,
                        )
                        .one_or_none()
                    )
                    if exists is not None:
                        continue

                    fx = Fixture(
                        tournament_id=tournament.id,
                        sofascore_event_id=event_id,
                        kickoff_utc=kickoff,
                        home_team=home,
                        away_team=away,
                        venue=venue,
                        status="scheduled",
                    )
                    session.add(fx)
                    created_count += 1

    return created_count