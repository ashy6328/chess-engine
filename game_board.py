from dataclasses import dataclass

@dataclass
class Move:
    fr: tuple          # (row, col)
    to: tuple          # (row, col)
    piece: str
    captured: str = '.'
    promotion: str = None
    is_en_passant: bool = False
    is_castling: bool = False

    def __eq__(self, other):
        if not isinstance(other, Move):
            return False
        return (self.fr == other.fr and self.to == other.to and 
                self.piece == other.piece and self.promotion == other.promotion)

    def __hash__(self):
        return hash((self.fr, self.to, self.piece, self.promotion))

class Board:
    def __init__(self):
        self.board = [
            list("rnbqkbnr"),
            list("pppppppp"),
            list("........"),
            list("........"),
            list("........"),
            list("........"),
            list("PPPPPPPP"),
            list("RNBQKBNR"),
        ]
        self.white_to_move = True
        self.castling_rights = {'K': True, 'Q': True, 'k': True, 'q': True}
        self.en_passant = None
        self.halfmove_clock = 0
        self.fullmove_number = 1
        self.history = []
        self._stack = []

    # --- Helpers ---
    def in_bounds(self, r, c):
        return 0 <= r < 8 and 0 <= c < 8

    def piece_color(self, piece):
        if piece == '.':
            return None
        return 'w' if piece.isupper() else 'b'

    def print_board(self):
        print("  a b c d e f g h")
        for r in range(8):
            print(8 - r, end=' ')
            for c in range(8):
                print(self.board[r][c], end=' ')
            print()
        print()

    def get_legal_moves_for_square(self, r, c):
        """Return all legal moves for the piece at (r, c)."""
        return [m for m in self.get_legal_moves() if m.fr == (r, c)]

    # --- King / Check ---
    def find_king(self, color):
        target = 'K' if color == 'w' else 'k'
        for r in range(8):
            for c in range(8):
                if self.board[r][c] == target:
                    return (r, c)
        return None

    def is_square_attacked(self, sq, by_color):
        r, c = sq
        # Pawns: if square is attacked by by_color, attacker pawn position
        step = 1 if by_color == 'w' else -1
        pawn = 'P' if by_color == 'w' else 'p'
        for dc in (-1, 1):
            rr, cc = r + step, c + dc
            if 0 <= rr < 8 and 0 <= cc < 8 and self.board[rr][cc] == pawn:
                return True

        # Knights
        for dr, dc in [(-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1)]:
            rr, cc = r + dr, c + dc
            if 0 <= rr < 8 and 0 <= cc < 8:
                p = self.board[rr][cc]
                if p != '.' and self.piece_color(p) == by_color and p.lower() == 'n':
                    return True

        # Sliding rook/queen
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            rr, cc = r + dr, c + dc
            while 0 <= rr < 8 and 0 <= cc < 8:
                p = self.board[rr][cc]
                if p != '.':
                    if self.piece_color(p) == by_color and p.lower() in ('r', 'q'):
                        return True
                    break
                rr += dr
                cc += dc

        # Sliding bishop/queen
        for dr, dc in [(-1, -1), (-1, 1), (1, -1), (1, 1)]:
            rr, cc = r + dr, c + dc
            while 0 <= rr < 8 and 0 <= cc < 8:
                p = self.board[rr][cc]
                if p != '.':
                    if self.piece_color(p) == by_color and p.lower() in ('b', 'q'):
                        return True
                    break
                rr += dr
                cc += dc

        # King (adjacent squares)
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                rr, cc = r + dr, c + dc
                if 0 <= rr < 8 and 0 <= cc < 8:
                    p = self.board[rr][cc]
                    if p != '.' and self.piece_color(p) == by_color and p.lower() == 'k':
                        return True

        return False

    def is_in_check(self, color):
        king_sq = self.find_king(color)
        if not king_sq:
            return True
        return self.is_square_attacked(king_sq, 'b' if color == 'w' else 'w')

    # --- Move generation ---
    def get_legal_moves(self, color=None):
        if color is None:
            color = 'w' if self.white_to_move else 'b'
        moves = self.generate_all_pseudo_legal_moves(color)
        moves.extend(self.generate_castling_moves(color))
        legal = []
        for m in moves:
            self.push_move(m)
            if not self.is_in_check(color):
                legal.append(m)
            self.undo_move()
        return legal

    def generate_pawn_moves(self, r, c, color):
        moves = []
        step = -1 if color == 'w' else 1
        start_row = 6 if color == 'w' else 1
        promo_row = 0 if color == 'w' else 7
        piece = self.board[r][c]

        # Single step forward
        nr = r + step
        if 0 <= nr < 8 and self.board[nr][c] == '.':
            if nr == promo_row:
                for promo in ('Q', 'R', 'B', 'N') if color == 'w' else ('q', 'r', 'b', 'n'):
                    moves.append(Move((r, c), (nr, c), piece, promotion=promo))
            else:
                moves.append(Move((r, c), (nr, c), piece))
                # Double step from start
                if r == start_row:
                    nnr = r + 2 * step
                    if 0 <= nnr < 8 and self.board[nnr][c] == '.':
                        moves.append(Move((r, c), (nnr, c), piece))

        # Captures
        for dc in (-1, 1):
            nc = c + dc
            if 0 <= nr < 8 and 0 <= nc < 8:
                target = self.board[nr][nc]
                if target != '.' and self.piece_color(target) != color:
                    if nr == promo_row:
                        for promo in ('Q', 'R', 'B', 'N') if color == 'w' else ('q', 'r', 'b', 'n'):
                            moves.append(Move((r, c), (nr, nc), piece, captured=target, promotion=promo))
                    else:
                        moves.append(Move((r, c), (nr, nc), piece, captured=target))

                # En passant
                if self.en_passant == (nr, nc):
                    cap_pawn = 'p' if color == 'w' else 'P'
                    moves.append(Move((r, c), (nr, nc), piece, captured=cap_pawn, is_en_passant=True))

        return moves

    def generate_all_pseudo_legal_moves(self, color):
        moves = []
        directions = {
            'N': [(-2, 1), (-2, -1), (-1, 2), (-1, -2), (1, 2), (1, -2), (2, 1), (2, -1)],
            'B': [(-1, -1), (-1, 1), (1, -1), (1, 1)],
            'R': [(-1, 0), (1, 0), (0, -1), (0, 1)],
            'Q': [(-1, -1), (-1, 1), (1, -1), (1, 1), (-1, 0), (1, 0), (0, -1), (0, 1)],
            'K': [(-1, -1), (-1, 1), (1, -1), (1, 1), (-1, 0), (1, 0), (0, -1), (0, 1)]
        }

        for r in range(8):
            for c in range(8):
                piece = self.board[r][c]
                if piece == '.' or self.piece_color(piece) != color:
                    continue

                piece_type = piece.upper()

                if piece_type == 'P':
                    moves.extend(self.generate_pawn_moves(r, c, color))
                    continue

                if piece_type in directions:
                    if piece_type in 'BRQ':
                        for dr, dc in directions[piece_type]:
                            rr, cc = r + dr, c + dc
                            while 0 <= rr < 8 and 0 <= cc < 8:
                                target = self.board[rr][cc]
                                if target == '.':
                                    moves.append(Move((r, c), (rr, cc), piece))
                                elif self.piece_color(target) != color:
                                    moves.append(Move((r, c), (rr, cc), piece, captured=target))
                                    break
                                else:
                                    break
                                rr += dr
                                cc += dc
                    else:
                        for dr, dc in directions[piece_type]:
                            rr, cc = r + dr, c + dc
                            if 0 <= rr < 8 and 0 <= cc < 8:
                                target = self.board[rr][cc]
                                if target == '.':
                                    moves.append(Move((r, c), (rr, cc), piece))
                                elif self.piece_color(target) != color:
                                    moves.append(Move((r, c), (rr, cc), piece, captured=target))

        return moves

    # --- Castling ---
    def generate_castling_moves(self, color):
        moves = []
        b = self.board
        if color == 'w':
            if b[7][4] != 'K':
                return moves
            # Kingside
            if self.castling_rights.get('K', False) and b[7][7] == 'R' and b[7][5] == '.' and b[7][6] == '.':
                if not self.is_square_attacked((7, 4), 'b') and not self.is_square_attacked((7, 5), 'b') and not self.is_square_attacked((7, 6), 'b'):
                    moves.append(Move((7, 4), (7, 6), 'K', is_castling=True))
            # Queenside
            if self.castling_rights.get('Q', False) and b[7][0] == 'R' and b[7][3] == '.' and b[7][2] == '.' and b[7][1] == '.':
                if not self.is_square_attacked((7, 4), 'b') and not self.is_square_attacked((7, 3), 'b') and not self.is_square_attacked((7, 2), 'b'):
                    moves.append(Move((7, 4), (7, 2), 'K', is_castling=True))
        else:
            if b[0][4] != 'k':
                return moves
            # Kingside
            if self.castling_rights.get('k', False) and b[0][7] == 'r' and b[0][5] == '.' and b[0][6] == '.':
                if not self.is_square_attacked((0, 4), 'w') and not self.is_square_attacked((0, 5), 'w') and not self.is_square_attacked((0, 6), 'w'):
                    moves.append(Move((0, 4), (0, 6), 'k', is_castling=True))
            # Queenside
            if self.castling_rights.get('q', False) and b[0][0] == 'r' and b[0][3] == '.' and b[0][2] == '.' and b[0][1] == '.':
                if not self.is_square_attacked((0, 4), 'w') and not self.is_square_attacked((0, 3), 'w') and not self.is_square_attacked((0, 2), 'w'):
                    moves.append(Move((0, 4), (0, 2), 'k', is_castling=True))
        return moves

    # --- Move push/pop (High-Performance) ---
    def push_move(self, move):
        snapshot = (
            [row[:] for row in self.board],
            self.white_to_move,
            self.castling_rights.copy(),
            self.en_passant,
            self.halfmove_clock,
            self.fullmove_number
        )
        self._stack.append(snapshot)

        r0, c0 = move.fr
        r1, c1 = move.to
        piece = self.board[r0][c0]

        if not hasattr(move, 'captured') or move.captured is None:
            move.captured = self.board[r1][c1]

        # En passant
        if move.is_en_passant:
            cap_r, cap_c = r0, c1
            move.captured = self.board[cap_r][cap_c]
            self.board[cap_r][cap_c] = '.'

        # Castling rook move
        if move.is_castling:
            if c1 == 6:  # Kingside
                self.board[r1][5] = self.board[r1][7]
                self.board[r1][7] = '.'
            elif c1 == 2:  # Queenside
                self.board[r1][3] = self.board[r1][0]
                self.board[r1][0] = '.'

        # Move piece
        self.board[r0][c0] = '.'
        if move.promotion:
            self.board[r1][c1] = move.promotion.upper() if piece.isupper() else move.promotion.lower()
        else:
            self.board[r1][c1] = piece

        # Castling rights update
        if piece == 'K':
            self.castling_rights['K'] = False
            self.castling_rights['Q'] = False
        elif piece == 'k':
            self.castling_rights['k'] = False
            self.castling_rights['q'] = False
        elif piece == 'R':
            if (r0, c0) == (7, 0): self.castling_rights['Q'] = False
            elif (r0, c0) == (7, 7): self.castling_rights['K'] = False
        elif piece == 'r':
            if (r0, c0) == (0, 0): self.castling_rights['q'] = False
            elif (r0, c0) == (0, 7): self.castling_rights['k'] = False

        if move.captured in ('R', 'r'):
            if (r1, c1) == (7, 0): self.castling_rights['Q'] = False
            elif (r1, c1) == (7, 7): self.castling_rights['K'] = False
            elif (r1, c1) == (0, 0): self.castling_rights['q'] = False
            elif (r1, c1) == (0, 7): self.castling_rights['k'] = False

        # En passant target
        self.en_passant = None
        if piece.lower() == 'p' and abs(r1 - r0) == 2:
            self.en_passant = ((r0 + r1) // 2, c0)

        # Clocks
        if piece.lower() == 'p' or (move.captured and move.captured != '.'):
            self.halfmove_clock = 0
        else:
            self.halfmove_clock += 1

        if not self.white_to_move:
            self.fullmove_number += 1

        self.white_to_move = not self.white_to_move

    def undo_move(self):
        if not self._stack:
            return
        (
            self.board,
            self.white_to_move,
            self.castling_rights,
            self.en_passant,
            self.halfmove_clock,
            self.fullmove_number
        ) = self._stack.pop()

    def get_state_key(self):
        """Fast hashable representation of board state for transposition and repetition."""
        return (
            tuple(tuple(r) for r in self.board),
            self.white_to_move,
            (self.castling_rights.get('K', False), self.castling_rights.get('Q', False),
             self.castling_rights.get('k', False), self.castling_rights.get('q', False)),
            self.en_passant
        )

    # --- Game end detection ---
    def is_fifty_move_rule(self):
        return self.halfmove_clock >= 100

    def is_insufficient_material(self):
        pieces = []
        for r in range(8):
            for c in range(8):
                p = self.board[r][c]
                if p != '.' and p.lower() != 'k':
                    pieces.append((p, (r, c)))
        if not pieces:
            return True
        if len(pieces) == 1 and pieces[0][0].lower() in ('n', 'b'):
            return True
        if len(pieces) == 2:
            p1, pos1 = pieces[0]
            p2, pos2 = pieces[1]
            if p1.lower() == 'b' and p2.lower() == 'b':
                if (pos1[0] + pos1[1]) % 2 == (pos2[0] + pos2[1]) % 2:
                    return True
        return False

    def is_game_draw(self):
        return self.is_fifty_move_rule() or self.is_insufficient_material()

    def is_checkmate(self, color):
        return self.is_in_check(color) and len(self.get_legal_moves(color)) == 0

    def is_stalemate(self, color):
        return not self.is_in_check(color) and len(self.get_legal_moves(color)) == 0
