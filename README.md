# Grandmaster AI

Stage 01: FastAPI chess backend foundation.

## Setup (Ubuntu)
```bash
unzip grandmaster-ai-starter.zip
cd grandmaster-ai
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Run and test
```bash
uvicorn app.main:app --reload
pytest -q
```
Open http://127.0.0.1:8000/docs for interactive API docs.

## Endpoints
- `GET /health`
- `POST /games`
- `GET /games/{game_id}`
- `GET /games/{game_id}/legal-moves`
- `POST /games/{game_id}/moves` with `{"uci":"e2e4"}`
- `POST /games/{game_id}/undo`

Moves use UCI notation. Promotion includes a suffix, e.g. `a7a8q`.

Game storage is currently in-memory: games reset when the API restarts.
PostgreSQL persistence, frontend, Stockfish, GM data ingestion, model training,
and the agent layer will be added in subsequent stages.
