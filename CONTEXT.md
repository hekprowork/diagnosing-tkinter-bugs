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
2. **Window Screenshot Snapshot**: Capturing visual PNG image artifacts of the running Tkinter window (using native Mac `screencapture` or PIL `ImageGrab`) to visually verify layout alignment, styling, and rendering correctness.

### Main Loop Blocking (主執行緒阻塞)
A state where long-running synchronous code runs directly on the Tkinter main GUI thread (`root.mainloop()`), causing the user interface to freeze or become unresponsive.

### Geometry Manager Conflict (佈局管理器衝突)
An invalid configuration where incompatible Tkinter geometry managers (such as `pack()` and `grid()`) are invoked on child widgets within the exact same parent container frame, causing infinite layout calculation loops or program hangs.
