"""رابط گرافیکی سامانه."""
import tkinter as tk
from datetime import date
from tkinter import messagebox, simpledialog, ttk

from models import Student
from repository import Repository
from services import RegistrationError, RegistrationService, WorkshopService


def form(parent, title, labels):
    """پنجره ورود اطلاعات؛ در صورت انصراف None برمی‌گرداند."""
    win = tk.Toplevel(parent)
    win.title(title)
    entries, result = [], []
    for i, label in enumerate(labels):
        tk.Label(win, text=label).grid(row=i, column=1, sticky="e", padx=8, pady=4)
        entry = tk.Entry(win, justify="right", width=30)
        entry.grid(row=i, column=0, padx=8)
        entries.append(entry)

    def ok():
        result.append([e.get() for e in entries])
        win.destroy()

    tk.Button(win, text="تأیید", command=ok).grid(row=len(labels), column=0, pady=8)
    win.grab_set()
    parent.wait_window(win)
    return result[0] if result else None


def table(parent, headings):
    tree = ttk.Treeview(parent, columns=headings, show="headings")
    for h in headings:
        tree.heading(h, text=h)
        tree.column(h, anchor="e", width=150)
    tree.pack(fill="both", expand=True, padx=8, pady=8)
    return tree


class App:
    def __init__(self, root):
        repo = Repository()
        self.workshops = WorkshopService(repo)
        self.registrations = RegistrationService(repo)
        self.root = root
        root.title("سامانه ثبت‌نام کارگاه‌ها")
        self.tree = table(root, ["ظرفیت باقی‌مانده", "تاریخ", "مدرس", "عنوان"])
        bar = tk.Frame(root)
        bar.pack(pady=6)
        for text, command in [
                ("ثبت‌نام", self.register), ("لغو ثبت‌نام", self.cancel),
                ("تعریف کارگاه", self.create), ("شرکت‌کنندگان", lambda: self.report(False)),
                ("انصرافی‌ها", lambda: self.report(True))]:
            tk.Button(bar, text=text, command=command).pack(side="right", padx=4)
        self.refresh()

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        for w, free in self.workshops.list_with_free_seats():
            self.tree.insert("", "end", iid=str(w.id),
                             values=(free, w.held_on, w.instructor, w.title))

    def selected(self):
        if not self.tree.selection():
            messagebox.showwarning("توجه", "اول یک کارگاه را انتخاب کنید")
            return None
        return int(self.tree.selection()[0])

    def run(self, action):
        try:
            action()
            messagebox.showinfo("موفق", "انجام شد")
        except RegistrationError as e:
            messagebox.showerror("خطا", str(e))
        self.refresh()

    def register(self):
        wid = self.selected()
        if wid is None:
            return
        data = form(self.root, "ثبت‌نام", [
            "شماره دانشجویی", "نام و نام خانوادگی", "رشته تحصیلی", "شماره تماس", "ایمیل"])
        if data:
            self.run(lambda: self.registrations.register(wid, Student(*data)))

    def cancel(self):
        wid = self.selected()
        if wid is None:
            return
        number = simpledialog.askstring("لغو", "شماره دانشجویی:")
        if number and messagebox.askyesno("تأیید", "ثبت‌نام لغو شود؟"):
            self.run(lambda: self.registrations.cancel(wid, number))

    def create(self):
        data = form(self.root, "تعریف کارگاه", [
            "عنوان", "مدرس", "تاریخ میلادی (2027-01-20)", "ظرفیت"])
        if not data:
            return
        try:
            held_on, capacity = date.fromisoformat(data[2].strip()), int(data[3])
        except ValueError:
            messagebox.showerror("خطا", "تاریخ یا ظرفیت نادرست است")
            return
        self.run(lambda: self.workshops.create(data[0], data[1], held_on, capacity))

    def report(self, cancelled):
        wid = self.selected()
        if wid is None:
            return
        rows = (self.workshops.cancelled_list if cancelled else self.workshops.participants)(wid)
        win = tk.Toplevel(self.root)
        win.title(f"{'انصرافی‌ها' if cancelled else 'شرکت‌کنندگان'} - تعداد: {len(rows)}")
        tree = table(win, ["شماره دانشجویی", "نام", "رشته"])
        for row in rows:
            tree.insert("", "end", values=row)


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
