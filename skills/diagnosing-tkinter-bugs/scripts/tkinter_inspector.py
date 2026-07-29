#!/usr/bin/env python3
"""
Tkinter Inspector & Observability Harness
Part of diagnosing-tkinter-bugs skill.

Features:
1. Single-Pass AST Anti-Pattern Visitor (pack/grid mixing by parent, PhotoImage GC loss, loop lambda binding, main thread blocking)
2. Widget Hierarchy & Deep State Inspector (winfo_children, winfo_geometry, typed variables, states)
3. Window Screenshot Snapshot Generator — Window-Specific Capture (macOS Quartz, Windows PrintWindow) with PIL full-screen fallback
"""

import argparse
import ast
import importlib.util
import json
import os
import sys
import subprocess
import tkinter as tk
from typing import Dict, Any, List, Optional, Tuple


class TkinterASTVisitor(ast.NodeVisitor):
    """Single-pass AST NodeVisitor for Tkinter anti-pattern checks."""

    def __init__(self):
        self.widget_parents: Dict[str, str] = {}
        self.parent_managers: Dict[str, List[Tuple[str, int]]] = {}
        self.issues: List[Dict[str, Any]] = []
        self.has_mainloop: bool = False
        self.in_loop: bool = False

    def visit_Assign(self, node: ast.Assign):
        # Track widget instantiations for both plain names and attribute targets.
        # Handles: btn = tk.Button(frame) AND self.btn = tk.Button(self.frame)
        if len(node.targets) != 1:
            self.generic_visit(node)
            return

        target = node.targets[0]
        if isinstance(target, ast.Name):
            widget_key = target.id
        elif isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name):
            widget_key = f"{target.value.id}.{target.attr}"
        else:
            self.generic_visit(node)
            return

        if isinstance(node.value, ast.Call):
            parent_name = self._extract_parent_from_call(node.value)
            if parent_name:
                self.widget_parents[widget_key] = parent_name

            # Check PhotoImage local variable assignment (plain names only — attributes are safe)
            if isinstance(target, ast.Name):
                func_name = self._extract_func_name(node.value)
                if "PhotoImage" in func_name:
                    lineno = getattr(node, 'lineno', 0)
                    self.issues.append({
                        "type": "PHOTOIMAGE_GC_WARNING",
                        "severity": "WARNING",
                        "description": f"PhotoImage assigned to local variable '{widget_key}' at line {lineno}. Ensure reference is kept on an attribute.",
                        "lines": [lineno],
                        "suggestion": "Assign PhotoImage instance to an attribute on self or widget (e.g. self.image = img or label.image = img)."
                    })
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call):
        # Check geometry manager calls: btn.pack(), self.btn.pack(), or tk.Button(frame).grid()
        if isinstance(node.func, ast.Attribute):
            method_name = node.func.attr
            if method_name in ('pack', 'grid'):
                parent_var = "root"
                receiver = node.func.value
                # Case 1: plain name — btn.pack()
                if isinstance(receiver, ast.Name):
                    widget_key = receiver.id
                    parent_var = self.widget_parents.get(widget_key, "root")
                # Case 2: attribute receiver — self.btn.pack()
                elif isinstance(receiver, ast.Attribute) and isinstance(receiver.value, ast.Name):
                    widget_key = f"{receiver.value.id}.{receiver.attr}"
                    parent_var = self.widget_parents.get(widget_key, "root")
                # Case 3: chained call — tk.Button(frame).pack()
                elif isinstance(receiver, ast.Call):
                    extracted_parent = self._extract_parent_from_call(receiver)
                    if extracted_parent:
                        parent_var = extracted_parent

                if parent_var not in self.parent_managers:
                    self.parent_managers[parent_var] = []
                self.parent_managers[parent_var].append((method_name, getattr(node, 'lineno', 0)))

            elif method_name == 'mainloop':
                self.has_mainloop = True
            elif method_name == 'sleep' and isinstance(node.func.value, ast.Name) and node.func.value.id == 'time':
                lineno = getattr(node, 'lineno', 0)
                self.issues.append({
                    "type": "MAIN_THREAD_BLOCKING",
                    "severity": "HIGH",
                    "description": f"time.sleep() called at line {lineno} on GUI main thread.",
                    "lines": [lineno],
                    "suggestion": "Use widget.after(ms, callback) or threading.Thread for non-blocking operations."
                })

        self.generic_visit(node)

    def visit_For(self, node: ast.For):
        prev = self.in_loop
        self.in_loop = True
        self.generic_visit(node)
        self.in_loop = prev

    def visit_While(self, node: ast.While):
        prev = self.in_loop
        self.in_loop = True
        self.generic_visit(node)
        self.in_loop = prev

    def visit_Lambda(self, node: ast.Lambda):
        if self.in_loop and not node.args.defaults and node.args.args:
            lineno = getattr(node, 'lineno', 0)
            self.issues.append({
                "type": "LOOP_LAMBDA_CLOSURE_BUG",
                "severity": "MEDIUM",
                "description": f"Lambda in loop at line {lineno} does not capture loop variable by default argument.",
                "lines": [lineno],
                "suggestion": "Use default parameter capture: lambda item=item: func(item)"
            })
        self.generic_visit(node)

    @staticmethod
    def _extract_parent_from_call(call_node: ast.Call) -> Optional[str]:
        """Extract parent container name from a widget constructor call.

        Handles plain names (``frame``) and attribute references (``self.frame``)
        in both positional args and the ``master`` keyword argument.
        """
        def _name_from_node(node: ast.expr) -> Optional[str]:
            if isinstance(node, ast.Name):
                return node.id
            if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
                return f"{node.value.id}.{node.attr}"
            return None

        if call_node.args:
            result = _name_from_node(call_node.args[0])
            if result:
                return result
        for kw in call_node.keywords:
            if kw.arg == "master":
                result = _name_from_node(kw.value)
                if result:
                    return result
        return None

    @staticmethod
    def _extract_func_name(call_node: ast.Call) -> str:
        if isinstance(call_node.func, ast.Name):
            return call_node.func.id
        elif isinstance(call_node.func, ast.Attribute):
            return call_node.func.attr
        return ""


