import os
import pygame
from game_board import Board, Move
from ai_player import AIPlayer

# Dimensions
ROWS, COLS = 8, 8
SQUARE_SIZE = 64
BOARD_SIZE = ROWS * SQUARE_SIZE   # 512x512
STATUS_HEIGHT = 60
WIDTH = BOARD_SIZE               # 512
HEIGHT = BOARD_SIZE + STATUS_HEIGHT  # 572
FPS = 60

# Chess.com Classic Green & Light Cream Colors
COLOR_LIGHT = (238, 238, 210)        # #EEEED2
COLOR_DARK = (118, 150, 86)          # #769656
COLOR_SELECTED = (186, 202, 68)      # #BACA44
COLOR_LAST_MOVE = (247, 247, 105, 120)  # Soft translucent yellow
COLOR_CHECK = (235, 97, 80, 180)     # Translucent red for king in check

# Status Area Colors
STATUS_BG = (38, 36, 33)             # #262421 Chess.com dark panel
STATUS_TEXT = (240, 240, 240)
STATUS_MUTED = (160, 160, 160)
COLOR_ACCENT = (129, 182, 76)

IMAGES = {}
PIECES = ['p', 'r', 'n', 'b', 'q', 'k']
COLORS = ['w', 'b']

def create_missing_image(color, piece):
    """Fallback generator for piece images."""
    img = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
    bg_color = (220, 220, 220) if color == 'w' else (60, 60, 60)
    text_color = (10, 10, 10) if color == 'w' else (245, 245, 245)
    pygame.draw.circle(img, bg_color, (SQUARE_SIZE // 2, SQUARE_SIZE // 2), SQUARE_SIZE // 2 - 4)
    pygame.draw.circle(img, (100, 100, 100), (SQUARE_SIZE // 2, SQUARE_SIZE // 2), SQUARE_SIZE // 2 - 4, 2)
    font = pygame.font.SysFont('Segoe UI', 32, bold=True)
    text = font.render(piece.upper(), True, text_color)
    img.blit(text, (SQUARE_SIZE // 2 - text.get_width() // 2,
                    SQUARE_SIZE // 2 - text.get_height() // 2))
    if not os.path.exists("images"):
        os.makedirs("images")
    pygame.image.save(img, f"images/{color}{piece}.png")
    return img

def load_images():
    for color in COLORS:
        for piece in PIECES:
            name = f"{color}{piece}"
            path = f"images/{name}.png"
            try:
                img = pygame.image.load(path).convert_alpha()
                IMAGES[name] = pygame.transform.smoothscale(img, (SQUARE_SIZE, SQUARE_SIZE))
            except (FileNotFoundError, pygame.error):
                print(f"Missing image file: {path}, creating a fallback")
                IMAGES[name] = create_missing_image(color, piece)

class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Chess Engine - Optimized (Chess.com Theme)")
        self.win = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        
        load_images()
        
        self.font_main = pygame.font.SysFont('Segoe UI', 17, bold=True)
        self.font_sub = pygame.font.SysFont('Segoe UI', 13)
        self.font_coords = pygame.font.SysFont('Segoe UI', 11, bold=True)
        
        self.reset_game()

    def reset_game(self):
        self.board = Board()
        self.ai = AIPlayer(depth=4)
        self.selected = None
        self.valid_moves = []
        self.last_move = None
        self.status_message = "White's Turn"
        self.ai_thinking = False

    def draw_board(self):
        # Draw squares
        for r in range(ROWS):
            for c in range(COLS):
                color = COLOR_LIGHT if (r + c) % 2 == 0 else COLOR_DARK
                pygame.draw.rect(
                    self.win, 
                    color, 
                    (c * SQUARE_SIZE, r * SQUARE_SIZE, SQUARE_SIZE, SQUARE_SIZE)
                )

        # Highlight last move (from & to)
        if self.last_move:
            fr, to = self.last_move
            highlight_surface = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
            highlight_surface.fill(COLOR_LAST_MOVE)
            self.win.blit(highlight_surface, (fr[1] * SQUARE_SIZE, fr[0] * SQUARE_SIZE))
            self.win.blit(highlight_surface, (to[1] * SQUARE_SIZE, to[0] * SQUARE_SIZE))

        # Highlight king in check
        check_color = 'w' if self.board.white_to_move else 'b'
        if self.board.is_in_check(check_color):
            king_sq = self.board.find_king(check_color)
            if king_sq:
                r, c = king_sq
                check_surface = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
                check_surface.fill(COLOR_CHECK)
                self.win.blit(check_surface, (c * SQUARE_SIZE, r * SQUARE_SIZE))

        # Highlight selected square
        if self.selected:
            r, c = self.selected
            selected_surface = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
            selected_surface.fill((186, 202, 68, 160))
            self.win.blit(selected_surface, (c * SQUARE_SIZE, r * SQUARE_SIZE))

        # Coordinates on board (a-h and 1-8)
        for c in range(COLS):
            file_char = chr(97 + c)
            coord_color = COLOR_DARK if (7 + c) % 2 == 0 else COLOR_LIGHT
            text = self.font_coords.render(file_char, True, coord_color)
            self.win.blit(text, (c * SQUARE_SIZE + SQUARE_SIZE - 12, 7 * SQUARE_SIZE + SQUARE_SIZE - 15))

        for r in range(ROWS):
            rank_char = str(8 - r)
            coord_color = COLOR_DARK if (r + 0) % 2 == 0 else COLOR_LIGHT
            text = self.font_coords.render(rank_char, True, coord_color)
            self.win.blit(text, (3, r * SQUARE_SIZE + 3))

    def draw_move_hints(self):
        """Draw dots for quiet moves and circular rings for captures."""
        if not self.selected:
            return

        hint_surface = pygame.Surface((WIDTH, BOARD_SIZE), pygame.SRCALPHA)
        dot_color = (0, 0, 0, 50)
        ring_color = (0, 0, 0, 50)

        for m in self.valid_moves:
            r, c = m.to
            center_x = c * SQUARE_SIZE + SQUARE_SIZE // 2
            center_y = r * SQUARE_SIZE + SQUARE_SIZE // 2

            target_piece = self.board.board[r][c]
            is_capture = (target_piece != '.' and target_piece != self.board.board[m.fr[0]][m.fr[1]]) or m.is_en_passant

            if is_capture:
                # Capture ring
                pygame.draw.circle(hint_surface, ring_color, (center_x, center_y), SQUARE_SIZE // 2 - 3, 5)
            else:
                # Normal move dot
                pygame.draw.circle(hint_surface, dot_color, (center_x, center_y), SQUARE_SIZE // 6)

        self.win.blit(hint_surface, (0, 0))

    def draw_pieces(self):
        for r in range(ROWS):
            for c in range(COLS):
                piece = self.board.board[r][c]
                if piece != '.':
                    key = ('w' if piece.isupper() else 'b') + piece.lower()
                    if key in IMAGES:
                        self.win.blit(IMAGES[key], (c * SQUARE_SIZE, r * SQUARE_SIZE))

    def draw_status(self):
        # Draw status bar
        pygame.draw.rect(self.win, STATUS_BG, (0, BOARD_SIZE, WIDTH, STATUS_HEIGHT))
        pygame.draw.line(self.win, (60, 58, 54), (0, BOARD_SIZE), (WIDTH, BOARD_SIZE), 1)

        # Status logic
        active_color = 'w' if self.board.white_to_move else 'b'
        game_over = False

        if self.board.is_checkmate(active_color):
            status = "Checkmate! " + ("Black wins!" if self.board.white_to_move else "White wins!")
            status_color = (235, 97, 80)
            game_over = True
        elif self.board.is_stalemate(active_color):
            status = "Stalemate - Game is a Draw!"
            status_color = (220, 180, 50)
            game_over = True
        elif self.board.is_game_draw():
            status = "Draw by Rule!"
            status_color = (220, 180, 50)
            game_over = True
        elif self.board.is_in_check(active_color):
            status = ("White" if self.board.white_to_move else "Black") + " is in Check!"
            status_color = (235, 97, 80)
        elif self.ai_thinking:
            status = "AI is thinking (depth 4)..."
            status_color = (247, 247, 105)
        else:
            status = "White to Move (Player)" if self.board.white_to_move else "Black to Move (AI)"
            status_color = STATUS_TEXT

        # Render main status text
        text_main = self.font_main.render(status, True, status_color)
        self.win.blit(text_main, (16, BOARD_SIZE + 10))

        # Subtitle info / key shortcut
        info_str = "Press 'R' to Restart | Click piece to move" if not game_over else "Game Over - Press 'R' to Play Again"
        text_sub = self.font_sub.render(info_str, True, STATUS_MUTED)
        self.win.blit(text_sub, (16, BOARD_SIZE + 34))

        # Turn indicator badge on right
        badge_color = (245, 245, 245) if self.board.white_to_move else (30, 30, 30)
        pygame.draw.circle(self.win, (120, 120, 120), (WIDTH - 28, BOARD_SIZE + 30), 12)
        pygame.draw.circle(self.win, badge_color, (WIDTH - 28, BOARD_SIZE + 30), 10)

    def render(self):
        self.draw_board()
        self.draw_move_hints()
        self.draw_pieces()
        self.draw_status()
        pygame.display.flip()

    def handle_ai_turn(self):
        self.ai_thinking = True
        self.render()
        pygame.event.pump()

        ai_move = self.ai.get_best_move(self.board)
        if ai_move:
            self.board.push_move(ai_move)
            self.last_move = (ai_move.fr, ai_move.to)

        self.selected = None
        self.valid_moves = []
        self.ai_thinking = False

    def main_loop(self):
        run = True
        while run:
            self.clock.tick(FPS)
            self.render()

            # If it's AI's turn and game isn't over
            if not self.board.white_to_move:
                active_color = 'b'
                if not (self.board.is_checkmate(active_color) or 
                        self.board.is_stalemate(active_color) or 
                        self.board.is_game_draw()):
                    self.handle_ai_turn()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    run = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_r:
                        self.reset_game()
                elif event.type == pygame.MOUSEBUTTONDOWN and self.board.white_to_move:
                    x, y = pygame.mouse.get_pos()
                    if y < BOARD_SIZE:
                        r, c = y // SQUARE_SIZE, x // SQUARE_SIZE
                        if self.selected:
                            # Check if clicked square is a valid destination
                            target_move = None
                            for m in self.valid_moves:
                                if m.to == (r, c):
                                    # Prefer Queen promotion if available
                                    if m.promotion:
                                        if m.promotion.upper() == 'Q':
                                            target_move = m
                                            break
                                    else:
                                        target_move = m
                                        break

                            if target_move:
                                self.board.push_move(target_move)
                                self.last_move = (target_move.fr, target_move.to)
                                self.selected = None
                                self.valid_moves = []
                            else:
                                # Clicked another piece of White
                                piece = self.board.board[r][c]
                                if piece != '.' and piece.isupper():
                                    self.selected = (r, c)
                                    self.valid_moves = self.board.get_legal_moves_for_square(r, c)
                                else:
                                    self.selected = None
                                    self.valid_moves = []
                        else:
                            # Select piece
                            piece = self.board.board[r][c]
                            if piece != '.' and piece.isupper():
                                self.selected = (r, c)
                                self.valid_moves = self.board.get_legal_moves_for_square(r, c)

        pygame.quit()

if __name__ == "__main__":
    game = Game()
    game.main_loop()
