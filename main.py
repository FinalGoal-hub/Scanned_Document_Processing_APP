"""
Scanner Image Processor - Main Entry Point
WITH COMPREHENSIVE ERROR HANDLING
"""
import sys
import traceback
from PyQt5.QtWidgets import QApplication, QMessageBox
from PyQt5.QtCore import Qt

def show_critical_error(title, message):
    """Show critical error dialog when UI can't be created"""
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    
    msg_box = QMessageBox()
    msg_box.setIcon(QMessageBox.Critical)
    msg_box.setWindowTitle(title)
    msg_box.setText(message)
    msg_box.setDetailedText(traceback.format_exc())
    msg_box.setStandardButtons(QMessageBox.Ok)
    msg_box.exec_()

def exception_hook(exctype, value, tb):
    """Global exception handler - catches ALL unhandled exceptions"""
    error_msg = ''.join(traceback.format_exception(exctype, value, tb))
    print("UNHANDLED EXCEPTION:")
    print(error_msg)
    
    # Show error dialog
    show_critical_error(
        "Unexpected Error",
        f"An unexpected error occurred:\n\n{str(value)}\n\nThe application will continue running.\nCheck the console for full details."
    )

def main():
    # Install global exception handler
    sys.excepthook = exception_hook
    
    try:
        # Create application
        app = QApplication(sys.argv)
        app.setApplicationName("Scanner Image Processor")
        
        # Import and create main window
        try:
            from ui.main_window import MainWindow
        except ImportError as e:
            show_critical_error(
                "Import Error",
                f"Failed to import main window:\n{str(e)}\n\nMake sure all required files are in the correct location."
            )
            return 1
        
        # Create and show window
        try:
            window = MainWindow()
            window.show()
        except Exception as e:
            show_critical_error(
                "Window Creation Error",
                f"Failed to create main window:\n{str(e)}"
            )
            return 1
        
        # Run application
        return app.exec_()
        
    except Exception as e:
        show_critical_error(
            "Application Error",
            f"Failed to start application:\n{str(e)}"
        )
        return 1

if __name__ == '__main__':
    sys.exit(main())