class TkinterASTScanner:
    """Scans Python files for common Tkinter bugs using a single-pass AST visitor."""

    def __init__(self, file_path: str):
        self.file_path = file_path
        with open(file_path, 'r', encoding='utf-8') as f:
            self.code = f.read()
        self.tree = ast.parse(self.code, filename=file_path)

    def scan(self) -> List[Dict[str, Any]]:
        visitor = TkinterASTVisitor()
        visitor.visit(self.tree)

        # Evaluate parent frame geometry manager conflicts
        for parent, calls in visitor.parent_managers.items():
            managers = {c[0] for c in calls}
            if len(managers) > 1:
                lines = [c[1] for c in calls]
                visitor.issues.append({
                    "type": "GEOMETRY_MANAGER_CONFLICT",
                    "severity": "CRITICAL",
                    "description": f"Parent container '{parent}' has child widgets mixing pack() and grid() geometry managers.",
                    "lines": lines,
                    "suggestion": "Use only pack() or grid() within the same parent frame/window."
                })

        # Evaluate missing mainloop
        if not visitor.has_mainloop:
            visitor.issues.append({
                "type": "MISSING_MAINLOOP",
                "severity": "HIGH",
                "description": "No call to mainloop() found in the script.",
                "lines": [],
                "suggestion": "Call root.mainloop() to start the Tkinter event loop."
            })

        return visitor.issues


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
            "variables": {},
            "pack_info": None,
            "grid_info": None,
            "children": []
        }

        # Extract state
        try:
            widget_info["state"] = widget.cget("state")
        except (tk.TclError, AttributeError):
            pass

        # Extract text content
        try:
            if hasattr(widget, "get"):
                widget_info["text"] = widget.get()
            else:
                widget_info["text"] = widget.cget("text")
        except (tk.TclError, AttributeError):
            pass

        # Extract control variables with native JSON types.
        # Boolean-producing widget classes (Checkbutton, Radiobutton) bind to
        # option "variable"; their Tcl BooleanVar may return a native Python int
        # (0 or 1) when already bridged by tkinter, or a string "True"/"False".
        _BOOLEAN_WIDGETS = {"Checkbutton", "Radiobutton"}
        widget_class = widget.winfo_class()
        for var_prop in ("textvariable", "variable"):
            try:
                var_name = widget.cget(var_prop)
                if var_name:
                    raw_val = widget.tk.globalgetvar(var_name)
                    typed_val: Any = raw_val
                    is_bool_widget = (var_prop == "variable" and widget_class in _BOOLEAN_WIDGETS)
                    if is_bool_widget:
                        # Native int bridge (0/1) or string "True"/"False"/"0"/"1"
                        if isinstance(raw_val, int):
                            typed_val = bool(raw_val)
                        elif isinstance(raw_val, str) and raw_val in ("0", "1", "True", "False"):
                            typed_val = raw_val not in ("0", "False")
                    elif isinstance(raw_val, str):
                        # Try int first (handles negative integers), then float, then str
                        try:
                            typed_val = int(raw_val)
                        except ValueError:
                            try:
                                typed_val = float(raw_val)
                            except ValueError:
                                typed_val = raw_val

                    widget_info["variables"][var_prop] = {
                        "name": str(var_name),
                        "value": typed_val
                    }
            except (tk.TclError, AttributeError):
                pass

        # Extract pack/grid layout info
        try:
            widget_info["pack_info"] = {k: str(v) for k, v in widget.pack_info().items()}
        except (tk.TclError, AttributeError):
            pass

        try:
            widget_info["grid_info"] = {k: str(v) for k, v in widget.grid_info().items()}
        except (tk.TclError, AttributeError):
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
    def capture_window_screenshot(
        output_png_path: str,
        root: Optional[tk.Tk] = None,
    ) -> bool:
        """Capture a screenshot of the Tkinter window and save it as PNG.

        When ``root`` is provided, uses a platform-specific compositor API to
        capture only the target window's pixels without requiring it to be in
        the foreground (Window-Specific Screenshot Capture — see ADR 0002):

        - **macOS**: ``pyobjc-framework-AppKit`` + ``pyobjc-framework-Quartz``
          (``CGWindowListCreateImage``).
        - **Windows**: ``pywin32`` ``PrintWindow``.
        - **Linux**: Full-screen PIL ``ImageGrab`` fallback (xwd is
          window-manager-dependent and unreliable).

        When ``root`` is ``None`` or the required dependency is absent, falls
        back to the full-screen PIL / ``screencapture`` path and prints an
        actionable ``pip install`` hint to stderr.

        Args:
            output_png_path: Destination path for the PNG file.
            root: Live ``tk.Tk`` instance. Pass ``None`` for full-screen
                  fallback (backward-compatible behaviour).

        Returns:
            ``True`` if the PNG file was successfully written, ``False``
            otherwise.
        """
        if root is not None:
            if sys.platform == "darwin":
                result = TkinterRuntimeInspector._capture_macos(output_png_path, root)
                if result is not None:
                    return result
            elif sys.platform == "win32":
                result = TkinterRuntimeInspector._capture_windows(output_png_path, root)
                if result is not None:
                    return result
            else:
                # Linux / X11: xwd reliability is WM-dependent; use full-screen fallback.
                print(
                    "[tkinter_inspector] Window-specific capture is not available on "
                    "Linux/X11 (xwd reliability is window-manager-dependent).\n"
                    "Using full-screen PIL fallback. For true window-specific capture, "
                    "run your app inside Xvfb.",
                    file=sys.stderr,
                )

        return TkinterRuntimeInspector._capture_fullscreen(output_png_path)

    # ------------------------------------------------------------------
    # Platform-specific capture helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _capture_macos(
        output_png_path: str, root: tk.Tk
    ) -> Optional[bool]:
        """macOS window-specific capture via Quartz CGWindowListCreateImage.

        Returns ``True``/``False`` on success/failure, or ``None`` if the
        required pyobjc dependencies are absent (caller should fallback).
        """
        if (
            importlib.util.find_spec("AppKit") is None
            or importlib.util.find_spec("Quartz") is None
        ):
            print(
                "[tkinter_inspector] Window-specific capture on macOS requires:\n"
                "  pip install pyobjc-framework-AppKit pyobjc-framework-Quartz\n"
                "Falling back to full-screen capture.",
                file=sys.stderr,
            )
            return None

        try:
            import AppKit  # type: ignore[import]
            import Quartz  # type: ignore[import]

            ns_view_id = root.winfo_id()
            cg_window_id: Optional[int] = None

            # Walk NSApp windows to find the NSWindow whose contentView
            # matches the NSView ID returned by winfo_id().
            for ns_window in AppKit.NSApp.windows():
                content_view = ns_window.contentView()
                if content_view is not None and int(content_view) == ns_view_id:
                    cg_window_id = ns_window.windowNumber()
                    break

            if cg_window_id is None:
                print(
                    "[tkinter_inspector] Could not resolve CGWindowID for root window. "
                    "Falling back to full-screen capture.",
                    file=sys.stderr,
                )
                return None

            cg_image = Quartz.CGWindowListCreateImage(
                Quartz.CGRectNull,
                Quartz.kCGWindowListOptionIncludingWindow,
                cg_window_id,
                Quartz.kCGWindowImageDefault,
            )
            if cg_image is None:
                print(
                    "[tkinter_inspector] CGWindowListCreateImage returned None. "
                    "Check Screen Recording permission in System Settings → "
                    "Privacy & Security → Screen & System Audio Recording.",
                    file=sys.stderr,
                )
                return False

            bitmap_rep = (
                AppKit.NSBitmapImageRep.alloc().initWithCGImage_(cg_image)
            )
            png_data = bitmap_rep.representationUsingType_properties_(
                AppKit.NSBitmapImageFileTypePNG, None
            )
            png_data.writeToFile_atomically_(output_png_path, True)
            return os.path.exists(output_png_path)

        except Exception as exc:
            print(
                f"[tkinter_inspector] macOS window capture failed: {exc}. "
                "Falling back to full-screen capture.",
                file=sys.stderr,
            )
            return None

    @staticmethod
    def _capture_windows(
        output_png_path: str, root: tk.Tk
    ) -> Optional[bool]:
        """Windows window-specific capture via PrintWindow.

        Returns ``True``/``False`` on success/failure, or ``None`` if
        ``pywin32`` is absent (caller should fallback).
        """
        if importlib.util.find_spec("win32gui") is None:
            print(
                "[tkinter_inspector] Window-specific capture on Windows requires:\n"
                "  pip install pywin32\n"
                "Falling back to full-screen capture.",
                file=sys.stderr,
            )
            return None

        try:
            import win32gui  # type: ignore[import]
            import win32ui   # type: ignore[import]
            from ctypes import windll
            from PIL import Image

            hwnd = root.winfo_id()
            left, top, right, bottom = win32gui.GetWindowRect(hwnd)
            width = right - left
            height = bottom - top

            hwnd_dc = win32gui.GetWindowDC(hwnd)
            mfc_dc = win32ui.CreateDCFromHandle(hwnd_dc)
            save_dc = mfc_dc.CreateCompatibleDC()
            save_bitmap = win32ui.CreateBitmap()
            save_bitmap.CreateCompatibleBitmap(mfc_dc, width, height)
            save_dc.SelectObject(save_bitmap)

            # PrintWindow sends WM_PRINT — window renders without focus.
            success = windll.user32.PrintWindow(hwnd, save_dc.GetSafeHdc(), 0)

            bmpinfo = save_bitmap.GetInfo()
            bmpstr = save_bitmap.GetBitmapBits(True)
            img = Image.frombuffer(
                "RGB",
                (bmpinfo["bmWidth"], bmpinfo["bmHeight"]),
                bmpstr, "raw", "BGRX", 0, 1,
            )

            win32gui.DeleteObject(save_bitmap.GetHandle())
            save_dc.DeleteDC()
            mfc_dc.DeleteDC()
            win32gui.ReleaseDC(hwnd, hwnd_dc)

            if success:
                img.save(output_png_path)
                return os.path.exists(output_png_path)
            print(
                "[tkinter_inspector] PrintWindow returned failure code. "
                "Falling back to full-screen capture.",
                file=sys.stderr,
            )
            return None

        except Exception as exc:
            print(
                f"[tkinter_inspector] Windows window capture failed: {exc}. "
                "Falling back to full-screen capture.",
                file=sys.stderr,
            )
            return None

    @staticmethod
    def _capture_fullscreen(output_png_path: str) -> bool:
        """Full-screen fallback: macOS screencapture or PIL ImageGrab."""
        if sys.platform == "darwin":
            try:
                res = subprocess.run(
                    ["screencapture", "-x", output_png_path],
                    capture_output=True,
                    text=True,
                )
                if res.returncode == 0 and os.path.exists(output_png_path):
                    return True
            except Exception:
                pass

        try:
            from PIL import ImageGrab
            img = ImageGrab.grab()
            img.save(output_png_path)
            return os.path.exists(output_png_path)
        except Exception as exc:
            print(f"[tkinter_inspector] Screenshot fallback failed: {exc}", file=sys.stderr)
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

    @staticmethod
    def flush_event_loop(root: tk.Tk, delay_ms: int = 0):
        """Flush Tkinter idletasks/events and wait for delay_ms to allow pending timers and layouts to settle."""
        import time
        root.update_idletasks()
        root.update()
        if delay_ms > 0:
            deadline = time.time() + (delay_ms / 1000.0)
            while time.time() < deadline:
                time.sleep(0.02)
                try:
                    root.update_idletasks()
                    root.update()
                except tk.TclError:
                    break


