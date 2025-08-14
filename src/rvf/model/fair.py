from __future__ import annotations

from dataclasses import dataclass

from .elo import expected_score


@dataclass
class FairParams:
    home_field_advantage_points: float = 0.0
    draw_prior: float = 0.05


def compute_win_draw_probs(
    home_elo: float,
    away_elo: float,
    params: FairParams,
) -> tuple[float, float, float]:
    adjusted_delta = (home_elo + params.home_field_advantage_points) - away_elo
    p_home = expected_score(adjusted_delta)
    p_away = 1.0 - p_home
    p_draw = max(0.0, min(0.3, params.draw_prior))

    total = p_home + p_draw + p_away
    if total <= 0:
        return 1 / 3, 1 / 3, 1 / 3
    return p_home / total, p_draw / total, p_away / total


def prob_to_decimal_odds(p: float) -> float:
    p = max(1e-6, min(0.999999, p))
    return 1.0 / p