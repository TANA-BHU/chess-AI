import { useEffect, useState } from "react";
import { chessAPI, type GameState } from "./api";

function App() {
  const [gameId, setGameId] = useState("");
  const [game, setGame] = useState<GameState | null>(null);
  const [error, setError] = useState("");

  async function startGame() {
    try {
      setError("");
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

  return (
    <main style={{ padding: 40 }}>
      <h1>Grandmaster AI</h1>
      <button onClick={startGame}>New Game</button>
      {error && <p>{error}</p>}
      {game && (
        <>
          <h2>Backend Connected!</h2>
          <p>Game ID: {gameId}</p>
          <p>Turn: {game.turn}</p>
          <p>Legal moves: {game.legal_moves.length}</p>
          <p>FEN: {game.fen}</p>
        </>
      )}
    </main>
  );
}

export default App;