class VirtualDisplayContext:
    """Context manager for pyvirtualdisplay / Xvfb headless virtual display rendering."""

    def __init__(self, enabled: bool = True):
        self.enabled = enabled
        self._display = None

    def __enter__(self):
        if not self.enabled:
            return self

        if importlib.util.find_spec("pyvirtualdisplay") is None:
            print(
                "[tkinter_inspector] Headless virtual display requires:\n"
                "  pip install pyvirtualdisplay\n"
                "  (and system package 'xvfb')\n"
                "Falling back to native display mode.",
                file=sys.stderr,
            )
            return self

        try:
            from pyvirtualdisplay import Display  # type: ignore[import]
            self._display = Display(visible=False, size=(1024, 768))
            self._display.start()
        except Exception as exc:
            print(
                f"[tkinter_inspector] Failed to start virtual display: {exc}. "
                "Falling back to native display mode.",
                file=sys.stderr,
            )
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._display is not None:
            try:
                self._display.stop()
            except Exception:
                pass
        return False



def _build_arg_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="tkinter_inspector",
        description="Tkinter Inspector & Observability Harness",
    )
    subparsers = parser.add_subparsers(dest="action", metavar="ACTION")

    # --- scan ---
    scan_p = subparsers.add_parser(
        "scan",
        help="Static AST scan for Tkinter anti-patterns",
    )
    scan_p.add_argument("target_file", metavar="TARGET_FILE", help="Python source file to scan")

    # --- dump ---
    dump_p = subparsers.add_parser(
        "dump",
        help="Runtime widget-tree dump (loads and runs the target module)",
    )
    dump_p.add_argument("target_file", metavar="TARGET_FILE", help="Python source file to load")
    dump_p.add_argument(
        "--screenshot",
        metavar="OUTPUT_PNG",
        default=None,
        help="Also capture a window-specific screenshot and save to OUTPUT_PNG",
    )
    dump_p.add_argument(
        "--delay",
        metavar="MS",
        type=int,
        default=0,
        help="Delay in milliseconds to flush event loop before dump/screenshot (default: 0)",
    )

    return parser


