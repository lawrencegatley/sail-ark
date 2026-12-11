import json

import pytest

from sailark import save as savefile
from sailark.__main__ import main
from sailark.world import World


def test_same_seed_same_world():
    a, b = World.new(seed=42), World.new(seed=42)
    a.step(1000)
    for _ in range(10):
        b.step(100)
    assert a.snapshot() == b.snapshot()


def test_ship_moves_with_its_body():
    w = World.new()
    w.step(50)
    snap = w.snapshot()
    assert snap["ship"]["position_au"] == pytest.approx(snap["positions_au"][w.ship.docked_at])


def test_save_and_load_continue_identically(tmp_path):
    a = World.new(seed=9)
    a.step(400)
    path = tmp_path / "game.save.json"
    savefile.save(a, path)
    b = savefile.load(path)
    assert b.snapshot() == a.snapshot()
    a.step(3650)
    b.step(3650)
    assert b.snapshot() == a.snapshot()
    assert not path.with_suffix(".json.tmp").exists()


def test_load_rejects_other_files(tmp_path):
    p = tmp_path / "x.json"
    p.write_text(json.dumps({"format": "something-else"}))
    with pytest.raises(savefile.SaveError):
        savefile.load(p)


def test_unknown_dock_is_rejected():
    w = World.new()
    w.ship.docked_at = "Nowhere"
    with pytest.raises(ValueError):
        World(w.system, w.ship, w.clock, w.rng)


def test_headless_run_command(tmp_path, capsys):
    out = tmp_path / "end.save.json"
    assert main(["run", "--days", "3650", "--seed", "3", "--save", str(out)]) == 0
    assert "Year 11, day 1" in capsys.readouterr().out
    assert savefile.load(out).clock.day == 3650
