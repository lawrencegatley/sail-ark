import pytest
from fastapi.testclient import TestClient

from sailark.server import create_app
from sailark.world import World


@pytest.fixture
def client(tmp_path):
    app = create_app(World.new(seed=5), run_loop=False, save_dir=tmp_path)
    with TestClient(app) as c:
        yield c


def test_system_lists_every_body(client):
    data = client.get("/api/system").json()
    assert data["star"]["name"] == "Kestrel"
    names = {b["name"] for b in data["bodies"]}
    assert {"Verdance", "Lantern", "Brume", "Pell"} <= names
    assert all(b["period_days"] > 0 for b in data["bodies"])


def test_step_advances_the_day(client):
    assert client.get("/api/state").json()["day"] == 0
    assert client.post("/api/step", json={"days": 30}).json()["day"] == 30
    assert client.post("/api/step", json={"days": 0}).status_code == 422


def test_cannot_step_while_running(client):
    client.post("/api/control", json={"running": True})
    assert client.post("/api/step", json={"days": 1}).status_code == 409


def test_control_checks_speed(client):
    assert client.post("/api/control", json={"speed": 30}).json()["speed"] == 30
    assert client.post("/api/control", json={"speed": 31}).status_code == 422


def test_websocket_sends_state_and_updates(client):
    with client.websocket_connect("/ws") as ws:
        assert ws.receive_json()["day"] == 0
        client.post("/api/step", json={"days": 5})
        assert ws.receive_json()["day"] == 5


def test_save_writes_a_file(client, tmp_path):
    client.post("/api/step", json={"days": 12})
    r = client.post("/api/save", json={"name": "slot_1"})
    assert r.json() == {"saved": "slot_1.save.json", "day": 12}
    assert (tmp_path / "slot_1.save.json").exists()
    assert client.post("/api/save", json={"name": "../evil"}).status_code == 422


def test_real_server_has_a_websocket_library():
    # TestClient works without one, but uvicorn then silently refuses /ws.
    import importlib.util

    assert importlib.util.find_spec("websockets") or importlib.util.find_spec("wsproto")
