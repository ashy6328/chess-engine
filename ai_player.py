from chess_engine import ChessEngine

class AIPlayer:
    def __init__(self, depth=3):
        self.depth = depth
        self.engine = ChessEngine(depth)

    def get_best_move(self, board):
        """Return the best Move object for the current board."""
        return self.engine.get_best_move(board, self.depth)

    def minimax(self, board, depth, alpha, beta, maximizing_player):
        """Wrapper for the engine's minimax function."""
        return self.engine.minimax(board, depth, alpha, beta, maximizing_player)

def get_ai_move(board, depth=3):
    ai = AIPlayer(depth)
    return ai.get_best_move(board)
