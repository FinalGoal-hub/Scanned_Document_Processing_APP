# ==========================
# processing/auto_crop.py
# ==========================

try:
    import cv2
except Exception as e:
    raise ImportError(
        "OpenCV (cv2) is required to run `processing.auto_crop`.\n"
        "Install it into the project virtualenv: "
        "`e:\\AI_Course\\APP_ImageProcessing\\version4\\.venv\\Scripts\\python -m pip install opencv-python`"
    ) from e

import numpy as np

class AutoCropper:
    def __init__(self, margin=10):
        self.margin = margin
        
    def crop(self, image):
        """
        Automatically crop image to page boundaries
        Args:
            image: Input image (numpy array)
        Returns:
            Cropped image
        """
        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Apply Gaussian blur to reduce noise
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        
        # Edge detection using Canny
        edges = cv2.Canny(blurred, 50, 150)
        
        # Find contours
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        if not contours:
            return image
        
        # Find the largest contour (assumed to be the document)
        largest_contour = max(contours, key=cv2.contourArea)
        
        # Get bounding rectangle
        x, y, w, h = cv2.boundingRect(largest_contour)
        
        # Apply margin
        x = max(0, x - self.margin)
        y = max(0, y - self.margin)
        w = min(image.shape[1] - x, w + 2 * self.margin)
        h = min(image.shape[0] - y, h + 2 * self.margin)
        
        # Crop the image
        cropped = image[y:y+h, x:x+w]
        
        return cropped