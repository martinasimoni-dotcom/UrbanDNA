"""S01: the uniform-age-share rule (no network, no data folders)."""

from moreless.indicators.access_gap import UNIFORM_LIMIT, modal_age_zone_share


def test_uniform_share_is_detected():
    pop = {"a": 100.0, "b": 300.0, "c": 50.0}
    kids = {k: v * 0.19 for k, v in pop.items()}
    assert modal_age_zone_share(pop, kids) == 1.0 >= UNIFORM_LIMIT


def test_varied_share_passes():
    pop = {"a": 100.0, "b": 100.0, "c": 100.0, "d": 100.0}
    kids = {"a": 15.0, "b": 20.0, "c": 25.0, "d": 30.0}
    assert modal_age_zone_share(pop, kids) == 0.25 < UNIFORM_LIMIT


def test_empty_counts_as_uniform():
    assert modal_age_zone_share({}, {}) == 1.0
