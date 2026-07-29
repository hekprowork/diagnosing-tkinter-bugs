# ADR 0002 — Window-Specific Screenshot Capture Strategy

**Date:** 2026-07-29
**Status:** Accepted

## Context

The `capture_window_screenshot()` function in `TkinterRuntimeInspector` originally used `screencapture -x` (macOS) or PIL `ImageGrab.grab()` (fallback), both of which capture the **entire screen**. If another window is in front of the Tkinter target window, the screenshot contains the wrong content. During a debugging session the agent cannot reliably guarantee window stacking order.

The question: how do we capture only the Tkinter window's pixels without requiring it to be the foreground window?

Three alternatives were evaluated:

| Option | Mechanism | Requires foreground? |
|---|---|---|
| A — lift + topmost | `root.lift()` + `root.attributes("-topmost", True)` before screenshotting | Yes — may still race on slow systems |
| B — Region crop | `PIL.ImageGrab.grab(bbox=winfo_rootx/y/width/height)` | Yes — occluded pixels show the occluding window |
| C — Window-specific capture | OS compositor/window-system API keyed on native window handle | **No** |

## Decision

Use **Option C — Window-Specific Screenshot Capture** with platform-specific backends:

- **macOS**: `pyobjc-framework-AppKit` bridges `root.winfo_id()` (NSView) → `NSWindow.windowNumber()` (CGWindowID). `pyobjc-framework-Quartz` calls `CGWindowListCreateImage(kCGWindowListOptionIncludingWindow, window_id, kCGWindowImageDefault)` which composites from the GPU framebuffer — no foreground required.
- **Windows**: `root.winfo_id()` returns the HWND directly. `win32gui.PrintWindow(hwnd, dc, 0)` sends `WM_PRINT` to the window and renders it into a memory bitmap without stealing focus.
- **Linux / X11**: `xwd -id <xid>` is theoretically available but its reliability is window-manager-dependent (many WMs do not maintain off-screen backing stores). Falls back to full-screen PIL `ImageGrab`.

## API Contract

```python
def capture_window_screenshot(
    output_png_path: str,
    root: Optional[tk.Tk] = None,
) -> bool:
    ...
```

- `root=None` preserves backward compatibility and triggers full-screen PIL fallback.
- If a platform-specific dependency (`pyobjc-framework-Quartz`, `pywin32`) is absent, a `pip install` hint is printed to stderr and the function falls back to full-screen PIL `ImageGrab`.

## CLI Integration

The `dump` subcommand gains an optional `--screenshot <output.png>` flag. Without the flag behaviour is unchanged.

## Consequences

- macOS and Windows debugging sessions can now capture the Tkinter window even when it is behind other windows, making automated visual regression checks reliable.
- Two optional pip dependencies are introduced (`pyobjc-framework-Quartz pyobjc-framework-AppKit` on macOS; `pywin32` on Windows). They are optional — absence degrades gracefully.
- Linux users receive a clear stderr message directing them to install PIL or move to a platform with a supported backend.
- `CGWindowListCreateImage` is a legacy macOS API (deprecated in favour of ScreenCaptureKit on macOS 15+). This is acceptable for a developer debugging tool targeting broad macOS compatibility.
