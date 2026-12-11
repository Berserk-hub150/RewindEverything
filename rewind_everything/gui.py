"""Optional Tk desktop timeline for filesystem checkpoints."""
import json
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .core import Workspace


def main():
    app = tk.Tk()
    app.title("RewindEverything")
    app.geometry("820x580")
    root = tk.StringVar()
    label = tk.StringVar()
    prune = tk.BooleanVar()
    entries = []
    timeline = tk.Listbox(app, height=9, exportselection=False)
    output = tk.Text(app, height=14, wrap="word")

    def show(value):
        output.delete("1.0", "end")
        output.insert("1.0", json.dumps(value, indent=2))

    def workspace():
        if not root.get():
            raise ValueError("Select an explicit workspace first")
        return Workspace(root.get())

    def guard(fn):
        def wrapped():
            try:
                fn()
            except Exception as error:
                messagebox.showerror("RewindEverything", str(error))
        return wrapped

    def refresh():
        entries[:] = workspace().timeline()[::-1]
        timeline.delete(0, "end")
        for entry in entries:
            timeline.insert("end", entry["time"] + " | " + entry["label"] + " | " + entry["id"][:8])
        if entries:
            timeline.selection_set(0)

    def choose():
        directory = filedialog.askdirectory()
        if directory:
            root.set(directory)
            refresh()

    def checkpoint():
        show(workspace().checkpoint(label.get()))
        refresh()

    def selected():
        indices = timeline.curselection()
        if not indices:
            raise ValueError("Select a checkpoint")
        return entries[indices[0]]["id"]

    def preview():
        show(workspace().preview(selected(), prune.get()))

    def apply():
        w = workspace()
        identifier = selected()
        remove_extra = prune.get()
        plan = w.preview(identifier, remove_extra)
        show(plan)
        message = (f"Create {len(plan['create'])}, overwrite {len(plan['overwrite'])}, "
                   f"delete {len(plan['delete'])} file(s). Continue?")
        if messagebox.askyesno("Apply restore", message):
            show(w.restore(identifier, prune=remove_extra, apply=True))
            refresh()

    toolbar = ttk.Frame(app, padding=8)
    toolbar.pack(fill="x")
    ttk.Button(toolbar, text="Choose workspace", command=guard(choose)).pack(side="left")
    ttk.Label(toolbar, textvariable=root, wraplength=560).pack(side="left", padx=8)
    controls = ttk.Frame(app, padding=8)
    controls.pack(fill="x")
    ttk.Entry(controls, textvariable=label).pack(side="left", padx=4)
    ttk.Button(controls, text="Checkpoint", command=guard(checkpoint)).pack(side="left")
    ttk.Button(controls, text="Refresh", command=guard(refresh)).pack(side="left")
    timeline.pack(fill="both", expand=True, padx=8, pady=4)
    actions = ttk.Frame(app, padding=8)
    actions.pack(fill="x")
    ttk.Checkbutton(actions, text="Prune extra files", variable=prune).pack(side="left")
    ttk.Button(actions, text="Preview", command=guard(preview)).pack(side="left")
    ttk.Button(actions, text="Apply restore", command=guard(apply)).pack(side="left")
    output.pack(fill="both", expand=True, padx=8, pady=4)
    app.mainloop()


if __name__ == "__main__":
    main()
