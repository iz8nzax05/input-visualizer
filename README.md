# Input Visualizer

Input Visualizer is a Windows desktop tool that displays mouse and keyboard activity in real time.

## Preview

### Main View
![Input Visualizer Main](images/main.png)

### Demo
![Input Visualizer Demo](images/demo.gif)

## Key Features

- Live mouse trail mapped to the current screen ratio
- Keyboard activity overlay with per-key intensity
- Mouse button activity display (`L`, `M`, `R`)
- Dock controls for quick positioning:
  - `L`, `T`, `R`, `B`, `TL`, `TR`, `BL`, `BR`
- Session controls:
  - `Clear All` to reset visualization
  - `Close` to exit the application

## Quick Start

Run the prebuilt executable:

- `dist/MouseKeyboardTracker.exe`

No Python installation is required.

## Run From Source

```bash
pip install -r requirements.txt
python mouse_keyboard_tracker.py
```

## Requirements

- Windows 10 or Windows 11
- Python 3.10+ (source run only)

## Repository Notes

- Build artifacts are excluded by `.gitignore`.
