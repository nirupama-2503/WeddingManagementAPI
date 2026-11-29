def calculate_total(amount1, amount2):
    return amount1 + amount2


def test_calculate_total():

    result = calculate_total(100, 200)

    assert result == 300