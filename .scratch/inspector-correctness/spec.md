Status: ready-for-agent

# Specification: Tkinter Inspector Correctness — Boolean/Negative-Int Casting & Attribute Target Tracking

## Problem Statement

Code review of commit `482cb10` revealed two correctness bugs remaining after the polish pass:

1. **Boolean & Negative Integer Type Casting** — `inspect_widget()` uses `str.isdigit()` to detect integers, which silently misclassifies negative integers (e.g. `"-5"`) as floats. It also matches `BooleanVar` by comparing raw Tcl string values to `"True"` / `"False"`, but Tcl represents booleans as `"0"` or `"1"` internally, causing `BooleanVar` values to be emitted as integers instead of JSON booleans.

2. **AST Attribute Target Assignment Tracking** — `visit_Assign` in `TkinterASTVisitor` only records widget parents when the assignment target is a plain `ast.Name` (e.g. `btn = tk.Button(frame)`). Class-based Tkinter apps commonly use attribute targets (e.g. `self.btn = tk.Button(self.frame)` and `self.frame = tk.Frame(self)`), causing all attribute-assigned widgets to fall back to the placeholder parent `"root"` and making geometry manager conflict detection unreliable for OOP-style apps.

## Solution

Fix both correctness bugs in `TkinterASTVisitor` and `TkinterRuntimeInspector.inspect_widget()`:

1. Replace `str.isdigit()` integer detection with a `try: int()` / `try: float()` approach that handles leading minus signs. Use `widget.tk.globalgetvar` Tcl type info (or a prefix try-order of `int` → `float` → `str`) so booleans emitted by Tcl as `"0"` / `"1"` are resolved by the Python-side `BooleanVar` check, not by string comparison alone.
2. Extend `visit_Assign` to also track `ast.Attribute` assignment targets, extracting the attribute name as a qualified key (e.g. `"self.btn"`) so that `_extract_parent_from_call` can match `self.frame` as a parent by attribute reference, and extend `_extract_parent_from_call` to handle `ast.Attribute` parent references (e.g. `self.frame`) in addition to `ast.Name`.

## User Stories

1. As a developer, I want `dump` to output `true`/`false` JSON booleans for `BooleanVar` control variables regardless of whether Tcl stores them as `"0"` / `"1"` or `"True"` / `"False"`, so that inspection data reflects Python semantics.
2. As a developer, I want `dump` to output negative integers (e.g. `-5`) as JSON integers for `IntVar` control variables, not as floats, so that the widget tree dump is type-accurate.
3. As a developer, I want static `scan` to correctly detect geometry manager conflicts in OOP-style Tkinter apps that assign widgets to instance attributes (`self.btn = tk.Button(self.frame)`), so that false-negative conflict reports do not mislead debugging.
4. As a developer, I want `_extract_parent_from_call` to resolve attribute-based parent references (e.g. `self.frame`) as well as plain name references (e.g. `frame`), so that chained attribute-parent calls are accurately grouped.

## Implementation Decisions

- **Type-Cast Order in `inspect_widget()`**: Attempt `int(raw_val)` first inside a `try` block, then `float(raw_val)`, then fall back to `str`. This naturally handles negative integers and all digit-only strings without relying on `str.isdigit()`. Tcl `BooleanVar` stores `"0"` / `"1"` — these will correctly become `int` via this flow. To distinguish `BooleanVar` from `IntVar` at dump time, introspect the Tcl variable type using `widget.tk.call("trace", "info", "variable", var_name, "write")` or simply check if the `cget` option was `"variable"` vs `"textvariable"` and use a `BooleanVar`-aware cast only when the variable name prefix is `"PY_VAR"` and `cget("variable")` exists. Simpler alternative: keep `try int()` / `try float()` but add explicit check `raw_val in ("0", "1", "True", "False")` for a boolean-variable option property (i.e. when the widget option is `"variable"` and the widget class is `Checkbutton` or `Radiobutton`).
- **Attribute Target Tracking in `visit_Assign`**: In the `visit_Assign` handler, check both `isinstance(target, ast.Name)` and `isinstance(target, ast.Attribute)`. For attribute targets, store the key as `f"{obj}.{attr}"` (e.g. `"self.btn"`) in `widget_parents`.
- **Attribute Parent Extraction in `_extract_parent_from_call`**: In `_extract_parent_from_call`, handle `ast.Attribute` in positional args and keyword values in addition to `ast.Name`, returning a string like `"self.frame"` so it can be looked up in `widget_parents`.
- **Geometry Conflict Grouping**: Conflicts continue to be grouped by parent key string; attribute-qualified keys (e.g. `"self.frame"`) are treated like any other parent key — no structural change needed to the conflict detection logic.
- **No change to public CLI interface**: `scan` and `dump` commands, JSON output schema, and file layout remain identical.

## Testing Decisions

- Test `inspect_widget()` against a live `BooleanVar` linked to a `Checkbutton` to confirm JSON value is `true` or `false`, not `0`/`1` or `"True"`/`"False"`.
- Test `inspect_widget()` against a live `IntVar` with value `-5` to confirm JSON value is the integer `-5`, not `-5.0`.
- Test `TkinterASTVisitor` against an OOP-style Tkinter app that assigns widgets to `self.btn` and `self.frame`, confirming geometry conflict reports group by the correct parent container.
- All tests use the existing CLI seam (`scan` and `dump` commands) rather than internal class APIs where possible.

## Out of Scope

- Full Tcl type introspection beyond `int` / `float` / `bool` / `str`.
- Deep-resolution of chained `self.parent.frame` multi-level attribute chains.
- Interactive automation methods (`invoke_button`, `type_into_entry`, `trigger_event`).

## Further Notes

- Published to local issue tracker under `.scratch/inspector-correctness/`.
- Correctness fixes only — no changes to SKILL.md or ADR required.
