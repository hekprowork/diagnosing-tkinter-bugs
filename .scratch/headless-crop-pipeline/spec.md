Status: ready-for-agent

# Specification: Simplified 2-Tier Headless Screenshot Pipeline with Auto-Smart Bounding Crop

## Problem Statement

The current screenshot implementation retains complex platform-specific C-extension/Win32/Quartz binding helpers (`_capture_macos`, `_capture_windows`), making the inspector codebase verbose (~120+ lines of platform code) and maintenance-heavy. Additionally, virtual display screenshots capture the entire 1024x768 virtual screen rather than automatically cropping to the Tkinter window's exact rendered geometry bounds.

## Solution

Refactor screenshotting into a **Simplified 2-Tier Pipeline with Auto-Smart Bounding Crop** per ADR 0003:
1. **Remove Platform Binding Bloat**: Remove `_capture_macos` (AppKit/Quartz) and `_capture_windows` (`win32gui`/`PrintWindow`).
2. **Simplified 2-Tier Pipeline**:
   - **Tier 1 (Headless Virtual Display)**: Active when `pyvirtualdisplay` / `Xvfb` is running. Reads image from the virtual framebuffer.
   - **Tier 2 (Fallback)**: Native PIL `ImageGrab` / `screencapture` if `Xvfb` / `pyvirtualdisplay` is absent.
3. **Auto-Smart Bounding Crop**: If a live `root` instance is available, inspect `root.winfo_rootx()`, `root.winfo_rooty()`, `root.winfo_width()`, and `root.winfo_height()`. If `width > 1` and `height > 1`, crop the captured image using PIL `img.crop((x, y, x + width, y + height))` before saving PNG. Otherwise, save the uncropped image.

## User Stories

1. As a developer debugging a Tkinter app, I want `dump target.py --screenshot out.png` to automatically crop the screenshot PNG to my Tkinter window's exact bounding box without extra configuration.
2. As a maintainer of the inspector, I want platform-specific Quartz/Win32 code removed so that the script is lightweight, cross-platform, and easy to maintain.
3. As an agent, I want the fallback path to remain robust (using standard PIL `ImageGrab` / `screencapture`) when `pyvirtualdisplay` is absent.

## Implementation Decisions

- **Remove Legacy Platform Helpers**: Delete `_capture_macos` and `_capture_windows` static methods from `TkinterRuntimeInspector`.
- **Auto-Smart Bounding Crop Helper**: Add `_crop_to_widget_geometry(img: PIL.Image.Image, root: Optional[tk.Tk]) -> PIL.Image.Image`:
  - If `root` is `None` or `not hasattr(root, "winfo_width")`, return `img`.
  - Query `x = root.winfo_rootx()`, `y = root.winfo_rooty()`, `w = root.winfo_width()`, `h = root.winfo_height()`.
  - If `w > 1` and `h > 1` and `x >= 0` and `y >= 0`: crop image with `img.crop((x, y, x + w, y + h))`.
  - Return cropped `img`.
- **Simplified `capture_window_screenshot`**:
  - Attempt PIL capture via `PIL.ImageGrab.grab()` or macOS `screencapture`.
  - Apply `_crop_to_widget_geometry(img, root)` if `root` is provided.
  - Save to `output_png_path`.

## Testing Decisions

- Test `_crop_to_widget_geometry()` logic with a live `tk.Tk()` instance (e.g. 200x150 geometry) to verify the output PIL Image size matches `(200, 150)`.
- Verify `dump target.py --screenshot out.png` succeeds and produces a cropped image.
- Verify removal of PyObjC/Win32 imports doesn't break CLI invocation.

## Out of Scope

- Native OS compositor bindings (AppKit/Quartz, win32gui).
- Hardcoded static crop bounding boxes (cropping is entirely dynamic based on `root.winfo_*`).

## Further Notes

- Published under `.scratch/headless-crop-pipeline/spec.md`.
- Governed by updated [ADR 0003](docs/adr/0003-headless-virtual-display-screenshot.md).
