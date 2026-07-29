# 01 — Fix Boolean & Negative Integer Casting in `inspect_widget()`

**What to build:** `dump` outputs correct JSON types for all Tkinter control variables.  
`BooleanVar` values (`"0"`, `"1"`, `"True"`, `"False"`) appear as JSON `true`/`false`.  
`IntVar` values including negative integers (e.g. `-5`) appear as JSON integers, not floats.  
`DoubleVar` values appear as JSON numbers.  
`StringVar` values appear as JSON strings.

**Blocked by:** None — can start immediately.

**Status:** resolved

- [x] Replace `str.isdigit()` integer detection with `try: int(raw_val)` followed by `try: float(raw_val)` to handle negative integers and all digit strings correctly.
- [x] Add widget-class-aware boolean detection: when the option is `"variable"` and the widget class is `Checkbutton` or `Radiobutton`, attempt `bool(int(raw_val))` for Tcl `"0"` / `"1"` values and compare `raw_val in ("True", "False")` for the text-boolean form.
- [x] Verify with a live `BooleanVar(value=True)` linked to a `Checkbutton` that the dump emits `true`.
- [x] Verify with a live `IntVar(value=-5)` that the dump emits `-5` (integer, not float).
