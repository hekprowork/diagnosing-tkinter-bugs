# 03 — Windows Window-Specific Capture via PrintWindow

**What to build:** When `root` is provided and the platform is Windows, capture only the Tkinter window's pixels using `win32gui.PrintWindow` without requiring focus.

**Blocked by:** 01 — Signature Refactor

**Status:** resolved

- [x] Use `importlib.util.find_spec("win32gui")` to check dependency availability.
- [x] If absent, print to stderr: `"[tkinter_inspector] Window-specific capture requires: pip install pywin32\nFalling back to full-screen capture."` Then use PIL `ImageGrab`.
- [x] Get HWND: `hwnd = root.winfo_id()` (tkinter returns HWND directly on Windows).
- [x] Capture via `win32gui` + `win32ui` + `ctypes.windll.user32.PrintWindow(hwnd, saveDC.GetSafeHdc(), 0)`.
- [x] Convert bitmap to PIL Image, save as PNG to `output_png_path`.
- [x] Return `True` if file exists, `False` otherwise.
