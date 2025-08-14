from __future__ import annotations

from dataclasses import dataclass


@dataclass
class EloParams:
    k_factor: float = 12.0
    home_field_advantage_points: float = 0.0


def expected_score(delta_points: float) -> float:
    exponent = -delta_points / 400.0
    return 1.0 / (1.0 + 10.0 ** exponent)


def update_elo(
    home_rating: float,
    away_rating: float,
    outcome: float,
    params: EloParams,
) -> tuple[float, float]:
    adjusted_delta = (home_rating + params.home_field_advantage_points) - away_rating
    expected_home = expected_score(adjusted_delta)
    expected_away = 1.0 - expected_home

    home_new = home_rating + params.k_factor * (outcome - expected_home)
    away_new = away_rating + params.k_factor * ((1.0 - outcome) - expected_away)
    return home_new, away_new