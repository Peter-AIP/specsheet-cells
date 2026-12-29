"""Local review window. Tk is optional for headless conversion."""
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from openpyxl.utils import get_column_letter
from PIL import ImageTk

from grid import scan
from specsheet import pages
from workbook import export


class Review:
    def __init__(self, root, selection=""):
        self.root = root
        self.tables = []
        self.current = None
        self.changed = False
        root.title("Specsheet Cells")
        root.geometry("1140x700")
        root.minsize(880, 550)
        root.protocol("WM_DELETE_WINDOW", self.close)
        bar = ttk.Frame(root, padding=12)
        bar.pack(fill="x")
        ttk.Label(bar, text="Pages (blank = all)").pack(side="left")
        self.range = ttk.Entry(bar, width=14)
        self.range.insert(0, selection)
        self.range.pack(side="left", padx=8)
        ttk.Button(bar, text="Open PDF…", command=self.open).pack(side="left")
        self.file = ttk.Label(bar, text="Select pages before opening a PDF")
        self.file.pack(side="left", padx=16)
        self.save = ttk.Button(bar, text="Export Excel…", command=self.export, state="disabled")
        self.save.pack(side="right")

        left = ttk.Frame(root, padding=(12, 0, 12, 12))
        left.pack(side="left", fill="y")
        self.choice = ttk.Combobox(left, state="readonly")
        self.choice.pack(fill="x")
        self.choice.bind("<<ComboboxSelected>>", self.refresh)
        self.only = tk.BooleanVar()
        ttk.Checkbutton(left, text="Only flagged cells", variable=self.only,
                        command=self.refresh).pack(anchor="w", pady=6)
        panel = ttk.Frame(left)
        panel.pack(fill="both", expand=True)
        self.list = ttk.Treeview(panel, columns=("Cell", "Value", "Check"),
                                 show="headings", selectmode="browse", height=8)
        for name, width in zip(self.list["columns"], (52, 211, 132)):
            self.list.heading(name, text=name)
            self.list.column(name, width=width, stretch=False)
        self.list.tag_configure("warn", background="#ffebbd")
        self.list.tag_configure("edit", background="#bdebdc")
        scroll = ttk.Scrollbar(panel, command=self.list.yview)
        scroll.pack(side="right", fill="y")
        self.list.configure(yscrollcommand=scroll.set)
        self.list.pack(fill="both", expand=True)
        self.list.bind("<<TreeviewSelect>>", self.select)
        self.note = ttk.Label(left, text="Select a cell to locate it on the page")
        self.note.pack(anchor="w", pady=6)
        self.editor = tk.Text(left, height=4, width=44, wrap="word", undo=True)
        self.editor.pack(fill="x")
        actions = ttk.Frame(left)
        actions.pack(fill="x", pady=(8, 0))
        ttk.Button(actions, text="Next cell", command=self.advance).pack(side="left")
        ttk.Button(actions, text="Restore original",
                   command=lambda: self.apply(True)).pack(side="left", padx=6)
        self.count = ttk.Label(actions)
        self.count.pack(side="right")
        self.editor.bind("<<Modified>>", self.edited)

        panel = ttk.Frame(root)
        panel.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(panel, bg="#203447", highlightthickness=0)
        y = ttk.Scrollbar(panel, command=self.canvas.yview)
        x = ttk.Scrollbar(panel, orient="horizontal", command=self.canvas.xview)
        self.canvas.configure(xscrollcommand=x.set, yscrollcommand=y.set)
        y.pack(side="right", fill="y")
        x.pack(side="bottom", fill="x")
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Button-1>", self.pick)
        self.canvas.bind("<MouseWheel>", lambda e: self.canvas.yview_scroll(
            -1 if e.delta > 0 else 1, "units"))

    def discard(self):
        return not self.changed or messagebox.askyesno("Unsaved edits", "Discard edits?")

    def close(self):
        if self.discard():
            self.root.destroy()

    def open(self, filename=None):
        if not self.discard():
            return
        filename = filename or filedialog.askopenfilename(filetypes=[("PDF", "*.pdf")])
        if not filename:
            return
        try:
            self.root.config(cursor="watch")
            self.root.update_idletasks()
            self.tables = scan(filename, pages(self.range.get()))
        except Exception as err:
            messagebox.showerror("Could not import PDF", str(err))
            return
        finally:
            self.root.config(cursor="")
        self.changed = False
        self.only.set(False)
        self.path = Path(filename)
        self.file.config(text=self.path.name[:44])
        self.choice["values"] = [t.name for t in self.tables]
        self.choice.current(0)
        self.save.config(state="normal")
        self.refresh()

    def refresh(self, event=None):
        if not self.tables:
            return
        self.table = self.tables[self.choice.current()]
        self.current = None
        self.list.delete(*self.list.get_children())
        self.canvas.delete("all")
        self.editor.delete("1.0", "end")
        self.note.config(text="Select a cell to edit its value")
        self.photo = ImageTk.PhotoImage(self.table.image)
        self.canvas.create_image(0, 0, anchor="nw", image=self.photo)
        self.canvas.config(scrollregion=self.canvas.bbox("all"))
        for idx, cell in enumerate(self.table.cells):
            if cell.reason or not self.only.get():
                self.list.insert("", "end", iid=str(idx))
                self.display(idx)
        items = self.list.get_children()
        self.count.config(text=f"{len(items)} cells")
        if items:
            self.list.selection_set(items[0])

    def display(self, idx):
        c = self.table.cells[idx]
        status = "Edited" if c.edit is not None else c.reason
        self.list.item(str(idx), values=(get_column_letter(c.col+1)+str(c.row+1),
                       c.value.replace("\n", " "), status),
                       tags=("edit" if c.edit is not None else "warn" if c.reason else "",))

    def pick(self, event):
        if not self.tables:
            return
        x = self.canvas.canvasx(event.x)*self.table.size[0]/self.photo.width()
        y = self.canvas.canvasy(event.y)*self.table.size[1]/self.photo.height()
        for i, cell in enumerate(self.table.cells):
            a, b, r, d = cell.box
            if a <= x < r and b <= y < d and self.list.exists(str(i)):
                self.list.selection_set(str(i))
                self.list.see(str(i))
                break

    def select(self, event=None):
        if not self.list.selection():
            return
        self.current = int(self.list.selection()[0])
        c = self.table.cells[self.current]
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", c.value)
        self.editor.edit_reset()
        self.editor.edit_modified(False)
        self.note.config(text=f"{get_column_letter(c.col+1)}{c.row+1}  ·  Edits are included on export")
        a, b, r, d = c.box
        sx = self.photo.width()/self.table.size[0]
        sy = self.photo.height()/self.table.size[1]
        self.canvas.delete("mark")
        self.canvas.create_rectangle(a*sx, b*sy, r*sx, d*sy,
                                     outline="#e04124", width=3, tags="mark")
        self.canvas.xview_moveto((a*sx-self.canvas.winfo_width()/3)/self.photo.width())
        self.canvas.yview_moveto((b*sy-self.canvas.winfo_height()/3)/self.photo.height())

    def advance(self):
        if self.current is not None:
            following = self.list.next(str(self.current))
            if following:
                self.list.selection_set(following)
                self.list.see(following)

    def edited(self, event):
        if self.editor.edit_modified():
            self.editor.edit_modified(False)
            self.apply()

    def apply(self, restore=False):
        if self.current is None:
            return
        c = self.table.cells[self.current]
        value = self.editor.get("1.0", "end-1c")
        c.edit = None if restore or value == c.text else value
        self.changed = True
        self.display(self.current)
        if restore:
            self.select()

    def export(self):
        path = filedialog.asksaveasfilename(defaultextension=".xlsx",
                   initialfile=self.path.stem+".xlsx", filetypes=[("Excel", "*.xlsx")])
        if path:
            try:
                export(self.tables, path)
            except Exception as err:
                messagebox.showerror("Could not export", str(err))
                return
            self.changed = False
            messagebox.showinfo("Export complete", "Use the Sources sheet to inspect original crops.")


def launch(filename, selection):
    root = tk.Tk()
    app = Review(root, selection)
    if filename:
        root.after(50, lambda: app.open(filename))
    root.mainloop()
