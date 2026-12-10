from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_create_game_returns_standard_start_position():
    response = client.post("/games")
    assert response.status_code == 201
    state = response.json()["state"]
    assert state["turn"] == "white"
    assert state["move_count"] == 0
    assert len(state["legal_moves"]) == 20
    assert state["fen"].startswith("rnbqkbnr/pppppppp")

def test_submit_legal_move_updates_position():
    game_id = client.post("/games").json()["game_id"]
    response = client.post(f"/games/{game_id}/moves", json={"uci": "e2e4"})
    assert response.status_code == 200
    assert response.json()["turn"] == "black"
    assert response.json()["move_count"] == 1
    assert "1. e4" in response.json()["pgn"]

def test_illegal_move_is_rejected():
    game_id = client.post("/games").json()["game_id"]
    response = client.post(f"/games/{game_id}/moves", json={"uci": "e2e5"})
    assert response.status_code == 400

def test_undo_restores_previous_position():
    game_id = client.post("/games").json()["game_id"]
    initial_fen = client.get(f"/games/{game_id}").json()["fen"]
    client.post(f"/games/{game_id}/moves", json={"uci": "e2e4"})
    response = client.post(f"/games/{game_id}/undo")
    assert response.status_code == 200
    assert response.json()["fen"] == initial_fen

def test_unknown_game_returns_404():
    assert client.get("/games/not-a-real-game").status_code == 404
