import cv2 as cv
import json
import math
import pyautogui
import time
import random
from grid_detector import GridDetector


class Robot:
    def __init__(self, screenshot, window_capture=None, cross_points=None, circle_points=None):
        self.screenshot = screenshot
        self.window_capture = window_capture
        self.show_squares = True
        self.next_blue_index = 0
        self.grid_detector = GridDetector()
        self.last_move_time = 0
        self.move_cooldown = 5.0  # Seconds between moves

        # Detect the grid dynamically
        self.all_squares_grid = self.grid_detector.detect_grid(screenshot)

        # Use detected points from main.py
        self.cross_points = cross_points if cross_points is not None else []
        self.circle_points = circle_points if circle_points is not None else []

        # Safety settings for pyautogui
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0.1

    def toggle_squares(self):
        self.show_squares = not self.show_squares

    def get_window_offset(self):
        """Get the window offset for accurate clicking"""
        if self.window_capture and hasattr(self.window_capture, "window_rect"):
            return (
                self.window_capture.window_rect[0],
                self.window_capture.window_rect[1],
            )
        return 0, 0

    def should_make_move(self):
        """Check if enough time has passed since last move"""
        current_time = time.time()
        return (current_time - self.last_move_time) > self.move_cooldown

    def make_move(self, x, y, move_type="strategic"):
        """Perform the actual click with window offset"""
        if not self.should_make_move():
            return False

        win_x, win_y = self.get_window_offset()
        screen_x = win_x + x
        screen_y = win_y + y

        print(f"Making {move_type} move:")
        print(f"  Relative position: ({x}, {y})")
        print(f"  Window offset: ({win_x}, {win_y})")
        print(f"  Screen coordinates: ({screen_x}, {screen_y})")

        # Validate coordinates are reasonable
        if screen_x < -3000 or screen_x > 5000 or screen_y < -1000 or screen_y > 3000:
            print(f"  WARNING: Screen coordinates seem invalid!")
            return False

        try:
            # Move mouse to position first
            pyautogui.moveTo(screen_x, screen_y, duration=0.2)
            time.sleep(0.2)

            # Try multiple click methods for reliability
            pyautogui.click(screen_x, screen_y, button="left")
            time.sleep(0.1)
            pyautogui.leftClick(screen_x, screen_y)  # Alternative click method
            time.sleep(0.1)
            
            print(f"  Click successful!")

            # Update last move time
            self.last_move_time = time.time()
            return True

        except Exception as e:
            print(f"  Error making move: {e}")
            return False

    def draw_squares(self):
        # Re-detect grid periodically to handle window resizing
        self.all_squares_grid = self.grid_detector.detect_grid(self.screenshot)

        # Draw the detected grid for visualization
        self.screenshot = self.grid_detector.draw_grid(self.screenshot)

        cross_points = self.cross_points
        circle_points = self.circle_points

        def is_near(point, center, tolerance=25):
            return math.hypot(point[0] - center[0], point[1] - center[1]) <= tolerance

        squares = self.all_squares_grid

        # Build board state: 0=empty, 1=X, 2=O
        board = [[0 for _ in range(3)] for _ in range(3)]
        for r in range(3):
            for c in range(3):
                center = (squares[r][c]["x"], squares[r][c]["y"])
                if any(is_near((pt["x"], pt["y"]), center) for pt in cross_points):
                    board[r][c] = 1  # X
                elif any(is_near((pt["x"], pt["y"]), center) for pt in circle_points):
                    board[r][c] = 2  # O

        # Debug: Print board state
        print("Current board state:")
        for r in range(3):
            row_str = ""
            for c in range(3):
                if board[r][c] == 1:
                    row_str += "X "
                elif board[r][c] == 2:
                    row_str += "O "
                else:
                    row_str += ". "
            print(f"  {row_str}")
        
        print(f"Detected {len(cross_points)} X's at: {[(pt['x'], pt['y']) for pt in cross_points]}")
        print(f"Detected {len(circle_points)} O's at: {[(pt['x'], pt['y']) for pt in circle_points]}")

        # Game strategy implementation
        move_made = self.make_strategic_move(board, squares)

        # Visual feedback for board state
        self.draw_board_state(squares, board)

        return move_made

    def make_strategic_move(self, board, squares):
        """Implement tic-tac-toe strategy and make moves"""

        # Find empty squares
        empty_squares = []
        for r in range(3):
            for c in range(3):
                if board[r][c] == 0:
                    empty_squares.append((r, c))

        if not empty_squares:
            print("No empty squares available!")
            return False  # Board is full

        print(f"Empty squares available: {empty_squares}")

        # Strategy priority:
        # 1. Win if possible (complete our line)
        # 2. Block opponent from winning
        # 3. Take center if available
        # 4. Take corners
        # 5. Take edges

        # Check for winning move (assuming we are O - circles)
        for r, c in empty_squares:
            board[r][c] = 2  # Try placing O
            if self.check_winner(board) == 2:
                board[r][c] = 0  # Reset
                x, y = squares[r][c]["x"], squares[r][c]["y"]
                print(f"Found winning move at ({r}, {c})")
                return self.make_move(x, y, "winning")
            board[r][c] = 0  # Reset

        # Check for blocking move (prevent X from winning)
        for r, c in empty_squares:
            board[r][c] = 1  # Try placing X
            if self.check_winner(board) == 1:
                board[r][c] = 0  # Reset
                x, y = squares[r][c]["x"], squares[r][c]["y"]
                print(f"Found blocking move at ({r}, {c})")
                return self.make_move(x, y, "blocking")
            board[r][c] = 0  # Reset

        # Take center if available
        if (1, 1) in empty_squares:
            x, y = squares[1][1]["x"], squares[1][1]["y"]
            print(f"Taking center at (1, 1)")
            return self.make_move(x, y, "center")

        # Take corners
        corners = [(0, 0), (0, 2), (2, 0), (2, 2)]
        available_corners = [pos for pos in corners if pos in empty_squares]
        if available_corners:
            r, c = random.choice(available_corners)
            x, y = squares[r][c]["x"], squares[r][c]["y"]
            print(f"Taking corner at ({r}, {c})")
            return self.make_move(x, y, "corner")

        # Take any remaining edge
        if empty_squares:
            r, c = random.choice(empty_squares)
            x, y = squares[r][c]["x"], squares[r][c]["y"]
            print(f"Taking edge at ({r}, {c})")
            return self.make_move(x, y, "edge")

        return False

    def check_winner(self, board):
        """Check if there's a winner on the board"""
        # Check rows
        for row in board:
            if row[0] == row[1] == row[2] != 0:
                return row[0]

        # Check columns
        for col in range(3):
            if board[0][col] == board[1][col] == board[2][col] != 0:
                return board[0][col]

        # Check diagonals
        if board[0][0] == board[1][1] == board[2][2] != 0:
            return board[0][0]
        if board[0][2] == board[1][1] == board[2][0] != 0:
            return board[0][2]

        return 0  # No winner

    def draw_board_state(self, squares, board):
        """Draw visual indicators for the current board state"""
        if not self.show_squares:
            return

        for r in range(3):
            for c in range(3):
                square = squares[r][c]
                center = (square["x"], square["y"])

                # Draw different colors based on cell state
                if board[r][c] == 1:  # X
                    color = (0, 255, 0)  # Green
                    size = 20
                elif board[r][c] == 2:  # O
                    color = (0, 0, 255)  # Red
                    size = 20
                else:  # Empty
                    color = (255, 255, 0)  # Yellow
                    size = 15

                # Draw filled circle for occupied squares, outline for empty
                if board[r][c] != 0:
                    cv.circle(self.screenshot, center, size, color, -1)
                else:
                    cv.circle(self.screenshot, center, size, color, 2)
