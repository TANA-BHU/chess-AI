import { useEffect, useState, type CSSProperties } from "react";
import { Chessboard } from "react-chessboard";
import { chessAPI, type GameState } from "./api";

function App() {
  const [gameId, setGameId] = useState("");
  const [game, setGame] = useState<GameState | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [skill, setSkill] = useState(5);
  const [thinking, setThinking] = useState(false);

  async function startGame() {
    try {
      setError("");
      setSelected(null);
      const response = await chessAPI.createGame();
      setGameId(response.game_id);
      setGame(response.state);
    } catch (err) {
      setError(String(err));
    }
  }

  useEffect(() => {
    startGame();
  }, []);

  // Match from+to against the backend's legal moves (handles promotion -> queen)
  function findMove(from: string, to: string): string | null {
    if (!game || thinking) return null;
    const uci = from + to;
    if (game.legal_moves.includes(uci)) return uci;
    if (game.legal_moves.includes(uci + "q")) return uci + "q";
    return null;
  }

  async function sendMove(uci: string) {
    setSelected(null);
    try {
      setError("");
      const afterHuman = await chessAPI.makeMove(gameId, uci);
      setGame(afterHuman);
      if (!afterHuman.is_game_over) {
        setThinking(true);
        setGame(await chessAPI.aiMove(gameId, skill));
      }
    } catch (err) {
      setError(String(err));
    } finally {
      setThinking(false);
    }
  }

  async function undo() {
    try {
      setError("");
      setSelected(null);
      let state = await chessAPI.undo(gameId);
      if (state.turn === "black" && state.move_count > 0) {
        state = await chessAPI.undo(gameId);
      }
      setGame(state);
    } catch (err) {
      setError(String(err));
    }
  }

  function handleDrop({
    sourceSquare,
    targetSquare,
  }: {
    sourceSquare: string;
    targetSquare: string | null;
  }) {
    if (!targetSquare) return false;
    const uci = findMove(sourceSquare, targetSquare);
    if (!uci) return false;
    sendMove(uci);
    return true;
  }

  function handleSquareClick({ square }: { square: string }) {
    if (selected) {
      const uci = findMove(selected, square);
      if (uci) {
        sendMove(uci);
        return;
      }
    }
    setSelected(square);
  }

  // Legal move highlighting
  const squareStyles: Record<string, CSSProperties> = {};
  if (selected && game) {
    squareStyles[selected] = { background: "rgba(255, 255, 0, 0.4)" };
    game.legal_moves
      .filter((m) => m.startsWith(selected))
      .forEach((m) => {
        squareStyles[m.slice(2, 4)] = {
          background:
            "radial-gradient(circle, rgba(0,0,0,0.25) 25%, transparent 26%)",
        };
      });
  }

  // PGN = headers + blank line + moves
  const moves = game ? game.pgn.split("\n\n")[1] ?? "" : "";

  let status = "";
  if (game) {
    if (game.is_checkmate) status = `Checkmate! Result: ${game.result}`;
    else if (game.is_stalemate) status = "Stalemate (draw)";
    else if (game.is_game_over) status = `Game over: ${game.result}`;
    else status = `${game.turn}'s turn${game.is_check ? " (check!)" : ""}`;
    if (thinking) status = "Stockfish is thinking...";
  }

  return (
    <main style={{ padding: 40, maxWidth: 520, margin: "0 auto" }}>
      <h1>Grandmaster AI</h1>

      <div style={{ marginBottom: 12 }}>
        <button onClick={startGame}>New Game</button>{" "}
        <button
          onClick={undo}
          disabled={!game || game.move_count === 0 || thinking}
        >
          Undo
        </button>{" "}
        <label>
          Difficulty:{" "}
          <select
            value={skill}
            onChange={(e) => setSkill(Number(e.target.value))}
          >
            <option value={1}>Beginner</option>
            <option value={5}>Casual</option>
            <option value={10}>Club</option>
            <option value={15}>Strong</option>
            <option value={20}>Maximum</option>
          </select>
        </label>
      </div>

      {error && <p style={{ color: "crimson" }}>{error}</p>}

      {game && (
        <>
          <Chessboard
            options={{
              position: game.fen,
              onPieceDrop: handleDrop,
              onSquareClick: handleSquareClick,
              squareStyles,
              allowDragging: !game.is_game_over && !thinking,
            }}
          />
          <h3>{status}</h3>
          <p style={{ wordBreak: "break-word" }}>
            <strong>Moves:</strong> {moves}
          </p>
        </>
      )}
    </main>
  );
}

export default App;