# 02 — Native Control Variable Typing, CLI Exception Safety & PEP 8 Cleanup

**What to build:** Extend `inspect_widget()` to preserve native JSON types (`int`, `float`, `bool`, `str`) for `IntVar`, `DoubleVar`, `BooleanVar`, and `StringVar`, add `try...except` handling in `main()` for `FileNotFoundError` and `SyntaxError`, and move `importlib.util` to top-level imports.

**Blocked by:** 01 — Single-Pass O(N) AST Visitor & Chained Call Resolution

**Status:** resolved

- [x] `inspect_widget()` extracts control variables with native JSON types (`int`, `float`, `bool`, `str`).
- [x] `main()` handles `FileNotFoundError` and `SyntaxError` with clean user-facing error messages.
- [x] `importlib.util` is moved to module top-level and type hints use `List[Tuple[str, int]]`.
