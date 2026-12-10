from fastapi import APIRouter, HTTPException, status
from app.schemas.game import CreateGameResponse, GameStateResponse, MoveRequest
from app.services.game_service import GameNotFoundError, IllegalMoveError, game_service

router = APIRouter()

@router.post("/games", response_model=CreateGameResponse, status_code=status.HTTP_201_CREATED, tags=["games"])
def create_game():
    game = game_service.create_game()
    return CreateGameResponse(game_id=game.game_id, state=game.to_state())

@router.get("/games/{game_id}", response_model=GameStateResponse, tags=["games"])
def get_game(game_id: str):
    try:
        return game_service.get_game(game_id).to_state()
    except GameNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

@router.get("/games/{game_id}/legal-moves", tags=["games"])
def get_legal_moves(game_id: str):
    try:
        return {"moves": game_service.get_game(game_id).legal_moves()}
    except GameNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

@router.post("/games/{game_id}/moves", response_model=GameStateResponse, tags=["games"])
def submit_move(game_id: str, request: MoveRequest):
    try:
        return game_service.submit_move(game_id, request.uci).to_state()
    except GameNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except IllegalMoveError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

@router.post("/games/{game_id}/undo", response_model=GameStateResponse, tags=["games"])
def undo_move(game_id: str):
    try:
        return game_service.undo_move(game_id).to_state()
    except GameNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except IllegalMoveError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
