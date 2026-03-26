"""
Screenshot capture for SAP GUI window.
Uses PrintWindow API to capture window even when in background.
Handles Windows DPI scaling properly.
"""
import win32gui
import win32ui
import win32con
import win32api
from PIL import Image
from pathlib import Path
from datetime import datetime
from typing import Optional
import logging
import ctypes
import time

from src.utils.audit import audit_event
from src.utils.constants import EXPORTS_SCREENSHOTS_DIR

logger = logging.getLogger(__name__)

# PrintWindow flags
PW_CLIENTONLY = 1
PW_RENDERFULLCONTENT = 2

# Enable DPI awareness to get correct window dimensions
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)  # Per-monitor DPI aware
except:
    try:
        ctypes.windll.user32.SetProcessDPIAware()  # System DPI aware (fallback)
    except:
        pass


def get_dpi_scale():
    """Get the current DPI scaling factor."""
    try:
        user32 = ctypes.windll.user32
        dc = user32.GetDC(0)
        dpi = ctypes.windll.gdi32.GetDeviceCaps(dc, 88)  # LOGPIXELSX
        user32.ReleaseDC(0, dc)
        return dpi / 96.0  # 96 DPI is 100% scaling
    except:
        return 1.0


def capture_sap_window(output_path: Optional[Path] = None, 
                       prefix: str = "screenshot") -> Optional[Path]:
    """
    Capture the SAP GUI window using PrintWindow API.
    Works even when window is in background.
    Captures full window including title bar and borders.
    Handles DPI scaling.
    
    Args:
        output_path: Directory to save screenshot (or full path with filename)
        prefix: Filename prefix if output_path is a directory
    
    Returns:
        Path to saved screenshot, or None if capture failed
    """
    # Find SAP window by enumerating all windows
    sap_windows = []
    
    def enum_callback(handle, results):
        if win32gui.IsWindowVisible(handle):
            title = win32gui.GetWindowText(handle)
            class_name = win32gui.GetClassName(handle)
            # Match SAP windows
            if "SAP" in title or class_name == "SAP_FRONTEND_SESSION":
                results.append((handle, title, class_name))
    
    win32gui.EnumWindows(enum_callback, sap_windows)
    
    # Filter to find the main SAP GUI window (not dialogs)
    hwnd = None
    for handle, title, class_name in sap_windows:
        # Prefer SAP_FRONTEND_SESSION class
        if class_name == "SAP_FRONTEND_SESSION":
            hwnd = handle
            break
        # Or any window with SAP in title (but not dialog/popup)
        if "SAP" in title and "Logon" not in title and hwnd is None:
            hwnd = handle
    
    if not hwnd:
        logger.warning("SAP window not found")
        audit_event(
            "export_created",
            "failure",
            artifact_type="screenshot",
            details={"reason": "sap_window_not_found"},
        )
        return None
    
    try:
        # Restore window if minimized
        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            time.sleep(0.5)
        
        # Get DPI scale
        dpi_scale = get_dpi_scale()
        logger.info(f"DPI Scale: {dpi_scale}")
        
        # Get the FULL window rectangle
        left, top, right, bottom = win32gui.GetWindowRect(hwnd)
        
        # Calculate dimensions (apply DPI scaling)
        width = int((right - left) * dpi_scale)
        height = int((bottom - top) * dpi_scale)
        
        logger.info(f"Capturing SAP window: {width}x{height} (scaled from {right-left}x{bottom-top})")
        
        # Create device contexts
        hwnd_dc = win32gui.GetWindowDC(hwnd)
        mfc_dc = win32ui.CreateDCFromHandle(hwnd_dc)
        save_dc = mfc_dc.CreateCompatibleDC()
        
        # Create bitmap with scaled dimensions
        bitmap = win32ui.CreateBitmap()
        bitmap.CreateCompatibleBitmap(mfc_dc, width, height)
        save_dc.SelectObject(bitmap)
        
        # Scale the DC to match DPI
        if dpi_scale != 1.0:
            ctypes.windll.gdi32.SetStretchBltMode(save_dc.GetSafeHdc(), 4)  # HALFTONE
            ctypes.windll.gdi32.StretchBlt(
                save_dc.GetSafeHdc(),
                0, 0, width, height,
                mfc_dc.GetSafeHdc(),
                0, 0, right - left, bottom - top,
                win32con.SRCCOPY
            )
        else:
            # Use PrintWindow for full window capture
            result = ctypes.windll.user32.PrintWindow(hwnd, save_dc.GetSafeHdc(), PW_RENDERFULLCONTENT)
            if result == 0:
                result = ctypes.windll.user32.PrintWindow(hwnd, save_dc.GetSafeHdc(), 0)
        
        # Get bitmap info
        bmp_info = bitmap.GetInfo()
        bmp_str = bitmap.GetBitmapBits(True)
        
        # Create PIL image
        img = Image.frombuffer(
            'RGB',
            (bmp_info['bmWidth'], bmp_info['bmHeight']),
            bmp_str, 'raw', 'BGRX', 0, 1
        )
        
        # Cleanup
        win32gui.DeleteObject(bitmap.GetHandle())
        save_dc.DeleteDC()
        mfc_dc.DeleteDC()
        win32gui.ReleaseDC(hwnd, hwnd_dc)
        
        # Determine output path
        if output_path is None:
            output_path = EXPORTS_SCREENSHOTS_DIR
        
        if output_path.is_dir() or not output_path.suffix:
            output_path.mkdir(parents=True, exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = output_path / f"{prefix}_{timestamp}.png"
        else:
            output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Save
        img.save(output_path)
        logger.info(f"Screenshot saved: {output_path}")
        audit_event("export_created", "success", artifact_type="screenshot", file_path=str(output_path))
        
        return output_path
        
    except Exception as e:
        logger.error(f"Screenshot capture failed: {e}")
        import traceback
        traceback.print_exc()
        # Fallback to bring-to-front method
        return capture_window_bringtofront(hwnd, output_path, prefix)


def capture_window_bringtofront(hwnd, output_path: Optional[Path] = None, 
                                 prefix: str = "screenshot") -> Optional[Path]:
    """
    Fallback: bring SAP window to front and use screen capture.
    This always works but requires window to be visible.
    """
    from PIL import ImageGrab
    
    try:
        # Bring window to front
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        time.sleep(0.2)
        
        # Try multiple methods to bring to front
        try:
            shell = ctypes.windll.shell32
            shell.ShellExecuteW(None, "open", "", None, None, 1)
        except:
            pass
        
        win32gui.SetForegroundWindow(hwnd)
        time.sleep(0.5)
        
        # Get window rect and capture
        rect = win32gui.GetWindowRect(hwnd)
        img = ImageGrab.grab(rect)
        
        # Determine output path
        if output_path is None:
            output_path = EXPORTS_SCREENSHOTS_DIR
        
        if output_path.is_dir() or not output_path.suffix:
            output_path.mkdir(parents=True, exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = output_path / f"{prefix}_{timestamp}.png"
        else:
            output_path.parent.mkdir(parents=True, exist_ok=True)
        
        img.save(output_path)
        logger.info(f"Screenshot saved (fallback): {output_path}")
        audit_event("export_created", "success", artifact_type="screenshot", file_path=str(output_path))
        return output_path
        
    except Exception as e:
        logger.error(f"Fallback screenshot failed: {e}")
        audit_event(
            "export_created",
            "failure",
            artifact_type="screenshot",
            details={"error": str(e)[:240]},
        )
        return None
