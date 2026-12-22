"""Betting maths used in the guides. No key and no packages needed.

Run: python betting_math.py

Guides:
  https://oddssocket.com/guides/convert-odds-formats/
  https://oddssocket.com/guides/remove-vig-implied-probability/
  https://oddssocket.com/guides/kelly-criterion-odds/
"""
from fractions import Fraction


def to_american(decimal):
    if decimal >= 2:
        return round((decimal - 1) * 100)
    return round(-100 / (decimal - 1))


def from_american(american):
    return american / 100 + 1 if american > 0 else 100 / abs(american) + 1


def to_fractional(decimal):
    f = Fraction(decimal - 1).limit_denominator(20)
    return str(f.numerator) + "/" + str(f.denominator)


def no_vig(prices):
    """prices: outcome -> decimal odds. Returns the margin and the fair odds."""
    inverse = {k: 1 / v for k, v in prices.items()}
    total = sum(inverse.values())
    fair = {k: round(total / p, 3) for k, p in inverse.items()}
    return total - 1, fair


def kelly(odds, fair, fraction=0.25, cap=0.05):
    """Share of bankroll to stake. fair is the fair decimal price."""
    p = 1 / fair
    full = (p * odds - 1) / (odds - 1)
    return max(0.0, min(full * fraction, cap))


if __name__ == "__main__":
    print(to_american(2.5), to_american(1.5), to_fractional(2.5), round(from_american(-110), 3))
    # 150 -200 3/2 1.909

    margin, fair = no_vig({"home": 2.10, "draw": 3.60, "away": 3.25})
    print(round(margin * 100, 1), fair)
    # 6.2 {'home': 2.229, 'draw': 3.822, 'away': 3.45}

    print(round(kelly(2.20, 2.11, fraction=1, cap=1), 4))   # 0.0355 full Kelly
    print(round(kelly(2.20, 2.11), 4))                      # 0.0089 quarter Kelly
