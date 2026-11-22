import math

PIECE_VALUES = {
    'P': 100,
    'N': 320,
    'B': 330,
    'R': 500,
    'Q': 900,
    'K': 20000
}

# Piece-square tables for White (from row 0 = rank 8 down to row 7 = rank 1)
# For Black, row index is flipped: (7 - r)
PST = {
    'P': [
        [0,   0,   0,   0,   0,   0,   0,   0],
        [50, 50,  50,  50,  50,  50,  50,  50],
        [10, 10,  20,  30,  30,  20,  10,  10],
        [5,   5,  10,  25,  25,  10,   5,   5],
        [0,   0,   0,  20,  20,   0,   0,   0],
        [5,  -5, -10,   0,   0, -10,  -5,   5],
        [5,  10,  10, -20, -20,  10,  10,   5],
        [0,   0,   0,   0,   0,   0,   0,   0]
    ],
    'N': [
        [-50, -40, -30, -30, -30, -30, -40, -50],
        [-40, -20,   0,   5,   5,   0, -20, -40],
        [-30,   5,  10,  15,  15,  10,   5, -30],
        [-30,   0,  15,  20,  20,  15,   0, -30],
        [-30,   5,  15,  20,  20,  15,   5, -30],
        [-30,   0,  10,  15,  15,  10,   0, -30],
        [-40, -20,   0,   0,   0,   0, -20, -40],
        [-50, -40, -30, -30, -30, -30, -40, -50]
    ],
    'B': [
        [-20, -10, -10, -10, -10, -10, -10, -20],
        [-10,   5,   0,   0,   0,   0,   5, -10],
        [-10,  10,  10,  10,  10,  10,  10, -10],
        [-10,   0,  10,  15,  15,  10,   0, -10],
        [-10,   5,  10,  15,  15,  10,   5, -10],
        [-10,   0,  10,  10,  10,  10,   0, -10],
        [-10,   5,   0,   0,   0,   0,   5, -10],
        [-20, -10, -10, -10, -10, -10, -10, -20]
    ],
    'R': [
        [0,   0,   0,   5,   5,   0,   0,   0],
        [15, 20,  20,  20,  20,  20,  20,  15],
        [-5,  0,   0,   0,   0,   0,   0,  -5],
        [-5,  0,   0,   0,   0,   0,   0,  -5],
        [-5,  0,   0,   0,   0,   0,   0,  -5],
        [-5,  0,   0,   0,   0,   0,   0,  -5],
        [-5,  0,   0,   0,   0,   0,   0,  -5],
        [0,   0,   0,   5,   5,   0,   0,   0]
    ],
    'Q': [
        [-20, -10, -10,  -5,  -5, -10, -10, -20],
        [-10,   0,   5,   0,   0,   0,   0, -10],
        [-10,   5,   5,   5,   5,   5,   0, -10],
        [ -5,   0,   5,   5,   5,   5,   0,  -5],
        [ -5,   0,   5,   5,   5,   5,   0,  -5],
        [-10,   0,   5,   5,   5,   5,   0, -10],
        [-10,   0,   0,   0,   0,   0,   0, -10],
        [-20, -10, -10,  -5,  -5, -10, -10, -20]
    ],
    'K': [
        [-50, -40, -30, -20, -20, -30, -40, -50],
        [-30, -30, -30, -30, -30, -30, -30, -30],
        [-30, -30, -20, -20, -20, -20, -30, -30],
        [-30, -20, -10,   0,   0, -10, -20, -30],
        [-20, -10,   0,  10,  10,   0, -10, -20],
        [-10,   0,  10,  10,  10,  10,   0, -10],
        [ 20,  20,   0,   0,   0,   0,  20,  20],
        [ 20,  30,  10,   0,   0,  10,  30,  20]
    ]
}

