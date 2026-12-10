
export type GameState = {
  fen: string;
  pgn: string;
  turn: "white" | "black";
  legal_moves: string[];
  move_count: number;
  is_check: boolean;
  is_checkmate: boolean;
  is_stalemate: boolean;
  is_game_over: boolean;
  result: string;
};

const API = "http://127.0.0.1:8000";

async function request<T>(
  path: string,
  options?: RequestInit
): Promise<T> {
  const response = await fetch(`${API}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });

  if (!response.ok) {
    throw new Error(`API error: ${response.status}`);
  }

  return response.json();
}

export const chessAPI = {
  createGame: () =>
    request<{ game_id: string; state: GameState }>(
      "/games",
      { method: "POST" }
    ),

  getGame: (id: string) =>
    request<GameState>(`/games/${id}`),

  makeMove: (id: string, uci: string) =>
    request<GameState>(`/games/${id}/moves`, {
      method: "POST",
      body: JSON.stringify({ uci }),
    }),

  undo: (id: string) =>
    request<GameState>(`/games/${id}/undo`, {
      method: "POST",
    }),

  aiMove: (id: string, skill: number) =>
    request<GameState>(`/games/${id}/ai-move?skill=${skill}`, {
      method: "POST",
    }),
};
