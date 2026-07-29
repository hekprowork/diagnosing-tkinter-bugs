# 01 — Refactor `capture_window_screenshot` to Accept Optional `root` Parameter

**What to build:** The function signature changes from `capture_window_screenshot(output_png_path)` to `capture_window_screenshot(output_png_path, root=None)`. When `root` is `None` the behaviour is exactly as before. All existing callers continue to work without any changes.

**Blocked by:** None — can start immediately.

**Status:** resolved

- [x] Update signature: `capture_window_screenshot(output_png_path: str, root: Optional[tk.Tk] = None) -> bool`
- [x] Existing full-screen path (macOS `screencapture -x`, PIL `ImageGrab`) is preserved unchanged when `root=None`.
- [x] Docstring updated to describe new parameter and platform behaviour table.
- [x] Verify: calling with only `output_png_path` still produces a PNG on the current platform.