class ChessEngine:
    def __init__(self, depth=3):
        self.depth = depth
        self.transposition_table = {}
        self.nodes_evaluated = 0

    def evaluate(self, board):
        """High-speed positional and material evaluation function.
        Positive score favors White, negative favors Black."""
        score = 0
        white_bishops = 0
        black_bishops = 0

        for r in range(8):
            row = board.board[r]
            for c in range(8):
                piece = row[c]
                if piece == '.':
                    continue

                piece_type = piece.upper()
                val = PIECE_VALUES[piece_type]

                if piece.isupper():  # White
                    val += PST[piece_type][r][c]
                    score += val
                    if piece_type == 'B':
                        white_bishops += 1
                else:  # Black
                    val += PST[piece_type][7 - r][c]
                    score -= val
                    if piece_type == 'B':
                        black_bishops += 1

        # Bishop pair bonus
        if white_bishops >= 2:
            score += 30
        if black_bishops >= 2:
            score -= 30

        return score

    def score_move(self, move, hash_move=None):
        """Assign ordering priority to a move."""
        if hash_move is not None and move == hash_move:
            return 1000000

        score = 0
        # Captures: MVV-LVA
        if move.captured and move.captured != '.':
            victim_val = PIECE_VALUES.get(move.captured.upper(), 100)
            attacker_val = PIECE_VALUES.get(move.piece.upper(), 100)
            score += 10000 + (victim_val * 10) - (attacker_val // 10)
        elif move.is_en_passant:
            score += 10900

        # Queen promotion
        if move.promotion:
            promo_type = move.promotion.upper()
            score += 8000 + PIECE_VALUES.get(promo_type, 900)

        # Castling
        if move.is_castling:
            score += 500

        return score

    def order_moves(self, moves, hash_move=None):
        """Sort moves with highest priority first."""
        moves.sort(key=lambda m: self.score_move(m, hash_move), reverse=True)
        return moves

    def quiescence_search(self, board, alpha, beta, maximizing_player, depth=0):
        """Quiescence search to resolve captures and avoid the horizon effect."""
        self.nodes_evaluated += 1
        stand_pat = self.evaluate(board)

        if maximizing_player:
            if stand_pat >= beta:
                return beta
            if stand_pat > alpha:
                alpha = stand_pat
        else:
            if stand_pat <= alpha:
                return alpha
            if stand_pat < beta:
                beta = stand_pat

        if depth >= 4:
            return stand_pat

        # Generate pseudo-captures and promotions
        legal_moves = board.get_legal_moves()
        captures = [
            m for m in legal_moves 
            if (m.captured and m.captured != '.') or m.promotion or m.is_en_passant
        ]
        if not captures:
            return stand_pat

        captures = self.order_moves(captures)

        for move in captures:
            board.push_move(move)
            score = self.quiescence_search(board, alpha, beta, not maximizing_player, depth + 1)
            board.undo_move()

            if maximizing_player:
                if score >= beta:
                    return beta
                if score > alpha:
                    alpha = score
            else:
                if score <= alpha:
                    return alpha
                if score < beta:
                    beta = score

        return alpha if maximizing_player else beta

    def minimax(self, board, depth, alpha, beta, maximizing_player):
        """Alpha-beta search with transposition table and quiescence."""
        self.nodes_evaluated += 1
        state_key = board.get_state_key()
        alpha_orig = alpha
        beta_orig = beta

        hash_move = None
        if state_key in self.transposition_table:
            entry_depth, entry_score, entry_flag, entry_move = self.transposition_table[state_key]
            hash_move = entry_move
            if entry_depth >= depth:
                if entry_flag == "EXACT":
                    return entry_score, entry_move
                elif entry_flag == "LOWERBOUND":
                    alpha = max(alpha, entry_score)
                elif entry_flag == "UPPERBOUND":
                    beta = min(beta, entry_score)
                if alpha >= beta:
                    return entry_score, entry_move

        if depth == 0:
            return self.quiescence_search(board, alpha, beta, maximizing_player), None

        legal_moves = board.get_legal_moves()
        if not legal_moves:
            color = 'w' if board.white_to_move else 'b'
            if board.is_in_check(color):
                # Checkmate: favor faster mates
                mate_score = -200000 - depth if maximizing_player else 200000 + depth
                return mate_score, None
            else:
                # Stalemate
                return 0, None

        if board.is_game_draw():
            return 0, None

        legal_moves = self.order_moves(legal_moves, hash_move)
        best_move = legal_moves[0]

        if maximizing_player:
            max_eval = -math.inf
            for move in legal_moves:
                board.push_move(move)
                eval_score, _ = self.minimax(board, depth - 1, alpha, beta, False)
                board.undo_move()

                if eval_score > max_eval:
                    max_eval = eval_score
                    best_move = move

                alpha = max(alpha, eval_score)
                if beta <= alpha:
                    break
            final_eval = max_eval
        else:
            min_eval = math.inf
            for move in legal_moves:
                board.push_move(move)
                eval_score, _ = self.minimax(board, depth - 1, alpha, beta, True)
                board.undo_move()

                if eval_score < min_eval:
                    min_eval = eval_score
                    best_move = move

                beta = min(beta, eval_score)
                if beta <= alpha:
                    break
            final_eval = min_eval

        # Transposition table flag
        if final_eval <= alpha_orig:
            flag = "UPPERBOUND"
        elif final_eval >= beta_orig:
            flag = "LOWERBOUND"
        else:
            flag = "EXACT"

        self.transposition_table[state_key] = (depth, final_eval, flag, best_move)
        return final_eval, best_move

    def get_best_move(self, board, max_depth=None):
        """Iterative deepening search returning the best move."""
        if max_depth is None:
            max_depth = self.depth

        self.nodes_evaluated = 0
        best_move = None
        best_score = 0

        # Iterative deepening
        for current_depth in range(1, max_depth + 1):
            score, move = self.minimax(
                board,
                current_depth,
                -math.inf,
                math.inf,
                board.white_to_move
            )
            if move is not None:
                best_move = move
                best_score = score

            # If checkmate is found, no need to search deeper
            if abs(best_score) >= 150000:
                break

        print(f"Nodes evaluated: {self.nodes_evaluated}, Best score: {best_score / 100:.2f}")
        return best_move
