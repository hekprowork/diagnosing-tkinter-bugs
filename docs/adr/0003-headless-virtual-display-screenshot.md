# ADR 0003 — Browser-Like Headless Virtual Display Screenshot Architecture

**Date:** 2026-07-29
**Status:** Accepted

## Context

Following ADR 0002 (window-specific screenshot capture), we investigated browser automation agent architectures (Playwright, Puppeteer, Chrome DevTools Protocol `Page.captureScreenshot`). Browser agents render pages into offscreen GPU/Viz framebuffers inside headless browser processes, bypassing the OS window compositor entirely and never creating visible desktop windows.

To replicate this browser-agent capability for Python Tkinter applications:
1. Applications must be able to run and render without creating visible windows on the user's physical desktop.
2. The agent must be able to wait for async UI events/animations to settle before grabbing pixels (`--delay`).

## Decision

Adopt a **Unified Headless Virtual Display Screenshot Architecture** (using `pyvirtualdisplay` / `Xvfb` backend with PIL Auto-Smart Cropping), superceding complex OS-specific compositor APIs (AppKit/Quartz and win32gui/PrintWindow):

1. **Automatic Headless Execution**: Whenever `--screenshot` is passed to `dump`, the inspector spawns a virtual X11 display buffer (`pyvirtualdisplay.Display(visible=False)`). The target Tkinter app connects to this virtual display (`DISPLAY=:99`), rendering purely in memory without popping up any window on the physical desktop.
2. **Auto-Smart Bounding Crop**: The skill automatically detects the window geometry via `root.winfo_rootx()`, `root.winfo_rooty()`, `root.winfo_width()`, and `root.winfo_height()`. If valid dimensions exist (`width > 1`, `height > 1`), it crops the captured virtual framebuffer to the exact window bounds automatically; otherwise, it returns the full virtual display image.
3. **Simplified 2-Tier Fallback**:
   - **Tier 1 (Headless)**: `pyvirtualdisplay` (`Xvfb`) + PIL Image capture + Auto-Smart Crop (no visible window).
   - **Tier 2 (Fallback)**: Standard PIL `ImageGrab` / `screencapture` fallback if `xvfb` or `pyvirtualdisplay` is absent.
   - Platform-specific binding code (macOS Quartz / Windows `PrintWindow`) is removed to ensure code maintainability.
4. **Settling Delay**: `--delay <ms>` (default: 0) flushes `root.update_idletasks()` and `root.update()` over the requested duration before capturing pixels.

## Consequences

- Tkinter screenshotting becomes 100% headless (like Playwright), working identically on headless CI servers, SSH sessions, and background agent loops.
- Eliminates 100+ lines of platform-specific C-extension / Win32 / Quartz binding code, improving inspector stability and testability.
- Auto-smart crop ensures crisp, window-only PNG artifacts without manual configuration.
- Requires `pyvirtualdisplay` (pip) and `xvfb` (system package) for headless mode; falls back gracefully to standard PIL capture if absent.
