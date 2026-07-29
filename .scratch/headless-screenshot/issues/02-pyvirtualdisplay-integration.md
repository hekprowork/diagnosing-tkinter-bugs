# 02 — PyVirtualDisplay Headless Integration & Fallback

**What to build:** When `--screenshot` is passed to `dump`, automatically attempt to initialize a `pyvirtualdisplay.Display(visible=False)` before module execution. If unavailable, output a stderr hint and fall back to native screenshotting.

**Blocked by:** 01 — Add --delay CLI Flag

**Status:** resolved

- [x] Implement `VirtualDisplayContext` context manager that safely attempts `pyvirtualdisplay.Display(visible=False, size=(1024, 768)).start()` and ensures `.stop()` on exit.
- [x] If `pyvirtualdisplay` or `Xvfb` is missing, log actionable stderr message: `"[tkinter_inspector] Headless virtual display requires: pip install pyvirtualdisplay and system package xvfb. Falling back to native display mode."`
- [x] Wrap `dump` module execution within `VirtualDisplayContext()` when `--screenshot` is requested.
- [x] Verify: graceful fallback when `pyvirtualdisplay` is missing (no crash, stderr message printed, native screenshot attempted).
