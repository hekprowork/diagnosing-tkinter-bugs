# 01 — Single-Pass O(N) AST Visitor & Chained Call Resolution

**What to build:** Refactor `TkinterASTScanner` to use a single-pass `ast.NodeVisitor` ($O(N)$) to eliminate nested AST re-traversals, and parse chained widget expressions (e.g. `tk.Label(frame).pack()`) to accurately associate parent container frames in geometry manager conflict checks.

**Blocked by:** None — can start immediately.

**Status:** resolved

- [x] `TkinterASTScanner` utilizes a single-pass `ast.NodeVisitor` ($O(N)$) instead of nested `ast.walk()` loops.
- [x] Chained widget instantiation calls (e.g. `tk.Button(frame).pack()`) are correctly parsed to inspect positional and keyword arguments for parent frame bindings.
- [x] Geometry manager conflicts between sibling widgets inside the same parent container are accurately flagged.
