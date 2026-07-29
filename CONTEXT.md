# Context: Tkinter Debugging Skill

This document defines the ubiquitous language and domain model for the Tkinter Debugging Skill.

## Glossary

### Tkinter Debugger Skill
A specialized agent skill designed to systematically diagnose, troubleshoot, and fix issues in Python `tkinter` GUI applications. It covers static anti-pattern scanning, runtime traceback diagnosis, thread-safety analysis, visual UI inspection, and application state observability.

### GUI Observability Harness (Tkinter 觀測儀)
The capability to treat the Tkinter widget hierarchy like a GUI DOM inspector. Even when the bug lies in business logic or data pipelines rather than Tkinter itself, the inspector reads dynamic Tkinter control variables (`StringVar`, `IntVar`, `DoubleVar`), widget text contents, element states (`disabled`/`normal`), and active events to inspect and trace application state transitions.

### Interactive GUI Automation (GUI 自動化互動測試)
The capability of the inspector harness to programmatically drive a Tkinter application, trigger UI events (such as calling `button.invoke()`, `entry.insert()`, or `widget.event_generate()`), flush the Tkinter event loop (`root.update()`), and record DOM state changes & screenshot snapshots before and after the simulated user interactions.

### Visual UI Debugging (畫面診斷)
The process of inspecting and validating the rendered visual layout of a Tkinter application using a hybrid technique:
1. **Geometry Tree Dump**: Extracting hierarchical widget metrics via `winfo_children()`, `winfo_geometry()`, `winfo_viewable()`, `pack_info()`, and `grid_info()`.
2. **Window Screenshot Snapshot**: Capturing a visual PNG image artifact of the running Tkinter window to visually verify layout alignment, styling, and rendering correctness. See _Window-Specific Screenshot Capture_.

### Window-Specific Screenshot Capture (視窗指定截圖)
A screenshot strategy that captures **only the target Tkinter window's pixels** by using the OS compositor or window system directly, without requiring the window to be in the foreground. The native window handle is obtained from `root.winfo_id()`. Platform behaviour:
- **macOS**: Uses `pyobjc-framework-AppKit` to walk NSView → NSWindow → `windowNumber()` (CGWindowID), then `pyobjc-framework-Quartz` `CGWindowListCreateImage` to composite the window from the GPU.
- **Windows**: Uses `pywin32` `PrintWindow(hwnd)` to send `WM_PRINT` to the window, rendering it into a bitmap without focus.
- **Linux / X11**: Falls back to full-screen PIL `ImageGrab` because `xwd -id` reliability is window-manager-dependent and cannot be guaranteed.

### Headless Virtual Display Screenshot (Headless 虛擬顯示器截圖)
A browser-like headless screenshot architecture (inspired by Playwright / Chrome DevTools Protocol). The Tkinter application is spawned inside a virtual X11 framebuffer (`pyvirtualdisplay` / `Xvfb`). The application renders entirely in memory without creating any visible OS window on the physical monitor. Pixels are read directly from the virtual framebuffer after an optional event-loop delay (`--delay`), and automatically cropped to the window bounds (`root.winfo_geometry()`) if valid geometry is present.

### Main Loop Blocking (主執行緒阻塞)
A state where long-running synchronous code runs directly on the Tkinter main GUI thread (`root.mainloop()`), causing the user interface to freeze or become unresponsive.

### Geometry Manager Conflict (佈局管理器衝突)
An invalid configuration where incompatible Tkinter geometry managers (such as `pack()` and `grid()`) are invoked on child widgets within the exact same parent container frame, causing infinite layout calculation loops or program hangs.
