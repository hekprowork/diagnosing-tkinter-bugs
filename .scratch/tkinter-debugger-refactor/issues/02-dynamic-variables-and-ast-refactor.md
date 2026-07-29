# 02 — Implement Dynamic Control Variable Extraction & Parent Frame AST Refactor

**What to build:** Extend `TkinterRuntimeInspector.inspect_widget()` to extract `.get()` values for `StringVar`, `IntVar`, `DoubleVar`, and `BooleanVar` control variables, and refactor `_check_geometry_managers` in `TkinterASTScanner` to group geometry manager calls by parent container frame.

**Blocked by:** 01 — Fix CLI Command Routing, Error Handling & Portable Paths

**Status:** resolved

- [x] `inspect_widget()` extracts values for associated `textvariable` / `variable` instances (`StringVar`, `IntVar`, `DoubleVar`, `BooleanVar`).
- [x] `_check_geometry_managers` in `TkinterASTScanner` correctly flags `pack` and `grid` mixing within the same parent frame container.
- [x] Bare `except:` blocks in `inspect_widget()` are updated with explicit exception logging.
