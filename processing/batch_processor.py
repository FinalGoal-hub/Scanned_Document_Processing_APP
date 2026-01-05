"""Batch processing logic for multiple images"""
import os
from pathlib import Path
from processing.image_processor import ImageProcessor

class BatchProcessor:
    def __init__(self, settings):
        self.settings = settings
        self.progress_callback = None
        self.processor = ImageProcessor(settings)
        
    def process(self):
        results = {'total': 0, 'success': 0, 'failed': 0}
        
        # Collect all image files
        image_files = []
        for input_folder in self.settings['input_folders']:
            for root, dirs, files in os.walk(input_folder):
                for file in files:
                    if self.is_image_file(file):
                        image_files.append((root, file))
        
        total_files = len(image_files)
        results['total'] = total_files
        
        # Process each image
        for idx, (root, filename) in enumerate(image_files):
            input_path = os.path.join(root, filename)
            
            # Calculate relative path for maintaining structure
            relative_path = os.path.relpath(root, self.settings['input_folders'][0])
            output_dir = os.path.join(self.settings['output_folder'], relative_path)
            os.makedirs(output_dir, exist_ok=True)
            
            # Change extension based on output format
            name, _ = os.path.splitext(filename)
            ext = '.jpg' if self.settings['output_format'] == 'JPEG' else '.tif'
            output_path = os.path.join(output_dir, name + ext)
            
            try:
                self.processor.process_image(input_path, output_path)
                results['success'] += 1
                
                if self.progress_callback:
                    progress = int((idx + 1) / total_files * 100)
                    self.progress_callback(progress, f"Processed: {filename}")
            except Exception as e:
                results['failed'] += 1
                if self.progress_callback:
                    self.progress_callback(-1, f"Failed: {filename} - {str(e)}")
        
        return results
        
    def is_image_file(self, filename):
        valid_extensions = ['.jpg', '.jpeg', '.png', '.tiff', '.tif', '.bmp']
        return any(filename.lower().endswith(ext) for ext in valid_extensions)