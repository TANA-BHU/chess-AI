from dataclasses import dataclass, field
from threading import RLock
from uuid import uuid4
import chess
import chess.pgn

class GameNotFoundError(Exception):
    pass

class IllegalMoveError(Exception):
    pass

@dataclass
class ChessGame:
    game_id: str
    board: chess.Board = field(default_factory=chess.Board)

    def legal_moves(self) -> list[str]:
        return [move.uci() for move in self.board.legal_moves]

    def to_state(self) -> dict:
        game = chess.pgn.Game()
        node = game
        for move in self.board.move_stack:
            node = node.add_variation(move)
        exporter = chess.pgn.StringExporter(headers=True, variations=False, comments=False)
        outcome = self.board.outcome(claim_draw=True)
        return {
            "fen": self.board.fen(),
            "pgn": game.accept(exporter),
            "turn": "white" if self.board.turn == chess.WHITE else "black",
            "legal_moves": self.legal_moves(),
            "move_count": self.board.ply(),
            "is_check": self.board.is_check(),
            "is_checkmate": self.board.is_checkmate(),
            "is_stalemate": self.board.is_stalemate(),
            "is_game_over": self.board.is_game_over(claim_draw=True),
            "result": outcome.result() if outcome else "*",
        }

class GameService:
    # In-memory registry; a database repository will replace this in a later stage.
    def __init__(self):
        self._games: dict[str, ChessGame] = {}
        self._lock = RLock()

    def create_game(self) -> ChessGame:
        game = ChessGame(game_id=str(uuid4()))
        with self._lock:
            self._games[game.game_id] = game
        return game

    def get_game(self, game_id: str) -> ChessGame:
        with self._lock:
            game = self._games.get(game_id)
            if game is None:
                raise GameNotFoundError(f"Game '{game_id}' was not found.")
            return game

    def submit_move(self, game_id: str, uci: str) -> ChessGame:
        with self._lock:
            game = self.get_game(game_id)
            if game.board.is_game_over(claim_draw=True):
                raise IllegalMoveError("The game is already over.")
            try:
                move = chess.Move.from_uci(uci.lower())
            except ValueError as exc:
                raise IllegalMoveError(f"Invalid UCI move: {uci}") from exc
            if move not in game.board.legal_moves:
                raise IllegalMoveError(f"Illegal move: {uci}")
            game.board.push(move)
            return game

    def undo_move(self, game_id: str) -> ChessGame:
        with self._lock:
            game = self.get_game(game_id)
            if not game.board.move_stack:
                raise IllegalMoveError("There are no moves to undo.")
            game.board.pop()
            return game

game_service = GameService()
