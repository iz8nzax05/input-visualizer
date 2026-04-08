import sys
import math
import ctypes
import ctypes.wintypes
from collections import defaultdict, deque
from PyQt5.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton
from PyQt5.QtCore import Qt, QTimer, QPoint, QPointF, QThread, pyqtSignal
from PyQt5.QtGui import QPainter, QPen, QColor, QFont, QBrush, QPolygonF
import tkinter as tk
import threading
import time
from pynput import mouse, keyboard as pynput_keyboard

# Windows API constants and structures
WH_MOUSE_LL = 14
WH_KEYBOARD_LL = 13
WM_MOUSEMOVE = 0x0200
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
WM_RBUTTONDOWN = 0x0204
WM_RBUTTONUP = 0x0205
WM_MBUTTONDOWN = 0x0207
WM_MBUTTONUP = 0x0208
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
WM_SYSKEYDOWN = 0x0104
WM_SYSKEYUP = 0x0105

# Virtual key codes
VK_CODES = {
    0x08: 'Backspace', 0x09: 'Tab', 0x0D: 'Enter', 0x10: 'Shift', 0x11: 'Ctrl',
    0x12: 'Alt', 0x14: 'Caps', 0x1B: 'Esc', 0x20: 'Space', 0x21: 'PageUp',
    0x22: 'PageDown', 0x23: 'End', 0x24: 'Home', 0x25: 'Left', 0x26: 'Up',
    0x27: 'Right', 0x28: 'Down', 0x2D: 'Insert', 0x2E: 'Delete', 0x5B: 'Win',
    0x5C: 'Win', 0x5D: 'Menu', 0x70: 'F1', 0x71: 'F2', 0x72: 'F3', 0x73: 'F4',
    0x74: 'F5', 0x75: 'F6', 0x76: 'F7', 0x77: 'F8', 0x78: 'F9', 0x79: 'F10',
    0x7A: 'F11', 0x7B: 'F12', 0x2C: 'Print', 0x91: 'Scroll', 0x13: 'Pause'
}

class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

class MSLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [("pt", POINT),
                ("mouseData", ctypes.wintypes.DWORD),
                ("flags", ctypes.wintypes.DWORD),
                ("time", ctypes.wintypes.DWORD),
                ("dwExtraInfo", ctypes.POINTER(ctypes.wintypes.ULONG))]

class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [("vkCode", ctypes.wintypes.DWORD),
                ("scanCode", ctypes.wintypes.DWORD),
                ("flags", ctypes.wintypes.DWORD),
                ("time", ctypes.wintypes.DWORD),
                ("dwExtraInfo", ctypes.POINTER(ctypes.wintypes.ULONG))]

