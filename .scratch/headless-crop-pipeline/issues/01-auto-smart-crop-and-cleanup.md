# 01 — Remove Platform Binding Helpers & Implement Auto-Smart Bounding Crop

**What to build:** Remove `_capture_macos` and `_capture_windows` static methods. Implement `_crop_to_widget_geometry(img, root)` to dynamically crop screenshots to `root` window bounds (`winfo_rootx`, `winfo_rooty`, `winfo_width`, `winfo_height`).

**Blocked by:** None — can start immediately.

**Status:** resolved

- [x] Remove `_capture_macos` and `_capture_windows` from `TkinterRuntimeInspector`.
- [x] Implement `_crop_to_widget_geometry(img, root)` helper that extracts `root` geometry and crops the PIL Image if `width > 1` and `height > 1`.
- [x] Simplify `capture_window_screenshot(output_png_path, root=None)` to use standard PIL capture + auto-smart crop.
- [x] Verify: testing `dump --screenshot out.png` crops PNG output to exact window bounds (`300x200` verified in test).
- [x] Verify: script runs cleanly without any PyObjC or Win32 imports.
