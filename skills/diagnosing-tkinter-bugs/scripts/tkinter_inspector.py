#!/usr/bin/env python3
"""
Tkinter Inspector & Observability Harness
Part of diagnosing-tkinter-bugs skill.

Features:
1. AST Static Anti-pattern Scanner (pack/grid mixing, PhotoImage GC loss, loop lambda binding, main thread blocking)
2. Widget Hierarchy & Deep State Inspector (winfo_children, winfo_geometry, variables, states)
3. Window Screenshot Snapshot Generator (macOS screencapture / PIL ImageGrab)
"""

import ast
import json
import os
import sys
import subprocess
import tkinter as tk
from typing import Dict, Any, List, Optional


class TkinterASTScanner:
    """Scans Python files for common Tkinter bugs and anti-patterns via AST analysis."""

    def __init__(self, file_path: str):
        self.file_path = file_path
        with open(file_path, 'r', encoding='utf-8') as f:
            self.code = f.read()
        self.tree = ast.parse(self.code, filename=file_path)
        self.issues: List[Dict[str, Any]] = []

    def scan(self) -> List[Dict[str, Any]]:
        self._check_geometry_managers()
        self._check_photoimage_gc()
        self._check_blocking_calls()
        self._check_loop_lambdas()
        self._check_mainloop()
        return self.issues

    def _check_geometry_managers(self):
        # Maps parent variable name -> set of geometry managers used
        parent_managers: Dict[str, set] = {}

        for node in ast.walk(self.tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                method_name = node.func.attr
                if method_name in ('pack', 'grid'):
                    # Infer parent widget
                    parent = "root/unknown"
                    if isinstance(node.func.value, ast.Name):
                        widget_var = node.func.value.id
                        parent = widget_var
                    
                    if parent not in parent_managers:
                        parent_managers[parent] = set()
                    parent_managers[parent].add((method_name, getattr(node, 'lineno', 0)))

        for parent, managers in parent_managers.items():
            methods = {m[0] for m in managers}
            if len(methods) > 1:
                lines = [m[1] for m in managers]
                self.issues.append({
                    "type": "GEOMETRY_MANAGER_CONFLICT",
                    "severity": "CRITICAL",
                    "description": f"Parent container '{parent}' mixes pack() and grid() geometry managers.",
                    "lines": lines,
                    "suggestion": "Use only pack() or grid() within the same parent frame/window."
                })

    def _check_photoimage_gc(self):
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Call):
                func_name = ""
                if isinstance(node.func, ast.Name):
                    func_name = node.func.id
                elif isinstance(node.func, ast.Attribute):
                    func_name = node.func.attr
                
                if "PhotoImage" in func_name:
                    # Check if assigned to an attribute (self.img = ...) or standalone local variable
                    lineno = getattr(node, 'lineno', 0)
                    self.issues.append({
                        "type": "PHOTOIMAGE_GC_WARNING",
                        "severity": "WARNING",
                        "description": f"PhotoImage instantiated at line {lineno}. Ensure reference is kept (e.g. self.image = img or widget.image = img) to prevent garbage collection.",
                        "lines": [lineno],
                        "suggestion": "Assign PhotoImage instance to an attribute on self or the widget itself."
                    })

    def _check_blocking_calls(self):
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                if node.func.attr == 'sleep' and isinstance(node.func.value, ast.Name) and node.func.value.id == 'time':
                    lineno = getattr(node, 'lineno', 0)
                    self.issues.append({
                        "type": "MAIN_THREAD_BLOCKING",
                        "severity": "HIGH",
                        "description": f"time.sleep() called at line {lineno} on GUI main thread.",
                        "lines": [lineno],
                        "suggestion": "Use widget.after(ms, callback) or threading.Thread for non-blocking operations."
                    })

    def _check_loop_lambdas(self):
        for node in ast.walk(self.tree):
            if isinstance(node, (ast.For, ast.While)):
                for subnode in ast.walk(node):
                    if isinstance(subnode, ast.Lambda):
                        # Check if lambda takes parameters with defaults (e.g. lambda i=i: ...)
                        if not subnode.args.defaults and subnode.args.args:
                            lineno = getattr(subnode, 'lineno', 0)
                            self.issues.append({
                                "type": "LOOP_LAMBDA_CLOSURE_BUG",
                                "severity": "MEDIUM",
                                "description": f"Lambda in loop at line {lineno} does not capture loop variable by default argument.",
                                "lines": [lineno],
                                "suggestion": "Use default parameter capture: lambda item=item: func(item)"
                            })

    def _check_mainloop(self):
        has_mainloop = False
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                if node.func.attr == 'mainloop':
                    has_mainloop = True
                    break
        if not has_mainloop:
            self.issues.append({
                "type": "MISSING_MAINLOOP",
                "severity": "HIGH",
                "description": "No call to mainloop() found in the script.",
                "lines": [],
                "suggestion": "Call root.mainloop() to start the Tkinter event loop."
            })


