\
import threading
import tkinter as tk
from tkinter import filedialog, messagebox
import subprocess
import sys
import os

def run_cleaner(path, percentile, delete, recursive, report):
    cmd = [sys.executable, "blur_cleaner.py", "--input", path, "--percentile", str(percentile)]
    if delete:
        cmd.append("--delete")
    if recursive:
        cmd.append("--recursive")
    if report:
        cmd.append("--report")
    try:
        subprocess.run(cmd, check=True)
        messagebox.showinfo("Done", "Processing complete.")
    except subprocess.CalledProcessError as e:
        messagebox.showerror("Error", f"Failed: {e}")

def select_folder():
    path = filedialog.askdirectory()
    if path:
        entry_path.delete(0, tk.END)
        entry_path.insert(0, path)

def on_run():
    path = entry_path.get().strip()
    if not path:
        messagebox.showwarning("Select folder", "Please select an input folder.")
        return
    try:
        perc = float(entry_percentile.get().strip())
    except:
        messagebox.showwarning("Percentile", "Enter a valid percentile number.")
        return
    delete = var_delete.get() == 1
    recursive = var_recursive.get() == 1
    report = var_report.get() == 1
    threading.Thread(target=run_cleaner, args=(path, perc, delete, recursive, report), daemon=True).start()

root = tk.Tk()
root.title("Photo Blur Cleaner Pro")

frm = tk.Frame(root, padx=12, pady=12)
frm.pack(fill="both", expand=True)

tk.Label(frm, text="Input folder:").grid(row=0, column=0, sticky="w")
entry_path = tk.Entry(frm, width=50)
entry_path.grid(row=0, column=1, sticky="we")
tk.Button(frm, text="Browse", command=select_folder).grid(row=0, column=2, padx=6)

tk.Label(frm, text="Percentile (e.g., 10 = bottom 10%)").grid(row=1, column=0, sticky="w", pady=(8,0))
entry_percentile = tk.Entry(frm, width=10)
entry_percentile.insert(0, "10")
entry_percentile.grid(row=1, column=1, sticky="w", pady=(8,0))

var_delete = tk.IntVar(value=0)
tk.Checkbutton(frm, text="Delete instead of move", variable=var_delete).grid(row=2, column=0, sticky="w", pady=(8,0))

var_recursive = tk.IntVar(value=0)
tk.Checkbutton(frm, text="Include subfolders (recursive)", variable=var_recursive).grid(row=3, column=0, sticky="w")

var_report = tk.IntVar(value=1)
tk.Checkbutton(frm, text="Generate HTML report", variable=var_report).grid(row=4, column=0, sticky="w")

tk.Button(frm, text="Run", command=on_run).grid(row=5, column=0, columnspan=3, pady=12)

root.mainloop()
