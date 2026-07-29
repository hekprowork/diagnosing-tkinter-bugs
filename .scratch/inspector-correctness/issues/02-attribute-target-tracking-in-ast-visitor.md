# 02 — Extend AST Visitor to Track `ast.Attribute` Assignment Targets & Parents

**What to build:** `scan` correctly detects geometry manager conflicts in OOP-style Tkinter apps.  
Widget assignments of the form `self.btn = tk.Button(self.frame)` are tracked with the  
attribute-qualified parent key `"self.frame"`. Conflicts between siblings inside the same  
attribute-parent container are reported, not silently bucketed under `"root"`.

**Blocked by:** None — can start immediately (independent of Ticket 01).

**Status:** resolved

- [x] In `visit_Assign`, detect `ast.Attribute` targets (e.g. `self.btn`) in addition to `ast.Name` targets. Store the mapping using a qualified key like `"self.btn"` in `widget_parents`.
- [x] In `_extract_parent_from_call`, handle `ast.Attribute` in positional args and keyword values (e.g. `self.frame`) in addition to `ast.Name`, returning the qualified string `"self.frame"`.
- [x] Verify that a minimal OOP app class with `self.frame = tk.Frame(root)`, `self.lbl = tk.Label(self.frame); self.lbl.pack()`, and `self.btn = tk.Button(self.frame); self.btn.grid(row=0, column=0)` produces a `GEOMETRY_MANAGER_CONFLICT` issue grouping both widgets under the `"self.frame"` parent.
- [x] Verify that plain-name targets (`frame = tk.Frame(root)`) continue to work correctly — no regressions.