def main():
    parser = _build_arg_parser()
    args = parser.parse_args()

    if args.action is None:
        parser.print_help()
        sys.exit(1)

    target_file = args.target_file

    if not os.path.exists(target_file):
        print(
            json.dumps(
                {"error": f"Target file not found: '{target_file}'"},
                indent=2,
                ensure_ascii=False,
            )
        )
        sys.exit(1)

    try:
        if args.action == "scan":
            scanner = TkinterASTScanner(target_file)
            issues = scanner.scan()
            print(json.dumps({"issues": issues}, indent=2, ensure_ascii=False))

        elif args.action == "dump":
            spec = importlib.util.spec_from_file_location("target_app", target_file)
            if spec is None or spec.loader is None:
                print(
                    json.dumps(
                        {"error": f"Failed to load module from '{target_file}'"},
                        indent=2,
                        ensure_ascii=False,
                    )
                )
                sys.exit(1)

            use_vdisplay = bool(args.screenshot)
            with VirtualDisplayContext(enabled=use_vdisplay):
                module = importlib.util.module_from_spec(spec)
                orig_mainloop = tk.Tk.mainloop
                tk.Tk.mainloop = lambda self: None  # type: ignore[method-assign]

                try:
                    spec.loader.exec_module(module)
                    root = getattr(module, "root", None)
                    if root is None:
                        for obj in module.__dict__.values():
                            if isinstance(obj, tk.Tk):
                                root = obj
                                break

                    if root is not None:
                        TkinterRuntimeInspector.flush_event_loop(root, delay_ms=args.delay)
                        dom_tree = TkinterRuntimeInspector.dump_root(root)
                        print(json.dumps({"widget_tree": dom_tree}, indent=2, ensure_ascii=False))

                        if args.screenshot:
                            ok = TkinterRuntimeInspector.capture_window_screenshot(
                                args.screenshot, root=root
                            )
                            if not ok:
                                print(
                                    f"[tkinter_inspector] Screenshot was not written to '{args.screenshot}'.",
                                    file=sys.stderr,
                                )
                    else:
                        print(
                            json.dumps(
                                {"error": "No tk.Tk instance found in target file"},
                                indent=2,
                                ensure_ascii=False,
                            )
                        )
                finally:
                    tk.Tk.mainloop = orig_mainloop  # type: ignore[method-assign]

    except SyntaxError as syn_err:
        print(
            json.dumps({"error": f"Syntax error in target file: {syn_err}"}, indent=2, ensure_ascii=False)
        )
        sys.exit(1)
    except Exception as err:
        print(
            json.dumps({"error": f"Execution error: {err}"}, indent=2, ensure_ascii=False)
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
