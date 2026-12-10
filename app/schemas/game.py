from pydantic import BaseModel, Field

class MoveRequest(BaseModel):
    uci: str = Field(min_length=4, max_length=5, pattern=r"^[a-h][1-8][a-h][1-8][qrbnQRBN]?$", examples=["e2e4", "e7e8q"])

class GameStateResponse(BaseModel):
    fen: str
    pgn: str
    turn: str
    legal_moves: list[str]
    move_count: int
    is_check: bool
    is_checkmate: bool
    is_stalemate: bool
    is_game_over: bool
    result: str

class CreateGameResponse(BaseModel):
    game_id: str
    state: GameStateResponse
