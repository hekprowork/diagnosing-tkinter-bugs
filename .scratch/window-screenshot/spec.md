Status: ready-for-agent

# Specification: Window-Specific Screenshot Capture

## Problem Statement

The current `capture_window_screenshot()` captures the **entire screen** using `screencapture -x` or PIL `ImageGrab.grab()`. If another window is in front of the target Tkinter window during a debugging session, the screenshot contains the wrong pixels. The agent cannot reliably guarantee window stacking order during automated inspection.

## Solution

Replace the full-screen capture strategy with **Window-Specific Screenshot Capture** per ADR 0002: use the OS compositor or window system API keyed on the native window handle (`root.winfo_id()`) so the Tkinter window's pixels are captured directly without requiring it to be the foreground window.

Platform strategy:
- **macOS**: `pyobjc-framework-AppKit` (NSView → `windowNumber()` CGWindowID) + `pyobjc-framework-Quartz` (`CGWindowListCreateImage`)
- **Windows**: `pywin32` (`PrintWindow(hwnd, dc, 0)`)
- **Linux**: PIL `ImageGrab` full-screen fallback (xwd unreliable across WMs)

When a platform-specific dependency is absent, print a `pip install` hint to stderr and fallback to full-screen PIL capture.

Add `--screenshot <output.png>` as an optional flag to the `dump` CLI subcommand.

## User Stories

1. As a developer debugging a Tkinter app, I want `dump --screenshot out.png` to capture only my Tkinter window's pixels so that the screenshot is correct even when other windows are in front.
2. As a macOS developer, I want the screenshot to use `CGWindowListCreateImage` keyed on the window's CGWindowID so that the window does not need to be raised or focused.
3. As a Windows developer, I want the screenshot to use `PrintWindow` so that the window content is captured even when minimised or occluded.
4. As a Linux developer, I want a clear stderr message explaining why full-screen fallback is being used and what I can install to improve it.
5. As an agent, I want `capture_window_screenshot(output_png_path, root=None)` to remain backward-compatible so that existing callers passing only a path still work.
6. As a developer, I want missing optional dependencies to degrade gracefully with an actionable `pip install` message on stderr, not a crash.

## Implementation Decisions

- **API signature**: `capture_window_screenshot(output_png_path: str, root: Optional[tk.Tk] = None) -> bool`. When `root` is `None`, behaviour is identical to current (full-screen PIL).
- **macOS window handle bridge**: `root.winfo_id()` returns the NSView pointer (integer). Use `AppKit.NSApp.windows()` to iterate NSWindow objects and match by comparing `nswindow.contentView().isa` pointer or match `nswindow.windowNumber()` against `CGWindowListCopyWindowInfo` — simpler: iterate `NSApp.windows()`, call `.contentView()` on each, compare its `objc_id` to `root.winfo_id()`. The matching NSWindow's `.windowNumber()` is the CGWindowID.
- **macOS capture**: `Quartz.CGWindowListCreateImage(Quartz.CGRectNull, Quartz.kCGWindowListOptionIncludingWindow, cg_window_id, Quartz.kCGWindowImageDefault)` returns a `CGImageRef`. Convert via `AppKit.NSBitmapImageRep.alloc().initWithCGImage_()` → PNG data → write to file.
- **Windows capture**: `root.winfo_id()` returns the HWND. Use `win32gui` + `win32ui` + `ctypes.windll.user32.PrintWindow` to render window into a DC, convert to PIL Image, save PNG.
- **Linux**: No window-specific capture. Print to stderr: `"Window-specific capture not available on Linux/X11. Install Pillow for full-screen fallback. For true window-specific capture, run under Xvfb."` Then use PIL `ImageGrab`.
- **Dependency detection**: Use `importlib.util.find_spec()` to detect `AppKit`, `Quartz`, `win32gui` availability at call time — no import at module top.
- **CLI change**: `dump` subcommand gains `--screenshot <path>` via `argparse`. After the JSON widget tree is printed, if `--screenshot` is given, call `capture_window_screenshot(path, root=root)`.

## Testing Decisions

- Test `capture_window_screenshot` with `root=None` — should behave identically to current (full-screen PIL or screencapture).
- Test CLI: `python3 tkinter_inspector.py dump <file.py> --screenshot /tmp/out.png` — verify PNG is created.
- On macOS: verify PNG dimensions match `root.winfo_width()` × `root.winfo_height()`.
- Test graceful fallback: mock `importlib.util.find_spec("AppKit")` returning `None`, verify stderr contains `pip install` hint and function still returns `True` (full-screen fallback).

## Out of Scope

- Linux `xwd` integration.
- ScreenCaptureKit (macOS 15+ replacement for CGWindowListCreateImage).
- Screenshot during `scan` (static analysis) — screenshot only makes sense with a live window (`dump`).

## Further Notes

- Published to local issue tracker under `.scratch/window-screenshot/`.
- Governed by [ADR 0002](docs/adr/0002-window-specific-screenshot-capture.md).
