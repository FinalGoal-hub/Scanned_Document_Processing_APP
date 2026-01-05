"""
Main application window with IMAGE PREVIEW PANEL
NEW FEATURES:
- Split view: Controls on left, Preview on right
- Large main preview area
- Thumbnail navigation with prev/next buttons
- Click thumbnails to view images
- Pagination for many images
"""

from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QPushButton, QLabel, QFileDialog, QComboBox,
                             QCheckBox, QGroupBox, QProgressBar, QTextEdit,
                             QSpinBox, QDoubleSpinBox, QRadioButton, QButtonGroup,
                             QScrollArea, QFrame, QSplitter, QMessageBox)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QSize
from PyQt5.QtGui import QPixmap, QImage
import os
import sys
import traceback

class ProcessingThread(QThread):
    progress = pyqtSignal(int, str)
    finished = pyqtSignal(dict)
    error = pyqtSignal(str, str)  # NEW: Error signal (title, message)
    
    def __init__(self, settings):
        super().__init__()
        self.settings = settings
        
    def run(self):
        try:
            from processing.batch_processor import BatchProcessor
            processor = BatchProcessor(self.settings)
            processor.progress_callback = self.progress.emit
            results = processor.process()
            self.finished.emit(results)
        except Exception as e:
            # Catch ANY error and emit error signal instead of crashing
            error_msg = str(e)
            error_traceback = traceback.format_exc()
            full_error = f"{error_msg}\n\nTraceback:\n{error_traceback}"
            self.error.emit("Processing Error", full_error)


