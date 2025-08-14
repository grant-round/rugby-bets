from __future__ import annotations

from typing import Tuple


def decimal_to_prob(decimal_odds: float) -> float:
    decimal_odds = max(1e-6, decimal_odds)
    return 1.0 / decimal_odds


def compute_value_metrics(book_price: float, fair_prob: float) -> Tuple[float, float]:
    book_prob = decimal_to_prob(book_price)
    fair_odds = 1.0 / max(1e-9, fair_prob)
    value_pct = (book_price / fair_odds - 1.0) * 100.0
    edge_prob = book_prob - fair_prob
    return value_pct, edge_prob


def is_bet(value_pct: float, edge_prob: float) -> bool:
    return value_pct >= 2.5 and edge_prob >= 0.015