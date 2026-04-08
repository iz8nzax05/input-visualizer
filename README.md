# Input Visualizer

Real-time mouse and keyboard visualizer. Shows your mouse trail scaled to your actual screen, and a full keyboard layout where every key gradually turns red the more it's pressed and held.

---

## How it works

**Input capture** — uses Windows low-level hooks (`SetWindowsHookExW` with `WH_MOUSE_LL` and `WH_KEYBOARD_LL`) to intercept all input system-wide, including when the app is not in focus. Falls back to pynput if the hooks fail to install.

```python
self.hook_mouse = ctypes.windll.user32.SetWindowsHookExW(
    WH_MOUSE_LL, HOOKPROC(self.mouse_hook_proc), ...)
```

**Mouse trail** — positions are stored in a `deque(maxlen=10000)`. The display area is scaled to match your actual screen's aspect ratio, so the trail looks like a miniature version of your real mouse movement.

**Key tinting** — each key on the layout tracks its own red tint value:
- Each press adds `+5` alpha
- Every 50ms while the key is held, adds `+3` alpha
- Tint never fades — it accumulates until you hit **Clear All**

This means keys you spam look bright red, keys you hold gradually deepen, and rarely-touched keys stay green.

---

## Controls

| Input | Action |
|---|---|
| **Clear All** button | Reset all trail and key tint data |
| **Close** button | Exit the app |

Mouse buttons (L/M/R) are shown as a diagram and also accumulate tint.

---

## Running it

```bash
pip install PyQt5 pynput
python mouse_keyboard_tracker.py
```

Windows only — uses Windows API hooks directly.

**830 lines**, single file.
