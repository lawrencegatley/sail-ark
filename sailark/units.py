"""Physical constants and unit conversions.

The engine works in SI-derived units: kilometres for distance, kilograms for
mass and seconds for time. One game tick is one day.
"""

G_KM3 = 6.674_30e-20          # gravitational constant, km^3 kg^-1 s^-2
AU_KM = 149_597_870.7         # astronomical unit, km
DAY_S = 86_400.0              # one day, s
YEAR_DAYS = 365               # game calendar year, days

SOLAR_MASS_KG = 1.988_47e30
SOLAR_LUMINOSITY_W = 3.828e26
SOLAR_RADIUS_KM = 695_700.0


def au_to_km(au: float) -> float:
    return au * AU_KM


def km_to_au(km: float) -> float:
    return km / AU_KM
