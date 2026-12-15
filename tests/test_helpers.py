from app.helpers import compute_discount


def test_discount_normal_small():
    assert compute_discount(50, "normal") == 47.5


def test_discount_zero():
    assert compute_discount(0, "normal") == 0
