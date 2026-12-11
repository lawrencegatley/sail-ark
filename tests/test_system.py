import math

import pytest

from sailark.rng import RngStreams
from sailark.system import StarSystem, SystemFileError
from sailark.units import AU_KM, DAY_S, SOLAR_MASS_KG


@pytest.fixture
def system():
    return StarSystem.load("kestrel", RngStreams(1).stream("system"))


def test_planet_period_follows_keplers_third_law(system):
    # P[years] = a[AU]^1.5 / sqrt(M[solar]) when the planet's mass is negligible.
    v = system.body("Verdance")
    expected_days = 365.256_36 * 0.88 ** 1.5 / math.sqrt(0.92)
    assert v.period_days == pytest.approx(expected_days, rel=1e-4)


def test_body_returns_to_start_after_one_period(system):
    # Measured relative to the parent, since a moon's parent has moved on meanwhile.
    def offset(b, t):
        (x, y), (px, py) = system.position(b.name, t), system.position(b.parent, t)
        return (x - px, y - py)

    for b in system.bodies:
        assert math.dist(offset(b, 0.0), offset(b, b.period_s)) < 1e-9 * b.a_km


def test_moons_stay_at_their_orbit_radius_from_parent(system):
    for t in (0.0, 123.4 * DAY_S, 5000 * DAY_S):
        pos = system.positions(t)
        for b in system.bodies:
            dist = math.dist(pos[b.name], pos[b.parent])
            assert dist == pytest.approx(b.a_km, rel=1e-9)


def test_positions_and_position_agree(system):
    t = 777 * DAY_S
    allpos = system.positions(t)
    for b in system.bodies:
        assert system.position(b.name, t) == pytest.approx(allpos[b.name])


def test_moon_orbits_are_inside_hill_spheres(system):
    for b in system.bodies:
        if b.kind == "moon":
            assert b.a_km < system.hill_radius_km(system.body(b.parent))


def test_asteroid_phases_come_from_the_seed():
    a = StarSystem.load("kestrel", RngStreams(1).stream("system"))
    b = StarSystem.load("kestrel", RngStreams(1).stream("system"))
    c = StarSystem.load("kestrel", RngStreams(2).stream("system"))
    assert a.body("Pell").phase_deg == b.body("Pell").phase_deg
    assert a.body("Pell").phase_deg != c.body("Pell").phase_deg
    # Fixed phases in the file are not random.
    assert a.body("Verdance").phase_deg == c.body("Verdance").phase_deg == 0.0


def _tiny(**moon):
    return {
        "name": "t",
        "star": {"name": "S", "mass_solar": 1.0},
        "bodies": [
            {"name": "P", "kind": "rocky", "a_au": 1.0, "mass_kg": 6e24, "radius_km": 6400, "phase_deg": 0},
            {"name": "M", "kind": "moon", "parent": "P", "mass_kg": 7e22, "radius_km": 1700, "phase_deg": 0, **moon},
        ],
    }


def test_rejects_moon_outside_hill_sphere():
    StarSystem.from_dict(_tiny(a_km=384_400))           # fine
    with pytest.raises(SystemFileError, match="Hill"):
        StarSystem.from_dict(_tiny(a_km=3_000_000))


def test_rejects_moon_inside_its_planet():
    with pytest.raises(SystemFileError, match="inside"):
        StarSystem.from_dict(_tiny(a_km=1000))


def test_rejects_unknown_parent_and_both_distances():
    with pytest.raises(SystemFileError, match="parent"):
        StarSystem.from_dict(_tiny(a_km=384_400, parent="Nope"))
    with pytest.raises(SystemFileError, match="exactly one"):
        StarSystem.from_dict(_tiny(a_km=384_400, a_au=0.1))


def test_missing_phase_needs_a_random_stream():
    data = _tiny(a_km=384_400)
    del data["bodies"][1]["phase_deg"]
    with pytest.raises(SystemFileError, match="phase"):
        StarSystem.from_dict(data)


def test_star_mass_in_solar_units(system):
    assert system.star.mass_kg == pytest.approx(0.92 * SOLAR_MASS_KG)
    assert system.body("Hollow").a_km == pytest.approx(11.6 * AU_KM)
