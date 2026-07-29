# ADR 0001: Architecture of diagnosing-tkinter-bugs Skill

## Status
Accepted

## Context
Tkinter GUI applications in Python suffer from unique categories of bugs, including:
1. Main event loop thread blocking.
2. Incompatible geometry manager mixing (`pack` vs `grid`).
3. Invisible or zero-size widgets (`winfo_geometry`).
4. Image garbage collection issues (`PhotoImage` reference loss).
5. Visual layout misalignment or clipping.

We need a structured, reproducible mechanism to diagnose these issues quickly and automatically.

## Decision
We will create a specialized agent skill named `diagnosing-tkinter-bugs` located at `/Users/hekote/.gemini/config/skills/diagnosing-tkinter-bugs/`.

The skill architecture includes:
1. **`SKILL.md`**: Systematic 6-phase diagnosis loop (Static anti-pattern check -> Runtime traceback analysis -> Widget hierarchy dump -> Visual snapshot verification -> State & Variable Observability harness -> Interactive GUI Automation).
2. **`scripts/tkinter_inspector.py`**: A Python helper script capable of inspecting running/imported Tkinter code, extracting full widget trees (geometry, grid/pack configuration, visibility, `StringVar`/`IntVar` variable values, widget text contents, disabled/enabled states), detecting anti-patterns, taking window screenshot snapshots on macOS, and simulating GUI interactions (e.g. `button.invoke()`, `event_generate()`, `entry.insert()`).

## Consequences
- Agents can run `diagnosing-tkinter-bugs` whenever diagnosing a Tkinter application, using GUI state as an observability harness, OR driving automated interactive GUI tests (clicking buttons, filling forms, and capturing before/after DOM state & screenshots).
- The inspector script provides a complete DOM-like tree inspect mechanism and event simulator, allowing developers and agents to interactively test application state transitions.
