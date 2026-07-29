# 01 — Add `--delay` CLI Flag to `dump` Subcommand & Event Loop Flushing

**What to build:** The `dump` subcommand accepts `--delay <MS>` (default 0). Before extracting the widget tree or taking a screenshot, the inspector flushes the Tkinter event loop over the requested delay duration so that pending timers (`root.after()`) and layout updates settle.

**Blocked by:** None — can start immediately.

**Status:** resolved

- [x] Add `--delay` (`type=int`, `default=0`, `metavar="MS"`) to `dump` parser in `_build_arg_parser()`.
- [x] Implement `flush_event_loop(root: tk.Tk, delay_ms: int = 0)` helper in `TkinterRuntimeInspector`.
- [x] In `dump` execution path, call `flush_event_loop(root, args.delay)` before dumping widget tree and capturing screenshot.
- [x] Verify: a Tkinter app with `root.after(100, change_label)` updates label text when called with `--delay 200`.
