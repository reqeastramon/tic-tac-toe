import cv2 as cv
import numpy as np


class GridDetector:
    """Detects tic-tac-toe grid in screenshots dynamically"""

    def __init__(self):
        self.grid_points = None
        self.grid_width = 0
        self.grid_height = 0

    def detect_grid(self, screenshot):
        """
        Detect the 3x3 tic-tac-toe grid in the screenshot
        Returns a 3x3 array of (x, y) center coordinates for each cell
        """
        # Convert to grayscale for processing
        if screenshot.ndim == 3:
            gray = cv.cvtColor(screenshot, cv.COLOR_BGR2GRAY)
        else:
            gray = screenshot

        # Apply Gaussian blur to reduce noise
        blurred = cv.GaussianBlur(gray, (5, 5), 0)

        # Use adaptive threshold to find lines
        thresh = cv.adaptiveThreshold(
            blurred, 255, cv.ADAPTIVE_THRESH_MEAN_C, cv.THRESH_BINARY, 11, 2
        )

        # Find contours
        contours, _ = cv.findContours(thresh, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)

        # Look for rectangular contours that could be the grid
        potential_grids = []

        for contour in contours:
            # Approximate contour to polygon
            epsilon = 0.02 * cv.arcLength(contour, True)
            approx = cv.approxPolyDP(contour, epsilon, True)

            # Check if it's roughly rectangular (4 corners) and large enough
            if len(approx) == 4:
                area = cv.contourArea(contour)
                # Filter by area - should be significant portion of screen
                if area > (screenshot.shape[0] * screenshot.shape[1]) * 0.1:
                    # Get bounding rectangle
                    x, y, w, h = cv.boundingRect(contour)
                    # Check aspect ratio is roughly square
                    aspect_ratio = float(w) / h
                    if 0.8 <= aspect_ratio <= 1.2:
                        potential_grids.append((x, y, w, h, area))

        if not potential_grids:
            # Fallback: use largest rectangular area in center of screen
            h, w = screenshot.shape[:2]
            grid_size = min(h, w) // 2
            x = w // 2 - grid_size // 2
            y = h // 2 - grid_size // 2
            potential_grids = [(x, y, grid_size, grid_size, grid_size * grid_size)]

        # Select the largest grid
        best_grid = max(potential_grids, key=lambda g: g[4])
        x, y, w, h, _ = best_grid

        # Generate 3x3 grid points
        grid_points = []
        for row in range(3):
            grid_row = []
            for col in range(3):
                # Calculate center of each cell
                cell_x = x + (col + 0.5) * (w / 3)
                cell_y = y + (row + 0.5) * (h / 3)
                grid_row.append({"x": int(cell_x), "y": int(cell_y)})
            grid_points.append(grid_row)

        self.grid_points = grid_points
        self.grid_width = w
        self.grid_height = h

        return grid_points

    def draw_grid(self, screenshot):
        """Draw the detected grid on the screenshot for debugging"""
        if self.grid_points is None:
            return screenshot

        # Draw grid lines
        color = (0, 255, 0)  # Green
        thickness = 2

        # Get grid bounds
        top_left = self.grid_points[0][0]
        bottom_right = self.grid_points[2][2]

        grid_x = top_left["x"] - self.grid_width // 6
        grid_y = top_left["y"] - self.grid_height // 6
        grid_w = self.grid_width
        grid_h = self.grid_height

        # Draw outer rectangle
        cv.rectangle(
            screenshot,
            (grid_x, grid_y),
            (grid_x + grid_w, grid_y + grid_h),
            color,
            thickness,
        )

        # Draw vertical lines
        for i in range(1, 3):
            x = grid_x + i * (grid_w // 3)
            cv.line(screenshot, (x, grid_y), (x, grid_y + grid_h), color, thickness)

        # Draw horizontal lines
        for i in range(1, 3):
            y = grid_y + i * (grid_h // 3)
            cv.line(screenshot, (grid_x, y), (grid_x + grid_w, y), color, thickness)

        # Draw center points
        for row in range(3):
            for col in range(3):
                center = (
                    self.grid_points[row][col]["x"],
                    self.grid_points[row][col]["y"],
                )
                cv.circle(screenshot, center, 5, (255, 0, 0), -1)  # Blue dots

        return screenshot
