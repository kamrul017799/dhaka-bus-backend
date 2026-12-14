"""
app/search/fare.py - the official bus fare rules.

PURPOSE
    Fare for one bus ride = distance x rate, rounded to the nearest taka,
    never below the minimum fare. With a bus change, each bus charges
    separately, so a trip's fare is the sum of its rides.
    (Dhaka city buses, BRTA, Sep 2026: Tk 2.70 per km, minimum Tk 10.)

HOW IT CONNECTS
    - The rate and minimum come from FARE_PER_KM and MIN_FARE in config.py / .env,
      so a fare change needs no code change.
    - app/search/service.py calls these for every search result.
    - ride_fare() is pure (numbers in, number out), so tests call it directly.
"""
from app.search.graph import Journey


def ride_fare(distance_km: float, rate: float, minimum: int) -> int:
    """Fare in taka for one ride: max(minimum, round(distance x rate))."""
    return max(minimum, round(distance_km * rate))


def journey_fare(journey: Journey, rate: float, minimum: int) -> int:
    """Each bus in the journey charges its own fare."""
    return sum(ride_fare(ride.distance_km, rate, minimum) for ride in journey.rides)
