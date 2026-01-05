"""Configuration settings for the image processor"""

class Config:
    # Default processing settings
    AUTO_CROP = True
    AUTO_DESKEW = True
    ENHANCE_IMAGE = True
    
    # Image quality settings
    JPEG_QUALITY = 95
    TIFF_COMPRESSION = 'lzw'
    
    # Processing parameters
    CROP_MARGIN = 10  # pixels
    DESKEW_THRESHOLD = 0.5  # degrees
    CONTRAST_FACTOR = 1.2
    BRIGHTNESS_FACTOR = 1.0
    
    # Supported formats
    INPUT_FORMATS = ['.jpg', '.jpeg', '.png', '.tiff', '.tif', '.bmp']
    OUTPUT_FORMATS = ['JPEG', 'TIFF']
    
    # Default output format
    DEFAULT_OUTPUT_FORMAT = 'JPEG'