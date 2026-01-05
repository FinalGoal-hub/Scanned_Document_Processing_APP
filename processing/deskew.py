# ==========================
# processing/deskew.py
# ==========================
"""
Advanced deskew module with 3D perspective correction
Handles rotation detection (90°, 180°, 270°) and skew correction
"""
try:
    import cv2
except Exception as e:
    raise ImportError(
        "OpenCV (cv2) is required to run `processing.deskew`.\n"
        "Install it into the project virtualenv: "
        "`e:\\AI_Course\\APP_ImageProcessing\\version4\\.venv\\Scripts\\python -m pip install opencv-python`"
    ) from e

import numpy as np
from scipy.ndimage import rotate as scipy_rotate
from deskew import determine_skew
from skimage.color import rgb2gray
import pytesseract
import re
from PIL import Image
import numpy as np
import os

tesseract_cmd = os.path.join(os.getcwd(), 'tesseract', 'tesseract.exe')
pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

class Deskewer:
    def __init__(self, threshold=0.5):
        self.threshold = threshold
        
    def deskew(self, image):
        """
        Complete deskew pipeline:
        1. Detect and correct major rotations (90°, 180°, 270°)
        2. Apply 3D perspective correction
        3. Fine-tune with small angle correction
        """
        print("Starting deskew process...")
        
        # Step 1: Major rotation correction
        #image = self.correct_orientation(image)
        
        # Step 2: 3D perspective correction (if document has perspective distortion)
        image = self.correct_perspective_3d(image)
        
        # Step 3: Fine skew angle correction
        
        angle = self.detect_skew(image)
        
        if abs(angle) >= self.threshold:
            image = self.rotate_image(image, angle)
        
        image = self.rotate_right_image(image)
        
        return image
    
    def correct_perspective_3d(self, image):
        """
        Apply 3D perspective correction
        Detects if document has perspective distortion and corrects it
        """
        print("Checking for 3D perspective distortion...")
        
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        
        # Edge detection
        edges = cv2.Canny(blurred, 50, 150)
        
        # Dilate edges to connect nearby lines
        kernel = np.ones((5, 5), np.uint8)
        dilated = cv2.dilate(edges, kernel, iterations=2)
        
        # Find contours
        contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, 
                                       cv2.CHAIN_APPROX_SIMPLE)
        
        if not contours:
            print("  No contours found for perspective correction")
            return image
        
        # Get largest contour
        largest = max(contours, key=cv2.contourArea)
        
        # Approximate to quadrilateral
        epsilon = 0.02 * cv2.arcLength(largest, True)
        approx = cv2.approxPolyDP(largest, epsilon, True)
        
        # Check if we have 4 corners
        if len(approx) == 4:
            print("  Found 4 corners - applying perspective transform")
            
            # Order points
            pts = approx.reshape(4, 2).astype(np.float32)
            rect = self.order_points(pts)
            
            # Check if perspective correction is needed
            if self.needs_perspective_correction(rect):
                corrected = self.apply_perspective_transform(image, rect)
                print("  ✓ Applied 3D perspective correction")
                return corrected
            else:
                print("  Document appears flat - no correction needed")
        else:
            print(f"  Found {len(approx)} corners (need 4) - skipping perspective")
        
        return image
    
    def needs_perspective_correction(self, rect):
        """Check if the rectangle has significant perspective distortion"""
        (tl, tr, br, bl) = rect
        
        # Calculate side lengths
        top_width = np.linalg.norm(tr - tl)
        bottom_width = np.linalg.norm(br - bl)
        left_height = np.linalg.norm(bl - tl)
        right_height = np.linalg.norm(br - tr)
        
        # Check width difference
        width_ratio = min(top_width, bottom_width) / max(top_width, bottom_width)
        
        # Check height difference
        height_ratio = min(left_height, right_height) / max(left_height, right_height)
        
        # If ratios are too different, we need correction
        threshold = 0.85  # 15% difference triggers correction
        
        return width_ratio < threshold or height_ratio < threshold
    
    def apply_perspective_transform(self, image, rect):
        """Apply perspective transformation using 4 corner points"""
        (tl, tr, br, bl) = rect
        
        # Calculate output dimensions
        widthA = np.linalg.norm(br - bl)
        widthB = np.linalg.norm(tr - tl)
        maxWidth = max(int(widthA), int(widthB))
        
        heightA = np.linalg.norm(tr - br)
        heightB = np.linalg.norm(tl - bl)
        maxHeight = max(int(heightA), int(heightB))
        
        # Destination points
        dst = np.array([
            [0, 0],
            [maxWidth - 1, 0],
            [maxWidth - 1, maxHeight - 1],
            [0, maxHeight - 1]], dtype=np.float32)
        
        # Get perspective transform matrix
        M = cv2.getPerspectiveTransform(rect, dst)
        
        # Apply transform
        warped = cv2.warpPerspective(image, M, (maxWidth, maxHeight),
                                     borderMode=cv2.BORDER_CONSTANT,
                                     borderValue=(255, 255, 255))
        
        return warped
    
    def order_points(self, pts):
        """Order points: top-left, top-right, bottom-right, bottom-left"""
        rect = np.zeros((4, 2), dtype=np.float32)
        
        # Sum: top-left has smallest, bottom-right has largest
        s = pts.sum(axis=1)
        rect[0] = pts[np.argmin(s)]
        rect[2] = pts[np.argmax(s)]
        
        # Difference: top-right has smallest, bottom-left has largest
        diff = np.diff(pts, axis=1)
        rect[1] = pts[np.argmin(diff)]
        rect[3] = pts[np.argmax(diff)]
        
        return rect
    
    def detect_skew(self, image):
        """
        Detect the skew angle of the document
        Returns angle in degrees
        """
        grayscale = rgb2gray(image)
        angle = determine_skew(grayscale)
        
        return angle
    
    def rotate_image(self, image, angle):
        """Rotate image by specified angle with proper boundary handling"""
        (h, w) = image.shape[:2]
        center = (w / 2, h / 2)
        
        # Get rotation matrix
        M = cv2.getRotationMatrix2D(center, angle, 1.0)
        
        # Calculate new bounding dimensions
        cos = np.abs(M[0, 0])
        sin = np.abs(M[0, 1])
        
        new_w = int((h * sin) + (w * cos))
        new_h = int((h * cos) + (w * sin))
        
        # Adjust the rotation matrix
        M[0, 2] += (new_w / 2) - center[0]
        M[1, 2] += (new_h / 2) - center[1]
        
        # Perform rotation
        rotated = cv2.warpAffine(image, M, (new_w, new_h),
                                flags=cv2.INTER_CUBIC,
                                borderMode=cv2.BORDER_CONSTANT,
                                borderValue=(255, 255, 255))
        
        return rotated
    def rotate_right_image(self, image):
        """Rotate image 90 degrees clockwise"""
        pil_image = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
        osd = pytesseract.image_to_osd(pil_image)
        angle = int(re.search('Rotate: (\d+)', osd).group(1))
        rotated_img = pil_image.rotate(-angle, expand=True)
        rotated_img = cv2.cvtColor(np.array(rotated_img), cv2.COLOR_RGB2BGR)
        
        return rotated_img
