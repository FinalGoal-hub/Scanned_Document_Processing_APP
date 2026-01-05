# ==========================
# utils/file_handler.py
# ==========================
"""
File handling utilities for batch processing
"""
import os
import shutil
from pathlib import Path

class FileHandler:
    SUPPORTED_FORMATS = ['.jpg', '.jpeg', '.png', '.tiff', '.tif', '.bmp']
    
    @staticmethod
    def get_image_files(directory, recursive=True):
        """
        Get all image files from directory
        Args:
            directory: Root directory path
            recursive: Whether to search subdirectories
        Returns:
            List of image file paths
        """
        image_files = []
        
        if recursive:
            for root, dirs, files in os.walk(directory):
                for file in files:
                    if FileHandler.is_image_file(file):
                        image_files.append(os.path.join(root, file))
        else:
            for file in os.listdir(directory):
                if FileHandler.is_image_file(file):
                    image_files.append(os.path.join(directory, file))
        
        return image_files
    
    @staticmethod
    def is_image_file(filename):
        """Check if file is a supported image format"""
        ext = os.path.splitext(filename)[1].lower()
        return ext in FileHandler.SUPPORTED_FORMATS
    
    @staticmethod
    def create_output_structure(input_path, output_root, input_root):
        """
        Create output directory structure mirroring input
        Args:
            input_path: Input file path
            output_root: Output root directory
            input_root: Input root directory
        Returns:
            Output file path
        """
        # Get relative path
        rel_path = os.path.relpath(os.path.dirname(input_path), input_root)
        
        # Create output directory
        output_dir = os.path.join(output_root, rel_path)
        os.makedirs(output_dir, exist_ok=True)
        
        # Get filename
        filename = os.path.basename(input_path)
        
        return os.path.join(output_dir, filename)
    
    @staticmethod
    def change_extension(filepath, new_extension):
        """Change file extension"""
        base = os.path.splitext(filepath)[0]
        return base + new_extension