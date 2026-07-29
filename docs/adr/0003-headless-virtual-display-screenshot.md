# ADR 0003 — Browser-Like Headless Virtual Display Screenshot Architecture

**Date:** 2026-07-29
**Status:** Accepted

## Context

Following ADR 0002 (window-specific screenshot capture), we investigated browser automation agent architectures (Playwright, Puppeteer, Chrome DevTools Protocol `Page.captureScreenshot`). Browser agents render pages into offscreen GPU/Viz framebuffers inside headless browser processes, bypassing the OS window compositor entirely and never creating visible desktop windows.

To replicate this browser-agent capability for Python Tkinter applications:
1. Applications must be able to run and render without creating visible windows on the user's physical desktop.
2. The agent must be able to wait for async UI events/animations to settle before grabbing pixels (`--delay`).

## Decision

Adopt **Headless Virtual Display Screenshot Architecture** (using `pyvirtualdisplay` / `Xvfb` backend):

1. **Automatic Headless Mode**: Whenever `--screenshot` is passed to the `dump` command, the inspector automatically spawns a virtual X11 display buffer (`pyvirtualdisplay.Display(visible=False)`). The target Tkinter app connects to this virtual display (`DISPLAY=:99`), rendering purely in memory without popping up any window on the physical desktop.
2. **Settling Delay**: Add a `--delay <ms>` option (default: 0). Before taking the screenshot, the inspector runs `root.update_idletasks()` and `root.update()` periodically while sleeping for specified milliseconds to allow layout passes, timers, and async updates to finish.
3. **Graceful Fallback**: If `pyvirtualdisplay` / `Xvfb` is not installed on the system, print an actionable warning to stderr (`pip install pyvirtualdisplay`, `apt install xvfb`) and fall back to native Window-Specific / PIL screenshot (ADR 0002).

## Consequences

- Tkinter screenshotting becomes 100% headless (like Playwright), working identically on headless CI servers, SSH sessions, and background agent loops.
- No OS windows pop up or steal focus during agent inspection.
- Requires `pyvirtualdisplay` (pip) and `xvfb` (system package) on systems where headless rendering is desired. Absence falls back gracefully to ADR 0002.
