# ==========================
# processing/enhancement.py
# ==========================

try:
    import cv2
except Exception as e:
    raise ImportError(
        "OpenCV (cv2) is required to run `processing.enhancement`.\n"
        "Install it into the project virtualenv: "
        "`e:\\AI_Course\\APP_ImageProcessing\\version4\\.venv\\Scripts\\python -m pip install opencv-python`"
    ) from e

import numpy as np

class ImageEnhancer:
    def __init__(self, contrast_factor=1.2):
        self.contrast_factor = contrast_factor
        
    def enhance(self, image):
        
        # Convert to LAB color space for better processing
        lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        
        # Apply CLAHE (Contrast Limited Adaptive Histogram Equalization)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        l = clahe.apply(l)
        
        # Merge channels back
        enhanced_lab = cv2.merge([l, a, b])
        enhanced = cv2.cvtColor(enhanced_lab, cv2.COLOR_LAB2BGR)
        
        # Denoise
        enhanced = self.denoise(enhanced)
        
        # Background smoothing
        enhanced = self.smooth_background(enhanced)
        
        # Sharpen
        enhanced = self.sharpen(enhanced)
        
        return enhanced
    
    def denoise(self, image):
        """
        Remove noise from image using Non-local Means Denoising
        """
        denoised = cv2.fastNlMeansDenoisingColored(image, None, 10, 10, 7, 21)
        return denoised
    
    def smooth_background(self, image):
        """
        Smooth uneven background in scanned documents
        """
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Estimate background using morphological operations
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
        background = cv2.morphologyEx(gray, cv2.MORPH_CLOSE, kernel)
        
        # Create illumination-corrected image
        corrected = cv2.divide(gray, background, scale=255)
        
        # Convert back to BGR
        corrected_bgr = cv2.cvtColor(corrected, cv2.COLOR_GRAY2BGR)
        
        return corrected_bgr
    
    def sharpen(self, image):
        """
        Sharpen image to enhance text clarity
        """
        kernel = np.array([[-1, -1, -1],
                          [-1,  9, -1],
                          [-1, -1, -1]])
        sharpened = cv2.filter2D(image, -1, kernel)
        return sharpened