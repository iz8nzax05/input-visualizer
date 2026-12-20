# Input Visualizer

A Windows desktop tool that shows your mouse and keyboard activity in real time: a live mouse
trail, a keyboard overlay that lights up per key the harder or longer it's held, and mouse
button state for left, middle, and right clicks.

![Input Visualizer Main](images/main.png)
![Input Visualizer Demo](images/demo.gif)

It docks to any screen edge or corner (L, T, R, B, TL, TR, BL, BR), with Clear All and Close
buttons alongside it.

Run the prebuilt `dist/MouseKeyboardTracker.exe`, no Python needed. To run from source
(Python 3.10+, Windows 10/11):

```bash
pip install -r requirements.txt
python mouse_keyboard_tracker.py
```
