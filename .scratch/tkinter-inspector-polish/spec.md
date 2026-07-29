Status: ready-for-agent

# Specification: Tkinter Inspector Performance, Type Safety & AST Polish

## Problem Statement

The initial refactor of `tkinter_inspector.py` solved basic command routing but introduced nested $O(N^2)$ AST re-traversals, coerced all control variable values (`IntVar`, `DoubleVar`, `BooleanVar`) to strings, failed on chained AST calls (e.g. `tk.Label(frame).pack()`), and lacked `FileNotFoundError`/`SyntaxError` handling in `main()`.

## Solution

Polish `scripts/tkinter_inspector.py` and `skills/diagnosing-tkinter-bugs/scripts/tkinter_inspector.py` to fix all code review findings:
1. Refactor `TkinterASTScanner` to use a single `ast.NodeVisitor` pass ($O(N)$).
2. Preserve native Python types (`int`, `float`, `bool`, `str`) for control variables in `inspect_widget()`.
3. Support chained AST calls and evaluate parent frame containers accurately in geometry manager conflict checks.
4. Add robust `try...except` handling for missing files or invalid syntax in `main()`.
5. Move imports to module top-level and annotate type hints cleanly (`List[Tuple[str, int]]`).

## User Stories

1. As a developer, I want `dump` to output typed values (`int`, `float`, `bool`) for `IntVar`, `DoubleVar`, and `BooleanVar` control variables, so that data inspection reflects real Python data types.
2. As an AI agent or developer, I want static AST scanning to run in $O(N)$ linear time without nested re-traversals, so that large Tkinter scripts scan quickly.
3. As a developer, I want chained widget statements (e.g. `tk.Label(frame).pack()`) to be correctly associated with their parent frames, avoiding false layout conflict reports.
4. As a developer, I want the CLI to report clear error messages for missing files or syntax errors instead of crashing with unhandled tracebacks.

## Implementation Decisions

- **Single-Pass AST Visitor**: Implement `TkinterASTVisitor(ast.NodeVisitor)` to collect widget parents, layout manager invocations, PhotoImage assignments, blocking calls, loop lambdas, and mainloop presence in a single pass.
- **Typed Control Variable Extraction**: In `inspect_widget()`, attempt to cast variable values to `int`, `float`, or `bool` based on value structure or Tcl variable types, preserving native JSON numeric/boolean types.
- **Chained AST Call Parsing**: In AST visitor, evaluate `ast.Call` nodes where `node.func.value` is an `ast.Call` (e.g. `tk.Button(frame).pack()`) by inspecting inner positional and keyword arguments for parent frame bindings.
- **Top-Level Imports & Type Annotations**: Move `import importlib.util` to the top of `tkinter_inspector.py` and update type hints to `List[Tuple[str, int]]`.

## Testing Decisions

- Test AST scanner against chained widget calls, PhotoImage attributes vs local variables, and time.sleep calls.
- Test `dump` against `StringVar`, `IntVar`, `DoubleVar`, and `BooleanVar` instances to verify JSON data types (`number`, `boolean`, `string`).
- Verify CLI error handling when non-existent files or invalid Python syntax files are passed.

## Out of Scope

- Remote GUI inspection servers.
- Multi-threaded Tkinter event loop wrappers.

## Further Notes

- Published to local issue tracker under `.scratch/tkinter-inspector-polish/spec.md`.