class HybridInputCapture(QThread):
    mouse_signal = pyqtSignal(int, int, str, bool)  # x, y, button, pressed
    keyboard_signal = pyqtSignal(str)  # key_name
    
    def __init__(self):
        super().__init__()
        self.running = True
        self.use_windows_hooks = False
        self.mouse_listener = None
        self.keyboard_listener = None
        
    def run(self):
        # Try Windows API hooks first
        if self.try_windows_hooks():
            self.use_windows_hooks = True
            print("Using Windows API hooks for maximum reliability")
            self.run_windows_hooks()
        else:
            # Fall back to pynput
            print("Windows hooks failed, using pynput fallback")
            self.use_windows_hooks = False
            self.run_pynput_listeners()
    
    def try_windows_hooks(self):
        """Try to install Windows API hooks"""
        try:
            HOOKPROC = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.wintypes.WPARAM, ctypes.wintypes.LPARAM)
            
            self.hook_mouse = ctypes.windll.user32.SetWindowsHookExW(
                WH_MOUSE_LL, HOOKPROC(self.mouse_hook_proc), ctypes.windll.kernel32.GetModuleHandleW(None), 0)
            self.hook_keyboard = ctypes.windll.user32.SetWindowsHookExW(
                WH_KEYBOARD_LL, HOOKPROC(self.keyboard_hook_proc), ctypes.windll.kernel32.GetModuleHandleW(None), 0)
            
            if not self.hook_mouse or not self.hook_keyboard:
                return False
            return True
        except:
            return False
    
    def run_windows_hooks(self):
        """Run Windows API hook message loop"""
        msg = ctypes.wintypes.MSG()
        while self.running:
            bRet = ctypes.windll.user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
            if bRet == 0 or bRet == -1:
                break
            ctypes.windll.user32.TranslateMessage(ctypes.byref(msg))
            ctypes.windll.user32.DispatchMessageW(ctypes.byref(msg))
    
    def run_pynput_listeners(self):
        """Run pynput listeners as fallback"""
        # Mouse listener
        self.mouse_listener = mouse.Listener(
            on_move=self.on_mouse_move,
            on_click=self.on_mouse_click
        )
        self.mouse_listener.start()
        
        # Keyboard listener
        self.keyboard_listener = pynput_keyboard.Listener(
            on_press=self.on_key_press,
            on_release=self.on_key_release
        )
        self.keyboard_listener.start()
        
        # Keep thread alive
        while self.running:
            time.sleep(0.1)
    
    def on_mouse_move(self, x, y):
        self.mouse_signal.emit(x, y, 'move', True)
    
    def on_mouse_click(self, x, y, button, pressed):
        if pressed:
            button_name = str(button).replace('Button.', '')
            self.mouse_signal.emit(x, y, button_name, True)
    
    def on_key_press(self, key):
        try:
            if hasattr(key, 'char') and key.char:
                key_name = key.char
            else:
                key_name = str(key).replace('Key.', '')
            self.keyboard_signal.emit(key_name)
        except AttributeError:
            pass
    
    def on_key_release(self, key):
        try:
            if hasattr(key, 'char') and key.char:
                key_name = key.char
            else:
                key_name = str(key).replace('Key.', '')
            self.keyboard_signal.emit(f"UP_{key_name}")
        except AttributeError:
            pass
    
    def mouse_hook_proc(self, nCode, wParam, lParam):
        if nCode >= 0:
            if wParam == WM_MOUSEMOVE:
                hook_struct = ctypes.cast(lParam, ctypes.POINTER(MSLLHOOKSTRUCT)).contents
                self.mouse_signal.emit(hook_struct.pt.x, hook_struct.pt.y, 'move', True)
            elif wParam == WM_LBUTTONDOWN:
                hook_struct = ctypes.cast(lParam, ctypes.POINTER(MSLLHOOKSTRUCT)).contents
                self.mouse_signal.emit(hook_struct.pt.x, hook_struct.pt.y, 'left', True)
            elif wParam == WM_RBUTTONDOWN:
                hook_struct = ctypes.cast(lParam, ctypes.POINTER(MSLLHOOKSTRUCT)).contents
                self.mouse_signal.emit(hook_struct.pt.x, hook_struct.pt.y, 'right', True)
            elif wParam == WM_MBUTTONDOWN:
                hook_struct = ctypes.cast(lParam, ctypes.POINTER(MSLLHOOKSTRUCT)).contents
                self.mouse_signal.emit(hook_struct.pt.x, hook_struct.pt.y, 'middle', True)
        
        return ctypes.windll.user32.CallNextHookExW(self.hook_mouse, nCode, wParam, lParam)
    
    def keyboard_hook_proc(self, nCode, wParam, lParam):
        if nCode >= 0:
            hook_struct = ctypes.cast(lParam, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
            vk_code = hook_struct.vkCode
            
            # Convert virtual key code to key name
            if vk_code in VK_CODES:
                key_name = VK_CODES[vk_code]
            elif 0x30 <= vk_code <= 0x39:  # 0-9
                key_name = str(vk_code - 0x30)
            elif 0x41 <= vk_code <= 0x5A:  # A-Z
                key_name = chr(vk_code)
            elif vk_code == 0xBD:  # Minus
                key_name = '-'
            elif vk_code == 0xBB:  # Plus/Equals
                key_name = '='
            elif vk_code == 0xDB:  # Left bracket
                key_name = '['
            elif vk_code == 0xDD:  # Right bracket
                key_name = ']'
            elif vk_code == 0xDC:  # Backslash
                key_name = '\\'
            elif vk_code == 0xBA:  # Semicolon
                key_name = ';'
            elif vk_code == 0xDE:  # Quote
                key_name = "'"
            elif vk_code == 0xBC:  # Comma
                key_name = ','
            elif vk_code == 0xBE:  # Period
                key_name = '.'
            elif vk_code == 0xBF:  # Forward slash
                key_name = '/'
            elif vk_code == 0xC0:  # Grave accent
                key_name = '`'
            else:
                key_name = f"VK_{vk_code:02X}"
            
            # Handle key down and key up events
            if wParam == WM_KEYDOWN or wParam == WM_SYSKEYDOWN:
                self.keyboard_signal.emit(key_name)
            elif wParam == WM_KEYUP or wParam == WM_SYSKEYUP:
                self.keyboard_signal.emit(f"UP_{key_name}")
        
        return ctypes.windll.user32.CallNextHookExW(self.hook_keyboard, nCode, wParam, lParam)
    
    def stop(self):
        self.running = False
        if self.use_windows_hooks:
            if hasattr(self, 'hook_mouse') and self.hook_mouse:
                ctypes.windll.user32.UnhookWindowsHookEx(self.hook_mouse)
            if hasattr(self, 'hook_keyboard') and self.hook_keyboard:
                ctypes.windll.user32.UnhookWindowsHookEx(self.hook_keyboard)
        else:
            if self.mouse_listener:
                self.mouse_listener.stop()
            if self.keyboard_listener:
                self.keyboard_listener.stop()


class MouseKeyboardTracker(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Mouse & Keyboard Tracker")
        
        # Get screen dimensions dynamically
        self.screen_width, self.screen_height = self.get_screen_dimensions()
        
        # Set window size to a reasonable size (not full screen)
        window_width = 1200
        window_height = 800
        self.setGeometry(100, 100, window_width, window_height)
        
        # Make window always on top with invisible background and disable keyboard focus
        self.setWindowFlags(Qt.WindowStaysOnTopHint | Qt.Tool | Qt.FramelessWindowHint)
        self.setStyleSheet("background-color: transparent;")  # Completely transparent background
        self.setAttribute(Qt.WA_TranslucentBackground)  # Make window background transparent
        self.setFocusPolicy(Qt.NoFocus)  # Disable keyboard focus
        
        # Mouse tracking variables (completely separate)
        self.mouse_positions = deque(maxlen=10000)
        self.mouse_trail_alpha = 255
        self.current_mouse_direction = 0
        self.mouse_button_presses = {'left': 0, 'right': 0, 'middle': 0}
        self.mouse_button_alpha = {'left': 0, 'right': 0, 'middle': 0}
        
        # Keyboard tracking variables (completely separate)
        self.key_press_count = defaultdict(int)
        self.key_alpha = defaultdict(int)
        self.keys_currently_held = set()  # Track which keys are currently held down
        
        # Complete keyboard layout (QWERTY with all keys + number pad)
        self.keyboard_layout = [
            ['Esc', 'F1', 'F2', 'F3', 'F4', 'F5', 'F6', 'F7', 'F8', 'F9', 'F10', 'F11', 'F12', 'Print', 'Scroll', 'Pause'],
            ['`', '1', '2', '3', '4', '5', '6', '7', '8', '9', '0', '-', '=', 'Backspace', 'Insert', 'Home', 'PageUp'],
            ['Tab', 'Q', 'W', 'E', 'R', 'T', 'Y', 'U', 'I', 'O', 'P', '[', ']', '\\', 'Delete', 'End', 'PageDown'],
            ['Caps', 'A', 'S', 'D', 'F', 'G', 'H', 'J', 'K', 'L', ';', "'", 'Enter'],
            ['Shift', 'Z', 'X', 'C', 'V', 'B', 'N', 'M', ',', '.', '/', 'ShiftR', 'Up'],
            ['Ctrl', 'Win', 'Alt', 'Space', 'AltR', 'Menu', 'CtrlR', 'Left', 'Down', 'Right'],
            # Number pad section
            ['NumLock', 'Num/', 'Num*', 'Num-'],
            ['Num7', 'Num8', 'Num9', 'Num+'],
            ['Num4', 'Num5', 'Num6', 'Num+'],
            ['Num1', 'Num2', 'Num3', 'NumEnter'],
            ['Num0', 'Num0', 'Num.', 'NumEnter']
        ]
        
        # Key sizes and positions
        self.key_width = 40
        self.key_height = 40
        self.key_spacing = 5
        
        self.init_ui()
        self.setup_global_hooks()
    
    def get_screen_dimensions(self):
        """Get screen dimensions dynamically"""
        try:
            # Use tkinter to get screen dimensions
            root = tk.Tk()
            root.withdraw()  # Hide the window
            screen_width = root.winfo_screenwidth()
            screen_height = root.winfo_screenheight()
            root.destroy()
            return screen_width, screen_height
        except:
            # Fallback to common resolutions
            return 1920, 1080
        
    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QVBoxLayout(central_widget)
        
        # Control panel
        control_layout = QHBoxLayout()
        
        # Clear button with visible styling
        clear_button = QPushButton("Clear All")
        clear_button.clicked.connect(self.clear_all)
        clear_button.setFocusPolicy(Qt.NoFocus)  # Disable keyboard focus
        clear_button.setFixedSize(80, 30)  # Fixed size: width 80, height 30
        clear_button.setStyleSheet("""
            QPushButton {
                background-color: rgba(255, 255, 255, 200);
                border: 2px solid black;
                font-weight: bold;
                font-size: 10px;
                color: black;
            }
            QPushButton:hover {
                background-color: rgba(200, 200, 200, 200);
            }
        """)
        control_layout.addWidget(clear_button)
        
        # Close button with visible styling
        close_button = QPushButton("Close")
        close_button.clicked.connect(self.force_close)
        close_button.setFocusPolicy(Qt.NoFocus)  # Disable keyboard focus
        close_button.setFixedSize(80, 30)  # Same fixed size: width 80, height 30
        close_button.setStyleSheet("""
            QPushButton {
                background-color: rgba(255, 255, 255, 200);
                border: 2px solid black;
                font-weight: bold;
                font-size: 10px;
                color: black;
            }
            QPushButton:hover {
                background-color: rgba(200, 200, 200, 200);
            }
        """)
        control_layout.addWidget(close_button)
        
        main_layout.addLayout(control_layout)
        
        # Drawing area
        self.drawing_area = DrawingArea(self)
        main_layout.addWidget(self.drawing_area)
        
        # Set window opacity to full (no transparency)
        self.setWindowOpacity(1.0)
        
        # Timer for continuous key state updates
        self.hold_timer = QTimer()
        self.hold_timer.timeout.connect(self.update_held_keys)
        self.hold_timer.start(50)  # Update every 50ms for smooth continuous tinting
        
    def setup_global_hooks(self):
        # Set up hybrid input capture (Windows API + pynput fallback)
        self.input_hook = HybridInputCapture()
        self.input_hook.mouse_signal.connect(self.on_mouse_event)
        self.input_hook.keyboard_signal.connect(self.on_key_press)
        self.input_hook.start()
        
    def on_mouse_event(self, x, y, button, pressed):
        # MOUSE EVENTS - completely separate from keyboard
        if button == 'move':
            # Mouse movement
            if len(self.mouse_positions) > 0:
                prev_x, prev_y = self.mouse_positions[-1]
                dx, dy = x - prev_x, y - prev_y
                if dx != 0 or dy != 0:
                    self.current_mouse_direction = math.atan2(dy, dx)
            
            self.mouse_positions.append((x, y))
        elif pressed and button in ['left', 'right', 'middle']:
            # Mouse button press
            self.mouse_button_presses[button] += 1
            # Add gradual red tint like keyboard keys
            self.mouse_button_alpha[button] = min(255, self.mouse_button_alpha[button] + 8)
        
        # Update only mouse area, not keyboard
        self.drawing_area.update()
            
    def on_key_press(self, key_name):
        # KEYBOARD ONLY - completely separate from mouse
        # Handle key up events (keys being released)
        if key_name.startswith("UP_"):
            actual_key = key_name[3:]  # Remove "UP_" prefix
            actual_key = self.normalize_key_name(actual_key)
            self.keys_currently_held.discard(actual_key)
            return
        
        # Only skip escape key to prevent accidental closing
        if key_name.lower() == 'escape':
            return
            
        # Normalize key name to match keyboard layout
        key_name = self.normalize_key_name(key_name)
        
        # Track key press - each key gets its own box
        self.key_press_count[key_name] += 1
        # Add key to currently held set
        self.keys_currently_held.add(key_name)
        # Initial press adds a small red tint
        self.key_alpha[key_name] = min(255, self.key_alpha[key_name] + 5)
        self.drawing_area.update()
        
    def normalize_key_name(self, key_name):
        """Convert keyboard library key names to match our keyboard layout"""
        # Complete key mapping generated by smart keyboard detector
        key_mapping = {
            "'": "'",
            ',': ',',
            '-': '-',
            '.': '.',
            '/': '/',
            '0': '0',
            '1': '1',
            '2': '2',
            '3': '3',
            '4': '4',
            '5': '5',
            '6': '6',
            '7': '7',
            '8': '8',
            '9': '9',
            ';': ';',
            '=': '=',
            'esc': 'Esc',
            '[': '[',
            '\\': '\\',
            ']': ']',
            '`': '`',
            'a': 'A',
            'alt': 'Alt',
            'alt_l': 'Alt',
            'alt_gr': 'AltR',
            'alt_r': 'AltR',
            'b': 'B',
            'backspace': 'Backspace',
            'c': 'C',
            'caps_lock': 'Caps',
            'cmd': 'Win',
            'ctrl': 'Ctrl',
            'ctrl_r': 'CtrlR',
            'd': 'D',
            'delete': 'Delete',
            'down': 'Down',
            'e': 'E',
            'end': 'End',
            'enter': 'Enter',
            'f': 'F',
            'f1': 'F1',
            'f10': 'F10',
            'f11': 'F11',
            'f12': 'F12',
            'f2': 'F2',
            'f3': 'F3',
            'f4': 'F4',
            'f5': 'F5',
            'f6': 'F6',
            'f7': 'F7',
            'f8': 'F8',
            'f9': 'F9',
            'g': 'G',
            'h': 'H',
            'home': 'Home',
            'i': 'I',
            'insert': 'Insert',
            'j': 'J',
            'k': 'K',
            'l': 'L',
            'left': 'Left',
            'm': 'M',
            'menu': 'Menu',
            'n': 'N',
            'num_0': 'Num0',
            'num_1': 'Num1',
            'num_2': 'Num2',
            'num_3': 'Num3',
            'num_4': 'Num4',
            'num_5': 'Num5',
            'num_6': 'Num6',
            'num_7': 'Num7',
            'num_8': 'Num8',
            'num_9': 'Num9',
            'num_add': 'Num+',
            'num_decimal': 'Num.',
            'num_divide': 'Num/',
            'num_enter': 'NumEnter',
            'num_lock': 'NumLock',
            'num_multiply': 'Num*',
            'num_subtract': 'Num-',
            'o': 'O',
            'p': 'P',
            'page_down': 'PageDown',
            'page_up': 'PageUp',
            'pause': 'Pause',
            'print_screen': 'Print',
            'q': 'Q',
            'r': 'R',
            'right': 'Right',
            's': 'S',
            'scroll_lock': 'Scroll',
            'shift': 'Shift',
            'shift_r': 'ShiftR',
            'space': 'Space',
            't': 'T',
            'tab': 'Tab',
            'u': 'U',
            'up': 'Up',
            'v': 'V',
            'w': 'W',
            'x': 'X',
            'y': 'Y',
            'z': 'Z'
        }
        return key_mapping.get(key_name.lower(), key_name.upper())
    
    def update_held_keys(self):
        """Continuously update held keys with gradual red tinting"""
        for key in self.keys_currently_held:
            # Gradually increase red tint while key is held
            self.key_alpha[key] = min(255, self.key_alpha[key] + 3)
        # Update display if any keys are held
        if self.keys_currently_held:
            self.drawing_area.update()
            
    def clear_all(self):
        # Clear mouse data
        self.mouse_positions.clear()
        self.mouse_button_presses = {'left': 0, 'right': 0, 'middle': 0}
        self.mouse_button_alpha = {'left': 0, 'right': 0, 'middle': 0}
        # Clear keyboard data
        self.key_press_count.clear()
        self.key_alpha.clear()
        self.keys_currently_held.clear()  # Clear held keys set
        self.drawing_area.update()
        
    def fade_effects(self):
        # Fade effects disabled - red tint stays forever until cleared
        # Keys keep their red tint forever - no fading
        self.drawing_area.update()
        
    def force_close(self):
        """Force terminate the application"""
        # Stop input capture
        if hasattr(self, 'input_hook') and self.input_hook:
            self.input_hook.stop()
        
        # Force terminate
        import sys
        import os
        sys.exit(0)
    
    def closeEvent(self, event):
        if hasattr(self, 'input_hook'):
            self.input_hook.stop()
        event.accept()


class DrawingArea(QWidget):
    def __init__(self, parent):
        super().__init__(parent)
        self.parent_window = parent
        self.setMinimumSize(1000, 600)
        
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Draw mouse trail area border (always on)
        self.draw_mouse_area_border(painter)
            
        # Draw mouse trail (always on)
        if self.parent_window.mouse_positions:
            self.draw_mouse_trail(painter)
            
        # Draw keyboard (always on)
        self.draw_keyboard(painter)
        
        # Draw mouse buttons next to keyboard
        self.draw_mouse_buttons(painter)
            
    def draw_mouse_area_border(self, painter):
        """Draw white outline around mouse drawing area - always represents actual screen size"""
        pen = QPen(QColor(255, 255, 255), 2)
        painter.setPen(pen)
        
        # Mouse area always represents the actual screen size (not window size)
        # Scale the real screen to fit in the window
        max_area_width = 1000  # Maximum width for the area in the window
        max_area_height = 400  # Maximum height for the area in the window
        
        # Calculate scale to fit screen in the area while maintaining aspect ratio
        screen_ratio = self.parent_window.screen_width / self.parent_window.screen_height
        area_ratio = max_area_width / max_area_height
        
        if screen_ratio > area_ratio:
            # Screen is wider, use full width
            area_width = max_area_width
            area_height = int(max_area_width / screen_ratio)
        else:
            # Screen is taller, use full height
            area_height = max_area_height
            area_width = int(max_area_height * screen_ratio)
        
        area_x = 50
        area_y = 50
        
        painter.drawRect(area_x, area_y, area_width, area_height)
            
    def draw_mouse_trail(self, painter):
        if len(self.parent_window.mouse_positions) < 2:
            return
            
        pen = QPen(QColor(0, 0, 0, 255), 2)
        painter.setPen(pen)
        
        # Calculate the same area dimensions as the border
        max_area_width = 1000
        max_area_height = 400
        screen_ratio = self.parent_window.screen_width / self.parent_window.screen_height
        area_ratio = max_area_width / max_area_height
        
        if screen_ratio > area_ratio:
            area_width = max_area_width
            area_height = int(max_area_width / screen_ratio)
        else:
            area_height = max_area_height
            area_width = int(max_area_height * screen_ratio)
        
        scale_x = area_width / self.parent_window.screen_width
        scale_y = area_height / self.parent_window.screen_height
        
        # Draw trail
        for i in range(1, len(self.parent_window.mouse_positions)):
            x1, y1 = self.parent_window.mouse_positions[i-1]
            x2, y2 = self.parent_window.mouse_positions[i]
            
            # Scale and clamp coordinates to stay within mouse area
            # Clamp coordinates to prevent overshooting (dynamic area)
            area_x, area_y = 50, 50
            max_x = area_x + area_width
            max_y = area_y + area_height
            
            x1 = max(area_x, min(max_x, int(x1 * scale_x + area_x)))
            y1 = max(area_y, min(max_y, int(y1 * scale_y + area_y)))
            x2 = max(area_x, min(max_x, int(x2 * scale_x + area_x)))
            y2 = max(area_y, min(max_y, int(y2 * scale_y + area_y)))
            
            painter.drawLine(x1, y1, x2, y2)
            
            
    def draw_keyboard(self, painter):
        start_x = 50
        start_y = 480  # Moved up a little so it's not cut off
        
        for row_idx, row in enumerate(self.parent_window.keyboard_layout):
            y = start_y + row_idx * (self.parent_window.key_height + self.parent_window.key_spacing)
            x = start_x
            
            for key in row:
                # Each key is its own individual box
                key_width = self.get_key_width(key)
                
                # Draw white background box first
                white_brush = QBrush(QColor(255, 255, 255, 200))  # Semi-transparent white background
                painter.fillRect(x, y, int(key_width), self.parent_window.key_height, white_brush)
                
                # Draw key background - each key controls only its own box
                if key in self.parent_window.key_alpha and self.parent_window.key_alpha[key] > 0:
                    # Use the actual alpha value for gradual red tint
                    brush = QBrush(QColor(255, 0, 0, self.parent_window.key_alpha[key]))
                else:
                    # Green when not pressed
                    brush = QBrush(QColor(0, 255, 0, 100))
                painter.fillRect(x, y, int(key_width), self.parent_window.key_height, brush)
                
                # Draw key border
                painter.setPen(QPen(QColor(0, 0, 0), 2))
                painter.drawRect(x, y, int(key_width), self.parent_window.key_height)
                
                # Draw key text
                painter.setPen(QPen(QColor(0, 0, 0), 1))
                painter.setFont(QFont("Arial", 10))
                text_rect = painter.fontMetrics().boundingRect(key)
                text_x = x + (int(key_width) - text_rect.width()) // 2
                text_y = y + (self.parent_window.key_height + text_rect.height()) // 2
                painter.drawText(text_x, text_y, key)
                
                x += int(key_width) + self.parent_window.key_spacing
                
    def draw_mouse_buttons(self, painter):
        """Draw mouse shape with buttons positioned like a real mouse"""
        # Position mouse to the right of keyboard (dynamic positioning)
        mouse_x = int(self.parent_window.width() * 0.85)  # 85% across the window (moved right)
        mouse_y = int(self.parent_window.height() * 0.6)  # 60% down the window
        
        # Mouse dimensions (tall oval like a real mouse)
        mouse_width = 100
        mouse_height = 140
        
        # Draw mouse body (tall oval shape like a real mouse) - moved down separately
        painter.setPen(QPen(QColor(0, 0, 0), 2))
        painter.setBrush(QBrush(QColor(200, 200, 200, 150)))  # Light gray mouse body
        # Tall oval (height > width) - only the oval body is moved down
        painter.drawEllipse(mouse_x, mouse_y + 30, mouse_width, mouse_height)
        
        # Position buttons like the reference image
        # Mouse center: mouse_x + mouse_width/2, mouse_y + mouse_height/2
        mouse_center_x = mouse_x + mouse_width // 2   # 100/2 = 50
        mouse_center_y = mouse_y + mouse_height // 2  # 140/2 = 70
        
        # Draw middle button (smaller, positioned higher)
        middle_button_width = 12
        middle_button_height = 20
        middle_button_x = mouse_center_x - middle_button_width // 2
        middle_button_y = mouse_center_y - 15  # Positioned higher than center
        
        # Draw white background box first
        white_brush = QBrush(QColor(255, 255, 255, 200))  # Semi-transparent white background
        painter.fillRect(middle_button_x, middle_button_y, middle_button_width, middle_button_height, white_brush)
        
        if self.parent_window.mouse_button_alpha['middle'] > 0:
            brush = QBrush(QColor(255, 0, 0, self.parent_window.mouse_button_alpha['middle']))  # Gradual red tint
        else:
            brush = QBrush(QColor(0, 255, 0, 100))  # Green when not pressed
        painter.fillRect(middle_button_x, middle_button_y, middle_button_width, middle_button_height, brush)
        painter.setPen(QPen(QColor(0, 0, 0), 2))
        painter.drawRect(middle_button_x, middle_button_y, middle_button_width, middle_button_height)
        
        # Draw left button (more spread out, positioned lower)
        left_button_width = 25
        left_button_height = 45
        left_button_x = mouse_center_x - 35  # More spread out from center
        left_button_y = mouse_center_y - left_button_height // 2 + 5  # Slightly lower
        
        # Draw white background box first
        white_brush = QBrush(QColor(255, 255, 255, 200))  # Semi-transparent white background
        painter.fillRect(left_button_x, left_button_y, left_button_width, left_button_height, white_brush)
        
        if self.parent_window.mouse_button_alpha['left'] > 0:
            brush = QBrush(QColor(255, 0, 0, self.parent_window.mouse_button_alpha['left']))  # Gradual red tint
        else:
            brush = QBrush(QColor(0, 255, 0, 100))  # Green when not pressed
        painter.fillRect(left_button_x, left_button_y, left_button_width, left_button_height, brush)
        painter.setPen(QPen(QColor(0, 0, 0), 2))
        painter.drawRect(left_button_x, left_button_y, left_button_width, left_button_height)
        
        # Draw right button (more spread out, positioned lower)
        right_button_width = 25
        right_button_height = 45
        right_button_x = mouse_center_x + 10  # More spread out from center
        right_button_y = mouse_center_y - right_button_height // 2 + 5  # Slightly lower
        
        # Draw white background box first
        white_brush = QBrush(QColor(255, 255, 255, 200))  # Semi-transparent white background
        painter.fillRect(right_button_x, right_button_y, right_button_width, right_button_height, white_brush)
        
        if self.parent_window.mouse_button_alpha['right'] > 0:
            brush = QBrush(QColor(255, 0, 0, self.parent_window.mouse_button_alpha['right']))  # Gradual red tint
        else:
            brush = QBrush(QColor(0, 255, 0, 100))  # Green when not pressed
        painter.fillRect(right_button_x, right_button_y, right_button_width, right_button_height, brush)
        painter.setPen(QPen(QColor(0, 0, 0), 2))
        painter.drawRect(right_button_x, right_button_y, right_button_width, right_button_height)
        
        # Draw button labels with bold black text
        painter.setPen(QPen(QColor(0, 0, 0), 2))  # Thicker black pen
        font = QFont("Arial", 10, QFont.Bold)  # Bold font, larger size
        painter.setFont(font)
        
        # Left button label
        painter.drawText(left_button_x + 8, left_button_y + 28, "L")
        
        # Right button label
        painter.drawText(right_button_x + 8, right_button_y + 28, "R")
        
        # Middle button label (scroll wheel)
        painter.drawText(middle_button_x + 2, middle_button_y + 14, "M")
                
    def get_key_width(self, key):
        """Get the width for each individual key box based on text length"""
        # Calculate width based on text length
        text_length = len(str(key))
        base_width = self.parent_window.key_width
        
        # Special cases for very long text
        if key in ['Print', 'Scroll', 'Pause', 'PageUp', 'PageDown', 'Backspace', 'Caps', 'Enter', 'Shift', 'ShiftR']:
            return base_width * (1.5 + text_length * 0.1)
        elif key in ['Insert', 'Delete', 'Home', 'End', 'Left', 'Right', 'Up', 'Down']:
            return base_width * (1.2 + text_length * 0.1)
        elif key == 'Space':
            return base_width * 6
        elif key in ['Ctrl', 'CtrlR', 'Alt', 'AltR', 'Win', 'WinR', 'Menu']:
            return base_width * (1.2 + text_length * 0.1)
        elif key in ['F1', 'F2', 'F3', 'F4', 'F5', 'F6', 'F7', 'F8', 'F9', 'F10', 'F11', 'F12']:
            return base_width * 0.9
        elif key == 'Esc':
            return base_width * 0.9
        elif key == 'Tab':
            return base_width * 1.5
        elif key in ['NumLock', 'NumEnter']:
            return base_width * (1.3 + text_length * 0.1)
        elif key in ['Num0', 'Num1', 'Num2', 'Num3', 'Num4', 'Num5', 'Num6', 'Num7', 'Num8', 'Num9']:
            return base_width * 1.0
        elif key in ['Num/', 'Num*', 'Num-', 'Num+', 'Num.']:
            return base_width * 1.0
        else:
            # Regular keys - adjust based on text length
            return base_width * (1.0 + text_length * 0.05)


if __name__ == "__main__":
    try:
        print("Starting Mouse & Keyboard Tracker...")
        app = QApplication(sys.argv)
        window = MouseKeyboardTracker()
        window.show()
        print("Application started successfully!")
        sys.exit(app.exec_())
    except Exception as e:
        print(f"Error starting application: {e}")
        import traceback
        traceback.print_exc()
