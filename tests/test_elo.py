from rvf.model.elo import expected_score


def test_expected_score_monotonic():
    assert expected_score(0) == 0.5
    assert expected_score(200) > expected_score(100)
    assert expected_score(400) > 0.7
    assert 0.0 < expected_score(1000) < 1.0