# ==========================
# processing/image_processor.py
# ==========================
"""
Main image processor coordinating all operations
"""
try:
    import cv2
except Exception as e:
    raise ImportError(
        "OpenCV (cv2) is required to run `processing.image_processor`.\n"
        "Install it into the project virtualenv: "
        "`e:\\AI_Course\\APP_ImageProcessing\\version4\\.venv\\Scripts\\python -m pip install opencv-python`"
    ) from e

from processing.auto_crop import AutoCropper
from processing.deskew import Deskewer
from processing.enhancement import ImageEnhancer

class ImageProcessor:
    def __init__(self, settings):
        self.settings = settings
        self.cropper = AutoCropper(settings.get('crop_margin', 10))
        self.deskewer = Deskewer(settings.get('deskew_threshold', 0.5))
        self.enhancer = ImageEnhancer(settings.get('contrast', 1.2))
        
    def process_image(self, input_path, output_path):
        """Process single image through complete pipeline"""
        print(f"\n{'='*60}")
        print(f"Processing: {input_path}")
        print(f"{'='*60}")
        
        # Read image
        image = cv2.imread(input_path)
        if image is None:
            raise ValueError(f"Could not read image: {input_path}")
        
        print(f"Original size: {image.shape[1]}x{image.shape[0]}")
        
        # Deskew (includes rotation and 3D perspective correction)
        if self.settings.get('deskew', True):
            print("\n--- Deskew Phase ---")
            image = self.deskewer.deskew(image)
            print(f"After deskew size: {image.shape[1]}x{image.shape[0]}")
        
        # Auto-crop
        if self.settings.get('auto_crop', True):
            print("\n--- Crop Phase ---")
            image = self.cropper.crop(image)
            print(f"After crop size: {image.shape[1]}x{image.shape[0]}")
        
        # Enhancement
        if self.settings.get('enhance', True):
            print("\n--- Enhancement Phase ---")
           # mode = self.settings.get('enhance_mode', 'standard')
            image = self.enhancer.enhance(image)
        
        # Save
        self.save_image(image, output_path)
        print(f"\n✓ Saved to: {output_path}")
        print(f"{'='*60}\n")
        
    def save_image(self, image, output_path):
        """Save with format-specific settings"""
        if self.settings['output_format'] == 'JPEG':
            quality = self.settings.get('jpeg_quality', 95)
            cv2.imwrite(output_path, image, [cv2.IMWRITE_JPEG_QUALITY, quality])
        else:  # TIFF
            cv2.imwrite(output_path, image)