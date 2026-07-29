#!/usr/bin/env python3
"""
Prototype Showcase App: A Tkinter application intentionally containing common GUI anti-patterns.
Used to demonstrate the diagnostic capabilities of the `diagnosing-tkinter-bugs` skill.
"""

import time
import tkinter as tk


class ShowcaseApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Tkinter Bug Showcase App")
        self.root.geometry("450x380+100+100")
        self.root.configure(bg="#282C34")

        # Dynamic Typed Control Variables
        self.status_var = tk.StringVar(value="App Initialized")
        self.counter_var = tk.IntVar(value=-42)  # Negative integer test
        self.ratio_var = tk.DoubleVar(value=3.14159)
        self.active_var = tk.BooleanVar(value=True)

        # Header Frame
        header_frame = tk.Frame(self.root, bg="#282C34", pady=10)
        header_frame.pack()

        lbl_title = tk.Label(
            header_frame,
            text="Tkinter Diagnostic Showcase",
            font=("Helvetica", 14, "bold"),
            fg="#61AFEF",
            bg="#282C34"
        )
        lbl_title.pack()

        # --- Anti-Pattern 1: Geometry Manager Conflict ---
        # Parent container mixing pack() and grid()
        self.conflict_frame = tk.Frame(self.root, bg="#3E4451", padx=10, pady=10)
        self.conflict_frame.pack(fill=tk.X, padx=15, pady=5)

        lbl_1 = tk.Label(self.conflict_frame, text="Widget 1 (pack)", fg="#ABB2BF", bg="#3E4451")
        lbl_1.pack()  # Uses pack()

        lbl_2 = tk.Label(self.conflict_frame, text="Widget 2 (grid)", fg="#ABB2BF", bg="#3E4451")
        try:
            lbl_2.grid(row=0, column=0)  # CONFLICT! mixes grid() in same frame
        except tk.TclError:
            pass

        # Control Variables Section
        var_frame = tk.Frame(self.root, bg="#282C34")
        var_frame.pack(pady=5)

        chk_active = tk.Checkbutton(
            var_frame,
            text="Active Status",
            variable=self.active_var,
            fg="#98C379",
            bg="#282C34",
            selectcolor="#3E4451"
        )
        chk_active.pack()

        lbl_status = tk.Label(
            var_frame,
            textvariable=self.status_var,
            fg="#E5C07B",
            bg="#282C34"
        )
        lbl_status.pack()

        # Action Buttons
        btn_frame = tk.Frame(self.root, bg="#282C34")
        btn_frame.pack(pady=10)

        # --- Anti-Pattern 2: Main Thread Blocking ---
        btn_block = tk.Button(
            btn_frame,
            text="Freeze UI (time.sleep)",
            command=self.on_freeze_click,
            bg="#E06C75",
            fg="white"
        )
        btn_block.pack(side=tk.LEFT, padx=5)

        # --- Anti-Pattern 3: Loop Lambda Closure Capture Bug ---
        for i in range(3):
            btn_loop = tk.Button(
                btn_frame,
                text=f"Btn {i}",
                command=lambda: self.on_loop_btn_click(i),  # closure bug!
                bg="#98C379"
            )
            btn_loop.pack(side=tk.LEFT, padx=2)

        # Delayed status update to test --delay flag
        self.root.after(150, self.on_delayed_ready)

    def on_freeze_click(self):
        # Anti-pattern: blocking GUI main thread
        time.sleep(3)

    def on_loop_btn_click(self, index: int):
        self.status_var.set(f"Clicked button {index}")

    def on_delayed_ready(self):
        self.status_var.set("System Ready (Async Settled)")

    # --- Anti-Pattern 4: PhotoImage Reference Loss ---
    def load_icon_buggy(self):
        # Local variable assignment causes garbage collection of PhotoImage
        local_img = tk.PhotoImage(file="icon.png")
        lbl_img = tk.Label(self.root, image=local_img)
        lbl_img.pack()


root = tk.Tk()
app = ShowcaseApp(root)

if __name__ == "__main__":
    root.mainloop()
