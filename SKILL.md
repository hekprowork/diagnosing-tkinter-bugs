---
name: diagnosing-tkinter-bugs
description: Diagnose, debug, and troubleshoot Python Tkinter GUI applications. Covers static anti-pattern scanning, runtime traceback analysis, widget hierarchy DOM dump, visual screenshot inspection, application state observability harness, and interactive GUI automation (button clicking & event simulation). Use when diagnosing Tkinter bugs, layout errors, un-responsive main loops, or using Tkinter GUI as an automated test harness.
---

# Diagnosing Tkinter Bugs & GUI Observability Harness

This skill provides a systematic 6-phase workflow to diagnose Python Tkinter GUI application errors, layout bugs, event loop deadlocks, and internal application state anomalies.

---

## 6-Phase Diagnostic Workflow

```mermaid
flowchart TD
    A["Phase 1: Static AST Anti-Pattern Scan"] --> B["Phase 2: Traceback & Event Loop Analysis"]
    B --> C["Phase 3: Widget Hierarchy & Geometry Dump"]
    C --> D["Phase 4: Visual UI Snapshot Inspection"]
    D --> E["Phase 5: GUI State Observability Harness"]
    E --> F["Phase 6: Interactive GUI Automation"]
```

---

### Phase 1: Static AST Anti-Pattern Scan

Run the built-in inspector script to detect code-level bugs before launching the app:

```bash
python3 skills/diagnosing-tkinter-bugs/scripts/tkinter_inspector.py scan <path_to_tkinter_app.py>
```

#### Key Anti-Patterns Checked:
1. **Geometry Manager Conflict (`GEOMETRY_MANAGER_CONFLICT`)**:
   Mixing `pack()` and `grid()` inside the exact same parent container frame causes infinite layout calculation hangs.
2. **PhotoImage Reference Loss (`PHOTOIMAGE_GC_WARNING`)**:
   Assigning `PhotoImage` to a local variable causes Python's Garbage Collector to delete the image object, leaving images invisible/blank.
   - *Fix*: Store image on an attribute: `self.img = PhotoImage(...)` or `widget.image = img`.
3. **Main Loop Blocking (`MAIN_THREAD_BLOCKING`)**:
   Calling `time.sleep()` or synchronous network/I/O requests directly on the GUI thread freezes `root.mainloop()`.
   - *Fix*: Use `widget.after(ms, callback)` or `threading.Thread(target=...).start()`.
4. **Loop Lambda Closure Capture (`LOOP_LAMBDA_CLOSURE_BUG`)**:
   Using `command=lambda: func(i)` in a `for` loop without default argument capture (`lambda i=i: func(i)`) causes all buttons to reference the final loop index.
5. **Missing Event Loop (`MISSING_MAINLOOP`)**:
   Forgetting `root.mainloop()` at the end of execution.

---

### Phase 2: Traceback & Event Loop Analysis

When an exception occurs during runtime:
1. Extract full un-truncated python traceback logs.
2. Check if the error occurred inside a Tkinter callback (e.g. `_tkinter.TclError`).
3. Common TclErrors:
   - `cannot use geometry manager grid inside . which already has slaves managed by pack` -> Separate container frames.
   - `image "pyimageN" doesn't exist` -> Multiple `tk.Tk()` roots instantiated. Use `tk.Toplevel()` instead of secondary `tk.Tk()`.

---

### Phase 3: Widget Hierarchy & Geometry Tree Dump

Inspect the runtime layout metrics of all widgets:
- Dump `winfo_children()` recursively via `python3 skills/diagnosing-tkinter-bugs/scripts/tkinter_inspector.py dump <app.py>`.
- Check `winfo_geometry()`, `winfo_x()`, `winfo_y()`, `winfo_width()`, `winfo_height()`.
- Extract `StringVar`, `IntVar`, `DoubleVar` values via `variables`.
- Check visibility via `winfo_viewable()`.
- Identify widgets with `width=0` or `height=0` (clipped or hidden).

---

### Phase 4: Visual UI Snapshot Inspection

Capture visual screenshot artifacts of the running Tkinter window across OS platforms (using native macOS `screencapture` or cross-platform Pillow `ImageGrab` on Windows/Linux):

```bash
# macOS Native
screencapture -x /tmp/tkinter_snapshot.png

# Windows / Linux (via Pillow ImageGrab fallback in tkinter_inspector.py)
python3 -c "from PIL import ImageGrab; ImageGrab.grab().save('/tmp/tkinter_snapshot.png')"
```

View the generated PNG artifact to inspect:
- Unexpected element clipping or text truncation.
- Incorrect widget colors, font sizes, or alignment.
- Overlapping elements or missing icons/images.

---

### Phase 5: GUI State Observability Harness (DOM / State Inspector)

Even when the bug is **not** in Tkinter itself (e.g. business logic calculations, backend API data, state machine transitions), use the GUI as an Observability Harness:

1. **Control Variable Extraction**: Read dynamic `StringVar`, `IntVar`, `DoubleVar` values via `.get()`.
2. **Widget State Inspection**: Verify if interactive controls are in `state='disabled'`, `state='normal'`, or `state='readonly'`.
3. **Form Text Verification**: Read `Entry.get()` or `Text.get('1.0', 'end-1c')` to verify data binding.
4. **Cross-Check**: Compare GUI displayed values with expected backend state to isolate whether bugs are data pipeline errors or rendering errors.

---

### Phase 6: Interactive GUI Automation (Event Simulation)

Programmatically launch and interact with the Tkinter application:

1. **Simulate Button Clicks**: Call `TkinterRuntimeInspector.invoke_button(button, root)` to trigger `button.invoke()` and flush the event loop via `root.update()`.
2. **Simulate Form Entry**: Call `TkinterRuntimeInspector.type_into_entry(entry, "text", root)` to input test data into form fields.
3. **Generate Custom Events**: Call `TkinterRuntimeInspector.trigger_event(widget, "<Return>", root)` to trigger event callbacks.
4. **Before/After Diff**: Record DOM state & screenshot snapshots before and after interactions to verify state transitions and UI responsiveness.

---

## Example Quick Reference

| Issue Symptom | Root Cause | Solution |
| :--- | :--- | :--- |
| Program freezes / Not responding | Synchronous blocking call on GUI thread | Replace `time.sleep` with `root.after()` or `threading.Thread` |
| Window opens and instantly closes | Missing `root.mainloop()` | Append `root.mainloop()` at script entry point |
| App hangs infinitely without rendering | Mixed `pack()` & `grid()` in same frame | Wrap widgets in separate `Frame` containers per layout manager |
| Images fail to display / transparent | `PhotoImage` garbage collected | Keep reference: `label.image = photo` |
| Multiple Tk root errors | Creating multiple `tk.Tk()` instances | Use `tk.Toplevel()` for dialogs & sub-windows |
