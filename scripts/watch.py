import tkinter as tk
from pathlib import Path
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText

base = Path(__file__).resolve().parents[1] / "kernsight"
w = tk.Tk()
w.title("K E R N S I G H T     /     Live Python source")
w.geometry("1200x680")


def pane(start, nextfile):
    f = tk.Frame(w, bg="#991B1B")
    f.pack(side="left", fill="both", expand=True)
    c = ttk.Combobox(f, state="readonly")
    c.pack(fill="x", pady=3)
    c.set(start)
    t = ScrolledText(
        f,
        width=65,
        bg="#0B0B0D",
        fg="#F5F5F5",
        font=("Consolas", 10),
        padx=10,
        pady=10,
        wrap="word",
    )
    t.pack(fill="both", expand=True)
    last = None

    def update():
        nonlocal last, nextfile
        try:
            files = sorted(
                p.relative_to(base).as_posix()
                for p in base.rglob("*.py")
                if p.stat().st_size
            )
            c["values"] = files
            if nextfile in files:
                c.set(nextfile)
                nextfile = None
            p = base / c.get()
            key = (p, p.stat().st_mtime_ns)
            if key != last:
                s = p.read_text(encoding="utf-8-sig")
                old = t.yview()[0] if last and p == last[0] else 0
                t.configure(state="normal")
                t.delete("1.0", "end")
                t.insert("end", s)
                t.configure(state="disabled")
                t.yview_moveto(old)
                last = key
        finally:
            w.after(1000, update)

    update()


pane("core/scope.py", "core/database.py")
pane("core/config.py", "gui/main_window.py")
w.mainloop()
