Status: ready-for-agent

# Specification: Browser-Like Headless Virtual Display Screenshot Architecture

## Problem Statement

While ADR 0002 added window-specific screenshotting via OS compositor APIs, it still requires an active OS window server and pops up visible desktop windows during inspection. Like browser agents (Playwright/Puppeteer), Python Tkinter debugging agent workflows need a 100% headless execution mode where Tkinter applications run and render entirely in memory without opening physical desktop windows, with support for UI settling delays (`--delay`).

## Solution

Implement Headless Virtual Display Screenshot Architecture per ADR 0003:
1. When `--screenshot` is passed to the `dump` command, automatically attempt to initialize a virtual X11 display context using `pyvirtualdisplay.Display(visible=False)`.
2. Support an optional `--delay <milliseconds>` flag on the `dump` command. Before capturing the screenshot, flush the Tkinter event loop (`root.update_idletasks()`, `root.update()`) and sleep for the specified duration to allow layout passes, timers, and async updates to finish.
3. If `pyvirtualdisplay` / `Xvfb` is unavailable on the host environment, print an actionable `pip install pyvirtualdisplay` / `xvfb` hint to stderr and fall back to native window-specific capture (ADR 0002).

## User Stories

1. As a developer running agent inspection on a headless CI server or SSH session, I want `dump target.py --screenshot out.png` to render and capture the application entirely in memory without requiring a physical monitor or popping up visible windows.
2. As a developer debugging a Tkinter app with animations or delayed UI loading, I want `dump target.py --screenshot out.png --delay 500` to wait 500ms while flushing the event loop before capturing, so that the screenshot reflects the settled state.
3. As a developer without `xvfb` installed, I want the inspector to output a clear installation hint on stderr and fall back to native window screenshotting without crashing.

## Implementation Decisions

- **Virtual Display Manager**: Add a `VirtualDisplayManager` helper class (or method on `TkinterRuntimeInspector`) that wraps `pyvirtualdisplay.Display(visible=False, size=(1024, 768))`.
- **Dependency Detection**: Use `importlib.util.find_spec("pyvirtualdisplay")` at runtime. If present, attempt to start the virtual display before spawning the Tkinter application; stop it in a `finally` block when done.
- **Event Loop Flushing with Delay**: Implement `flush_event_loop(root: tk.Tk, delay_ms: int = 0)` helper:
  - Call `root.update_idletasks()` and `root.update()`.
  - If `delay_ms > 0`, calculate end time (`time.time() + delay_ms / 1000.0`), and in a loop call `time.sleep(0.02)` followed by `root.update()` until the deadline is reached.
- **CLI Flag Addition**: Add `--delay` (type `int`, default `0`, metavar `MS`) option to the `dump` subcommand in `_build_arg_parser()`.

## Testing Decisions

- Test `_build_arg_parser()` with `--delay 500` to confirm argument parsing.
- Test `flush_event_loop()` with a timer-based widget (e.g. `root.after(100, update_text)`) to verify that `--delay 200` executes the callback before the dump/screenshot.
- Test fallback behavior when `pyvirtualdisplay` is mocked as unavailable.

## Out of Scope

- Headless support for static `scan` (static analysis doesn't run GUI windows).
- Selector waiting (`--wait-for`) — simple time delay (`--delay`) is implemented first.

## Further Notes

- Published under `.scratch/headless-screenshot/spec.md`.
- Governed by [ADR 0003](docs/adr/0003-headless-virtual-display-screenshot.md).
