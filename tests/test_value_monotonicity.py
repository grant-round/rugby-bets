from rvf.services.value import compute_value_metrics


def test_value_monotonicity_with_rising_book_price():
    fair_prob = 0.4
    v1, _ = compute_value_metrics(2.0, fair_prob)
    v2, _ = compute_value_metrics(2.2, fair_prob)
    assert v2 >= v1