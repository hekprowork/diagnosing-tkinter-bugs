# 02 — macOS Window-Specific Capture via Quartz + AppKit

**What to build:** When `root` is provided and the platform is macOS, capture only the Tkinter window's pixels using `CGWindowListCreateImage`. No need for the window to be in the foreground.

**Blocked by:** 01 — Signature Refactor

**Status:** resolved

- [x] Use `importlib.util.find_spec("AppKit")` and `importlib.util.find_spec("Quartz")` to check dependency availability at call time.
- [x] If either is absent, print to stderr: install hint. Then proceed with existing full-screen path.
- [x] Bridge: iterate `AppKit.NSApp.windows()`, find NSWindow matching `root.winfo_id()`, call `.windowNumber()`.
- [x] Capture: `Quartz.CGWindowListCreateImage(...)` with `kCGWindowListOptionIncludingWindow`.
- [x] Convert `CGImageRef` → PNG bytes via `NSBitmapImageRep` → write to `output_png_path`.
- [x] Return `True` if file exists after write, `False` otherwise.
- [x] Fallback path verified via stderr message on macOS without pyobjc installed.