class TkinterRuntimeInspector:
    """Inspects live Tkinter widget tree, control variables, and state."""

    @staticmethod
    def inspect_widget(widget: tk.Widget) -> Dict[str, Any]:
        widget_info: Dict[str, Any] = {
            "class": widget.winfo_class(),
            "name": widget.winfo_name(),
            "path": str(widget),
            "geometry": widget.winfo_geometry(),
            "x": widget.winfo_x(),
            "y": widget.winfo_y(),
            "width": widget.winfo_width(),
            "height": widget.winfo_height(),
            "viewable": bool(widget.winfo_viewable()),
            "state": None,
            "text": None,
            "pack_info": None,
            "grid_info": None,
            "children": []
        }

        # Try extracting state & text
        try:
            widget_info["state"] = widget.cget("state")
        except Exception:
            pass

        try:
            if hasattr(widget, "get"):
                widget_info["text"] = widget.get()
            else:
                widget_info["text"] = widget.cget("text")
        except Exception:
            pass

        # Try extracting pack/grid info
        try:
            widget_info["pack_info"] = {k: str(v) for k, v in widget.pack_info().items()}
        except Exception:
            pass

        try:
            widget_info["grid_info"] = {k: str(v) for k, v in widget.grid_info().items()}
        except Exception:
            pass

        # Recursively inspect children
        for child in widget.winfo_children():
            widget_info["children"].append(TkinterRuntimeInspector.inspect_widget(child))

        return widget_info

    @staticmethod
    def dump_root(root: tk.Tk) -> Dict[str, Any]:
        root.update_idletasks()
        return TkinterRuntimeInspector.inspect_widget(root)

    @staticmethod
    def capture_window_screenshot(output_png_path: str) -> bool:
        """Captures window screenshot cross-platform (macOS, Windows, Linux)."""
        # Try macOS native screencapture
        if sys.platform == "darwin":
            try:
                file_cmd = ["screencapture", "-x", output_png_path]
                res = subprocess.run(file_cmd, capture_output=True, text=True)
                if res.returncode == 0 and os.path.exists(output_png_path):
                    return True
            except Exception:
                pass

        # Try PIL ImageGrab (Cross-platform: Windows, macOS, Linux with scrot/xclip)
        try:
            from PIL import ImageGrab
            img = ImageGrab.grab()
            img.save(output_png_path)
            return os.path.exists(output_png_path)
        except Exception as e:
            print(f"Screenshot fallback failed: {e}", file=sys.stderr)
            return False

    @staticmethod
    def invoke_button(widget: tk.Button, root: tk.Tk):
        """Programmatically clicks a Tkinter Button and flushes event loop."""
        if hasattr(widget, "invoke"):
            result = widget.invoke()
            root.update_idletasks()
            root.update()
            return result
        raise ValueError(f"Widget {widget} does not support invoke()")

    @staticmethod
    def type_into_entry(widget: tk.Entry, text: str, root: tk.Tk):
        """Clears and inserts text into an Entry widget and flushes event loop."""
        if hasattr(widget, "delete") and hasattr(widget, "insert"):
            widget.delete(0, tk.END)
            widget.insert(0, text)
            root.update_idletasks()
            root.update()
            return True
        raise ValueError(f"Widget {widget} does not support entry editing")

    @staticmethod
    def trigger_event(widget: tk.Widget, event_name: str, root: tk.Tk):
        """Generates a virtual or hardware event on a widget and flushes event loop."""
        widget.event_generate(event_name)
        root.update_idletasks()
        root.update()
        return True


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 tkinter_inspector.py scan <target_file.py>")
        print("   or: python3 tkinter_inspector.py dump <target_file.py>")
        sys.exit(1)

    action = sys.argv[1]

    if action == "scan":
        target_file = sys.argv[2]
        scanner = TkinterASTScanner(target_file)
        issues = scanner.scan()
        print(json.dumps({"issues": issues}, indent=2, ensure_ascii=False))

    elif action == "dump":
        target_file = sys.argv[2]
        print(f"Running AST scan on {target_file}...")
        scanner = TkinterASTScanner(target_file)
        issues = scanner.scan()
        print(json.dumps({"static_scan_issues": issues}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
