import shutil

import chess
import chess.engine

STOCKFISH_PATH = shutil.which("stockfish") or "/usr/games/stockfish"


def best_move(fen: str, skill: int = 5, think_time: float = 0.5) -> str:
    """Return Stockfish's best move for this position, in UCI (e.g. 'e7e5').

    skill: 0 (weakest) to 20 (strongest)
    """
    board = chess.Board(fen)
    with chess.engine.SimpleEngine.popen_uci(STOCKFISH_PATH) as engine:
        engine.configure({"Skill Level": skill})
        result = engine.play(board, chess.engine.Limit(time=think_time))
    return result.move.uci()