class ThumbnailWidget(QLabel):
    """Clickable thumbnail widget"""
    clicked = pyqtSignal(str)
    
    def __init__(self, image_path, parent=None):
        super().__init__(parent)
        self.image_path = image_path
        self.setFrameStyle(QFrame.Box | QFrame.Plain)
        self.setLineWidth(2)
        self.setStyleSheet("border: 2px solid #ddd; padding: 2px; background: white;")
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(120, 120)
        self.setScaledContents(False)
        self.setAlignment(Qt.AlignCenter)
        
    def mousePressEvent(self, event):
        self.clicked.emit(self.image_path)
        
    def setSelected(self, selected):
        if selected:
            self.setStyleSheet("border: 3px solid #2196F3; padding: 2px; background-color: #E3F2FD;")
        else:
            self.setStyleSheet("border: 2px solid #ddd; padding: 2px; background: white;")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Scanner Image Processor - WITH PREVIEW")
        self.setMinimumSize(1400, 900)
        
        self.input_folders = []
        self.output_folder = ""
        self.processing_thread = None
        
        # Preview state
        self.image_files = []
        self.current_image_index = 0
        self.thumbnail_widgets = []
        
        self.init_ui()
        
    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        
        # Create splitter for resizable panels
        splitter = QSplitter(Qt.Horizontal)
        
        # LEFT PANEL - Controls
        left_panel = self.create_control_panel()
        splitter.addWidget(left_panel)
        
        # RIGHT PANEL - Preview
        right_panel = self.create_preview_panel()
        splitter.addWidget(right_panel)
        
        # Set initial sizes (40% controls, 60% preview)
        splitter.setSizes([560, 840])
        
        main_layout.addWidget(splitter)
        
    def create_control_panel(self):
        """LEFT PANEL - All controls"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        header = QLabel("📄 Scanner Image Processor")
        header.setStyleSheet("font-size: 16px; font-weight: bold; padding: 10px;")
        layout.addWidget(header)
        
        # Scroll area for controls
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        
        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)
        
        # Add all control sections
        scroll_layout.addWidget(self.create_io_section())
        scroll_layout.addWidget(self.create_options_section())
        scroll_layout.addWidget(self.create_enhancement_section())
        scroll_layout.addWidget(self.create_format_section())
        scroll_layout.addWidget(self.create_progress_section())
        scroll_layout.addStretch()
        
        scroll.setWidget(scroll_content)
        layout.addWidget(scroll)
        
        # Control buttons at bottom
        layout.addLayout(self.create_buttons())
        
        return panel
    
    def create_preview_panel(self):
        """RIGHT PANEL - Image preview"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(10, 10, 10, 10)
        
        # Header
        preview_header = QLabel("🖼️ Image Preview")
        preview_header.setStyleSheet("font-size: 16px; font-weight: bold; padding: 5px;")
        layout.addWidget(preview_header)
        
        # Image info
        self.image_info_label = QLabel("No images loaded - Select input folder to preview")
        self.image_info_label.setStyleSheet("color: #666; padding: 5px;")
        layout.addWidget(self.image_info_label)
        
        # MAIN PREVIEW AREA
        preview_frame = QFrame()
        preview_frame.setFrameStyle(QFrame.Box | QFrame.Sunken)
        preview_frame.setLineWidth(2)
        preview_frame.setStyleSheet("background-color: #f5f5f5;")
        preview_layout = QVBoxLayout(preview_frame)
        
        self.main_preview = QLabel()
        self.main_preview.setAlignment(Qt.AlignCenter)
        self.main_preview.setMinimumSize(600, 500)
        self.main_preview.setStyleSheet("background-color: white;")
        self.main_preview.setText("Select input folder to load images")
        preview_layout.addWidget(self.main_preview)
        
        layout.addWidget(preview_frame, 1)
        
        # THUMBNAIL SECTION
        layout.addWidget(self.create_thumbnail_section())
        
        return panel
    
    def create_thumbnail_section(self):
        """Thumbnail navigation with prev/next buttons and slider"""
        group = QGroupBox("📋 Image Thumbnails")
        layout = QVBoxLayout(group)
        
        # Navigation layout
        nav_layout = QHBoxLayout()
        
        # PREVIOUS BUTTON
        self.prev_btn = QPushButton("◀")
        self.prev_btn.setFixedSize(40, 120)
        self.prev_btn.setStyleSheet("""
            QPushButton {
                font-size: 20px; font-weight: bold;
                background-color: #2196F3; color: white;
                border-radius: 5px;
            }
            QPushButton:hover { background-color: #1976D2; }
            QPushButton:disabled { background-color: #ccc; }
        """)
        self.prev_btn.clicked.connect(self.prev_image)
        self.prev_btn.setEnabled(False)
        nav_layout.addWidget(self.prev_btn)
        
        # THUMBNAIL CONTAINER with horizontal scrollbar
        self.thumbnail_scroll = QScrollArea()
        self.thumbnail_scroll.setWidgetResizable(True)
        self.thumbnail_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        self.thumbnail_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.thumbnail_scroll.setFixedHeight(160)  # Increased to accommodate scrollbar
        
        self.thumbnail_container = QWidget()
        self.thumbnail_layout = QHBoxLayout(self.thumbnail_container)
        self.thumbnail_layout.setSpacing(5)
        self.thumbnail_layout.setContentsMargins(5, 5, 5, 5)
        self.thumbnail_layout.addStretch()
        
        self.thumbnail_scroll.setWidget(self.thumbnail_container)
        nav_layout.addWidget(self.thumbnail_scroll, 1)
        
        # NEXT BUTTON
        self.next_btn = QPushButton("▶")
        self.next_btn.setFixedSize(40, 120)
        self.next_btn.setStyleSheet("""
            QPushButton {
                font-size: 20px; font-weight: bold;
                background-color: #2196F3; color: white;
                border-radius: 5px;
            }
            QPushButton:hover { background-color: #1976D2; }
            QPushButton:disabled { background-color: #ccc; }
        """)
        self.next_btn.clicked.connect(self.next_image)
        self.next_btn.setEnabled(False)
        nav_layout.addWidget(self.next_btn)
        
        layout.addLayout(nav_layout)
        
        # Page indicator
        self.thumb_page_label = QLabel("No images")
        self.thumb_page_label.setAlignment(Qt.AlignCenter)
        self.thumb_page_label.setStyleSheet("color: #666; padding: 5px;")
        layout.addWidget(self.thumb_page_label)
        
        return group
    
    def create_io_section(self):
        group = QGroupBox("📁 Input/Output Folders")
        layout = QVBoxLayout()
        
        # Input
        input_layout = QHBoxLayout()
        self.input_label = QLabel("No folders selected")
        input_btn = QPushButton("Select Input Folder")
        input_btn.setMinimumHeight(35)
        input_btn.clicked.connect(self.select_input_folders)
        input_layout.addWidget(self.input_label, 1)
        input_layout.addWidget(input_btn)
        layout.addLayout(input_layout)
        
        # Output
        output_layout = QHBoxLayout()
        self.output_label = QLabel("No output folder selected")
        output_btn = QPushButton("Select Output Folder")
        output_btn.setMinimumHeight(35)
        output_btn.clicked.connect(self.select_output_folder)
        output_layout.addWidget(self.output_label, 1)
        output_layout.addWidget(output_btn)
        layout.addLayout(output_layout)
        
        group.setLayout(layout)
        return group
    
    def create_options_section(self):
        group = QGroupBox("⚙️ Processing Options")
        layout = QVBoxLayout()
        
        self.auto_crop_cb = QCheckBox("Auto-crop")
        self.auto_crop_cb.setChecked(True)
        layout.addWidget(self.auto_crop_cb)
        
        self.deskew_cb = QCheckBox("Advanced Deskew and Rotation")
        self.deskew_cb.setChecked(True)
        layout.addWidget(self.deskew_cb)
        
        # param_layout = QHBoxLayout()
        # param_layout.addWidget(QLabel("Skew:"))
        # self.skew_threshold_spin = QDoubleSpinBox()
        # self.skew_threshold_spin.setRange(0.1, 5.0)
        # self.skew_threshold_spin.setValue(0.5)
        # self.skew_threshold_spin.setSuffix("°")
        # param_layout.addWidget(self.skew_threshold_spin)
        
        # param_layout.addWidget(QLabel("Margin:"))
        # self.margin_spin = QSpinBox()
        # self.margin_spin.setRange(0, 50)
        # self.margin_spin.setValue(10)
        # self.margin_spin.setSuffix(" px")
        # param_layout.addWidget(self.margin_spin)
        # param_layout.addStretch()
        # layout.addLayout(param_layout)
        
        group.setLayout(layout)
        return group
    
    def create_enhancement_section(self):
        group = QGroupBox("✨ Enhancement")
        layout = QVBoxLayout()
        
        self.enhance_cb = QCheckBox("Enable enhancement")
        self.enhance_cb.setChecked(True)
        layout.addWidget(self.enhance_cb)
        
        # self.enhance_mode_group = QButtonGroup()
        # modes = [
        #     ('standard', 'Standard'),
        #     ('text', 'Text (B&W)'),
        #     ('photo', 'Photo'),
        #     ('aggressive', 'Aggressive')
        # ]
        
        # for mode_id, mode_name in modes:
        #     radio = QRadioButton(mode_name)
        #     radio.setProperty('mode', mode_id)
        #     self.enhance_mode_group.addButton(radio)
        #     layout.addWidget(radio)
        #     if mode_id == 'standard':
        #         radio.setChecked(True)
        
        group.setLayout(layout)
        return group
    
    def create_format_section(self):
        group = QGroupBox("💾 Output")
        layout = QHBoxLayout()
        
        layout.addWidget(QLabel("Format:"))
        self.format_combo = QComboBox()
        self.format_combo.addItems(['JPEG', 'TIFF'])
        layout.addWidget(self.format_combo)
        
        layout.addWidget(QLabel("Quality:"))
        self.quality_spin = QSpinBox()
        self.quality_spin.setRange(50, 100)
        self.quality_spin.setValue(95)
        layout.addWidget(self.quality_spin)
        layout.addStretch()
        
        group.setLayout(layout)
        return group
    
    def create_progress_section(self):
        group = QGroupBox("📊 Progress")
        layout = QVBoxLayout()
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimumHeight(25)
        layout.addWidget(self.progress_bar)
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(100)
        self.log_text.setStyleSheet("font-family: monospace; font-size: 10px;")
        layout.addWidget(self.log_text)
        
        group.setLayout(layout)
        return group
    
    def create_buttons(self):
        layout = QHBoxLayout()
        
        self.start_btn = QPushButton("▶️ Start Processing")
        self.start_btn.setMinimumHeight(45)
        self.start_btn.setStyleSheet("""
            QPushButton {
                font-size: 14px; font-weight: bold;
                background-color: #4CAF50; color: white;
            }
            QPushButton:hover { background-color: #45a049; }
        """)
        self.start_btn.clicked.connect(self.start_processing)
        layout.addWidget(self.start_btn)
        
        self.cancel_btn = QPushButton("⏹️ Cancel")
        self.cancel_btn.setMinimumHeight(45)
        self.cancel_btn.clicked.connect(self.cancel_processing)
        self.cancel_btn.setEnabled(False)
        layout.addWidget(self.cancel_btn)
        
        return layout
    
    # ==================== PREVIEW FUNCTIONS ====================
    
    def select_input_folders(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Input Folder")
        if folder:
            self.input_folders = [folder]
            self.input_label.setText(f"✓ {folder}")
            self.log(f"✓ Input: {folder}")
            
            # LOAD IMAGES FOR PREVIEW
            self.load_images_from_folder(folder)
    
    def load_images_from_folder(self, folder):
        """Load all images from folder"""
        try:
            self.image_files = []
            valid_ext = ['.jpg', '.jpeg', '.png', '.tiff', '.tif', '.bmp']
            
            for root, dirs, files in os.walk(folder):
                for file in files:
                    if any(file.lower().endswith(ext) for ext in valid_ext):
                        self.image_files.append(os.path.join(root, file))
            
            if self.image_files:
                self.current_image_index = 0
                self.log(f"✓ Loaded {len(self.image_files)} images")
                self.update_preview()
                self.load_all_thumbnails()
                self.update_navigation_buttons()
            else:
                self.log("⚠ No images found")
                self.show_warning("No Images", "No valid image files found in the selected folder.")
        except Exception as e:
            self.show_error("Load Images Error", f"Failed to load images:\n{str(e)}")
            self.log(f"❌ Error loading images: {str(e)}")
    
    def load_all_thumbnails(self):
        """Load ALL thumbnails at once (with scrollbar)"""
        try:
            # Clear existing
            for widget in self.thumbnail_widgets:
                widget.deleteLater()
            self.thumbnail_widgets.clear()
            
            if not self.image_files:
                return
            
            # Create ALL thumbnails
            for i, path in enumerate(self.image_files):
                try:
                    thumb = ThumbnailWidget(path)
                    
                    # Load thumbnail
                    pixmap = QPixmap(path)
                    if not pixmap.isNull():
                        scaled = pixmap.scaled(110, 110, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                        thumb.setPixmap(scaled)
                    else:
                        thumb.setText(f"#{i+1}")
                    
                    thumb.clicked.connect(self.on_thumbnail_clicked)
                    
                    # Highlight current
                    if i == self.current_image_index:
                        thumb.setSelected(True)
                    
                    self.thumbnail_layout.insertWidget(
                        self.thumbnail_layout.count() - 1,
                        thumb
                    )
                    self.thumbnail_widgets.append(thumb)
                except Exception as e:
                    self.log(f"⚠ Failed to load thumbnail {i+1}: {str(e)}")
                    continue
            
            # Update label
            self.thumb_page_label.setText(f"Total: {len(self.image_files)} images")
            
            # Scroll to current thumbnail
            self.scroll_to_current_thumbnail()
        except Exception as e:
            self.show_error("Thumbnail Load Error", f"Failed to load thumbnails:\n{str(e)}")
            self.log(f"❌ Error loading thumbnails: {str(e)}")
    
    def update_preview(self):
        """Update main preview image"""
        try:
            if not self.image_files:
                self.main_preview.setText("No images to display")
                self.image_info_label.setText("No images loaded")
                return
            
            image_path = self.image_files[self.current_image_index]
            pixmap = QPixmap(image_path)
            
            if pixmap.isNull():
                self.main_preview.setText("Failed to load image")
                self.log(f"⚠ Failed to load: {os.path.basename(image_path)}")
                return
            
            # Scale to fit
            scaled = pixmap.scaled(
                self.main_preview.size(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
            self.main_preview.setPixmap(scaled)
            
            # Update info
            filename = os.path.basename(image_path)
            idx = self.current_image_index + 1
            total = len(self.image_files)
            self.image_info_label.setText(
                f"Image {idx}/{total}: {filename} ({pixmap.width()}x{pixmap.height()})"
            )
            
            # Update navigation buttons
            self.update_navigation_buttons()
        except Exception as e:
            self.show_error("Preview Error", f"Failed to update preview:\n{str(e)}")
            self.log(f"❌ Preview error: {str(e)}")
    
    def update_navigation_buttons(self):
        """Update prev/next button states"""
        if not self.image_files:
            self.prev_btn.setEnabled(False)
            self.next_btn.setEnabled(False)
            return
        
        self.prev_btn.setEnabled(self.current_image_index > 0)
        self.next_btn.setEnabled(self.current_image_index < len(self.image_files) - 1)
    
    def scroll_to_current_thumbnail(self):
        """Scroll to show current thumbnail"""
        if not self.thumbnail_widgets or self.current_image_index >= len(self.thumbnail_widgets):
            return
        
        current_thumb = self.thumbnail_widgets[self.current_image_index]
        self.thumbnail_scroll.ensureWidgetVisible(current_thumb, 50, 0)
    
    def update_thumbnails(self):
        """Update thumbnail selection highlighting"""
        for i, widget in enumerate(self.thumbnail_widgets):
            widget.setSelected(i == self.current_image_index)
        
        self.scroll_to_current_thumbnail()
    
    def on_thumbnail_clicked(self, image_path):
        """Handle thumbnail click"""
        try:
            self.current_image_index = self.image_files.index(image_path)
            self.update_preview()
            self.update_thumbnails()
        except ValueError:
            pass
    
    def prev_image(self):
        """Go to previous image"""
        if self.current_image_index > 0:
            self.current_image_index -= 1
            self.update_preview()
            self.update_thumbnails()
    
    def next_image(self):
        """Go to next image"""
        if self.current_image_index < len(self.image_files) - 1:
            self.current_image_index += 1
            self.update_preview()
            self.update_thumbnails()
    
    # ==================== OTHER FUNCTIONS ====================
    
    def select_output_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Output Folder")
        if folder:
            self.output_folder = folder
            self.output_label.setText(f"✓ {folder}")
            self.log(f"✓ Output: {folder}")
    
    # def get_selected_enhancement_mode(self):
    #     for button in self.enhance_mode_group.buttons():
    #         if button.isChecked():
    #             return button.property('mode')
    #     return 'standard'
    
    def start_processing(self):
        try:
            if not self.input_folders or not self.output_folder:
                self.show_warning("Missing Folders", "Please select both input and output folders before starting.")
                self.log("❌ Missing input or output folder")
                return
            
            # Validate folders exist
            if not os.path.exists(self.input_folders[0]):
                self.show_error("Invalid Input", f"Input folder does not exist:\n{self.input_folders[0]}")
                return
            
            if not os.path.exists(self.output_folder):
                self.show_error("Invalid Output", f"Output folder does not exist:\n{self.output_folder}")
                return
            
            settings = {
                'input_folders': self.input_folders,
                'output_folder': self.output_folder,
                'auto_crop': self.auto_crop_cb.isChecked(),
                'deskew': self.deskew_cb.isChecked(),
                #'deskew_threshold': self.skew_threshold_spin.value(),
                'enhance': self.enhance_cb.isChecked(),
                #'enhance_mode': self.get_selected_enhancement_mode(),
                'output_format': self.format_combo.currentText(),
                'jpeg_quality': self.quality_spin.value(),
                #'crop_margin': self.margin_spin.value()
            }
            
            self.start_btn.setEnabled(False)
            self.cancel_btn.setEnabled(True)
            self.progress_bar.setValue(0)
            self.log("🚀 Starting processing...")
            # self.log(f"   Mode: {settings['enhance_mode']}, Format: {settings['output_format']}")
            
            self.processing_thread = ProcessingThread(settings)
            self.processing_thread.progress.connect(self.update_progress)
            self.processing_thread.finished.connect(self.processing_finished)
            self.processing_thread.error.connect(self.processing_error)  # NEW: Connect error signal
            self.processing_thread.start()
        except Exception as e:
            self.show_error("Start Processing Error", f"Failed to start processing:\n{str(e)}\n\nTraceback:\n{traceback.format_exc()}")
            self.log(f"❌ Failed to start: {str(e)}")
            self.start_btn.setEnabled(True)
            self.cancel_btn.setEnabled(False)
    
    def update_progress(self, value, message):
        self.progress_bar.setValue(value)
        self.log(message)
    
    def processing_finished(self, results):
        self.start_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self.log(f"\n✅ Complete! Total: {results['total']}, Success: {results['success']}, Failed: {results['failed']}")
        
        # Show completion dialog
        if results['failed'] > 0:
            self.show_warning(
                "Processing Complete with Errors",
                f"Processing finished!\n\nTotal: {results['total']}\nSuccess: {results['success']}\nFailed: {results['failed']}\n\nCheck the log for details."
            )
        else:
            self.show_info(
                "Processing Complete",
                f"All images processed successfully!\n\nTotal: {results['total']} images"
            )
    
    def processing_error(self, title, message):
        """Handle processing errors"""
        self.start_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self.log(f"\n❌ ERROR: {message}")
        self.show_error(title, message)
    
    def cancel_processing(self):
        try:
            if self.processing_thread:
                self.processing_thread.terminate()
                self.log("⏹️ Cancelled")
                self.start_btn.setEnabled(True)
                self.cancel_btn.setEnabled(False)
        except Exception as e:
            self.show_error("Cancel Error", f"Error canceling process:\n{str(e)}")
    
    # ==================== ERROR DIALOG FUNCTIONS ====================
    
    def show_error(self, title, message):
        """Show error message dialog"""
        msg_box = QMessageBox(self)
        msg_box.setIcon(QMessageBox.Critical)
        msg_box.setWindowTitle(title)
        msg_box.setText(message)
        msg_box.setStandardButtons(QMessageBox.Ok)
        msg_box.exec_()
    
    def show_warning(self, title, message):
        """Show warning message dialog"""
        msg_box = QMessageBox(self)
        msg_box.setIcon(QMessageBox.Warning)
        msg_box.setWindowTitle(title)
        msg_box.setText(message)
        msg_box.setStandardButtons(QMessageBox.Ok)
        msg_box.exec_()
    
    def show_info(self, title, message):
        """Show info message dialog"""
        msg_box = QMessageBox(self)
        msg_box.setIcon(QMessageBox.Information)
        msg_box.setWindowTitle(title)
        msg_box.setText(message)
        msg_box.setStandardButtons(QMessageBox.Ok)
        msg_box.exec_()
    
    def log(self, message):
        self.log_text.append(message)