import cv2 as cv
import numpy as np
import os
import time
from windowcapture import WindowCapture
from grid_detector import GridDetector
import json
from bot import Robot
import glob

# Ensure the script runs from its own directory
os.chdir(os.path.dirname(os.path.abspath(__file__)))


def find_pieces_in_grid(screenshot, grid_points):
    """Find X and O pieces only within the detected grid cells"""
    cross_points = []
    circle_points = []

    # Convert to HSV for better color detection
    hsv = cv.cvtColor(screenshot, cv.COLOR_BGR2HSV)

    # Search each grid cell for pieces
    for row in range(3):
        for col in range(3):
            cell_center = grid_points[row][col]
            cell_x, cell_y = cell_center["x"], cell_center["y"]

            # Define search area around each cell (50x50 pixels)
            search_size = 50
            x1 = max(0, cell_x - search_size)
            y1 = max(0, cell_y - search_size)
            x2 = min(screenshot.shape[1], cell_x + search_size)
            y2 = min(screenshot.shape[0], cell_y + search_size)

            # Extract the cell region
            cell_region = screenshot[y1:y2, x1:x2]
            cell_hsv = hsv[y1:y2, x1:x2]

            if cell_region.size == 0:
                continue

            # Look for X (purple/blue) in this cell
            x_lower = np.array([110, 50, 100])
            x_upper = np.array([150, 255, 255])
            x_mask = cv.inRange(cell_hsv, x_lower, x_upper)
            x_pixels = cv.countNonZero(x_mask)

            # Look for O (red/pink) in this cell
            o_lower1 = np.array([0, 100, 100])
            o_upper1 = np.array([20, 255, 255])
            o_lower2 = np.array([160, 100, 100])
            o_upper2 = np.array([180, 255, 255])
            o_mask1 = cv.inRange(cell_hsv, o_lower1, o_upper1)
            o_mask2 = cv.inRange(cell_hsv, o_lower2, o_upper2)
            o_mask = cv.bitwise_or(o_mask1, o_mask2)
            o_pixels = cv.countNonZero(o_mask)

            # Threshold for detection (adjust as needed)
            threshold = 20

            if x_pixels > threshold:
                cross_points.append({"x": cell_x, "y": cell_y})
                # Draw debug marker
                cv.circle(screenshot, (cell_x, cell_y), 8, (0, 255, 0), -1)
                cv.putText(
                    screenshot,
                    "X",
                    (cell_x - 10, cell_y - 15),
                    cv.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 255, 0),
                    2,
                )

            elif o_pixels > threshold:
                circle_points.append({"x": cell_x, "y": cell_y})
                # Draw debug marker
                cv.circle(screenshot, (cell_x, cell_y), 8, (0, 0, 255), -1)
                cv.putText(
                    screenshot,
                    "O",
                    (cell_x - 10, cell_y + 25),
                    cv.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 0, 255),
                    2,
                )

    return cross_points, circle_points


# Create 'videos' folder if it doesn't exist
output_dir = "videos"
os.makedirs(output_dir, exist_ok=True)

# Try to find the tic-tac-toe window
window_names = [
    "ultimate tic-tac-toe",
    "Ultimate Tic-Tac-Toe",
    "tic-tac-toe",
    "Tic-Tac-Toe",
]
wincap = None

for window_name in window_names:
    try:
        wincap = WindowCapture(window_name)
        print(f"Found window: {window_name}")
        break
    except Exception as e:
        continue

if wincap is None:
    print("Could not find tic-tac-toe window. Please make sure the game is running.")
    exit(1)

# Initialize grid detector
grid_detector = GridDetector()

screenshot = wincap.get_screenshot()
height, width, _ = screenshot.shape
fourcc = cv.VideoWriter.fourcc(*"mp4v")


# Find the next available output filename
def get_next_output_filename():
    existing = glob.glob(os.path.join(output_dir, "output*.mp4"))
    nums = [
        int(os.path.splitext(os.path.basename(f))[0][6:])
        for f in existing
        if os.path.splitext(os.path.basename(f))[0][6:].isdigit()
    ]
    next_num = max(nums) + 1 if nums else 1
    return os.path.join(output_dir, f"output{next_num}.mp4")


output_filename = get_next_output_filename()
video_writer = cv.VideoWriter(output_filename, fourcc, 7.0, (width, height))

print("Starting GRID-FOCUSED tic-tac-toe bot...")
print("Press 'q' or ESC to quit")
print("Only detecting pieces within grid cells")

loop_time = time.time()
frame_count = 0

# Initialize Robot once, keep it persistent
robot = Robot(screenshot.copy(), wincap, [], [])

try:
    while True:
        # Capture screenshot
        screenshot = wincap.get_screenshot()
        if screenshot.shape[2] == 4:
            screenshot = cv.cvtColor(screenshot, cv.COLOR_BGRA2BGR)

        # Detect grid
        grid_points = grid_detector.detect_grid(screenshot)

        # Find pieces only within the grid
        cross_points, circle_points = find_pieces_in_grid(screenshot, grid_points)

        # Save detected points to JSON (optional, for debugging)
        data = {"x": cross_points, "o": circle_points}
        with open("tic_tac_toe_points.json", "w") as f:
            json.dump(data, f, indent=2)

        # Update robot's screenshot and detected points
        robot.screenshot = screenshot.copy()
        robot.cross_points = cross_points
        robot.circle_points = circle_points
        robot.window_capture = wincap

        # Only try to make a move if cooldown has passed
        if robot.should_make_move():
            move_made = robot.draw_squares()
            if move_made:
                print(f"Move made! Waiting 5 seconds before next move...")
        else:
            # Still update visual display but don't attempt moves
            robot.all_squares_grid = robot.grid_detector.detect_grid(robot.screenshot)
            robot.screenshot = robot.grid_detector.draw_grid(robot.screenshot)
            
            # Show board state without making moves
            squares = robot.all_squares_grid
            board = [[0 for _ in range(3)] for _ in range(3)]
            for r in range(3):
                for c in range(3):
                    center = (squares[r][c]["x"], squares[r][c]["y"])
                    if any(((pt["x"] - center[0])**2 + (pt["y"] - center[1])**2)**0.5 <= 25 for pt in cross_points):
                        board[r][c] = 1  # X
                    elif any(((pt["x"] - center[0])**2 + (pt["y"] - center[1])**2)**0.5 <= 25 for pt in circle_points):
                        board[r][c] = 2  # O
            robot.draw_board_state(squares, board)

        # Display grid and detections
        robot.screenshot = grid_detector.draw_grid(robot.screenshot)

        frame_count += 1

        # Record video and display
        video_writer.write(robot.screenshot)
        cv.imshow("Grid-Focused Tic Tac Toe Bot", robot.screenshot)

        # Check for exit condition
        key = cv.waitKey(1) & 0xFF
        if key in [ord("q"), 27]:  # 'q' or ESC
            break

except Exception as e:
    print(f"Error in main loop: {e}")

print("Cleaning up...")
video_writer.release()
cv.destroyAllWindows()
print(f"Video saved as: {output_filename}")
