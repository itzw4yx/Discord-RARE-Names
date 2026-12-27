"""Discord için 3-4 karakterli aday ad listesi. F8 her basışta tek bir adı yazar; döngü yoktur, kontrolü sen yaparsın."""
import ctypes
import itertools
import json
import queue
import random
import string
import sys
import threading
import tkinter as tk
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATE, FOUND = HERE / "ilerleme.json", HERE / "bulunanlar.txt"
CHARS = string.ascii_lowercase + string.digits


def names(length):
    pool = ["".join(p) for p in itertools.permutations(CHARS, length)]  # her karakter farklı
    random.Random(length).shuffle(pool)  # sabit sıra: kaldığın yerden devam eder
    return pool


F8, F9 = 0x77, 0x78


def listen(events):
    """Genel kısayollar. MOD_NOREPEAT: tuşu basılı tutmak tekrar tetiklemez."""
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    for key in (F8, F9):
        if not user32.RegisterHotKey(None, key, 0x4000, key):
            events.put("busy")
    msg = wintypes.MSG()
    while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        if msg.message == 0x0312:  # WM_HOTKEY
            events.put(msg.wParam)


def discord_focused():
    user32 = ctypes.windll.user32
    title = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(user32.GetForegroundWindow(), title, 256)
    return "discord" in title.value.lower() and title.value != "discord rare names"


def replace_field():
    """Odaktaki kutuda Ctrl+A, Ctrl+V."""
    press = ctypes.windll.user32.keybd_event
    press(0x11, 0, 0, 0)
    for key in (0x41, 0x56):
        press(key, 0, 0, 0)
        press(key, 0, 2, 0)
    press(0x11, 0, 2, 0)


class App:
    def __init__(self, root):
        self.root = root
        try:
            self.index = json.loads(STATE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.index = {"3": 0, "4": 0}
        self.pools = {}
        self.typed = None
        self.events = queue.Queue()
        self.length = tk.StringVar(value="4")
        root.title("discord rare names")
        root.geometry("420x300")
        top = tk.Frame(root)
        top.pack(pady=10)
        for n in ("3", "4"):
            tk.Radiobutton(top, text=f"{n} karakter", value=n, variable=self.length,
                           command=self.show).pack(side="left", padx=10)
        self.label = tk.Label(root, font=("Consolas", 48, "bold"))
        self.label.pack(pady=15)
        self.info = tk.Label(root)
        self.info.pack()
        buttons = tk.Frame(root)
        buttons.pack(pady=15)
        tk.Button(buttons, text="Kırmızı: sıradaki (K)", bg="#c0392b", fg="white",
                  command=self.next).pack(side="left", padx=8)
        tk.Button(buttons, text="Yeşil: kaydet (Y)", bg="#27ae60", fg="white",
                  command=self.save).pack(side="left", padx=8)
        root.bind("k", lambda _: self.next())
        root.bind("y", lambda _: self.save())
        tk.Label(root, text="Discord'daki ad kutusuna tıkla · F8: yaz / sıradaki · F9: kaydet").pack()
        self.show()
        if sys.platform == "win32":
            threading.Thread(target=listen, args=(self.events,), daemon=True).start()
            self.poll()

    def poll(self):
        while not self.events.empty():
            event = self.events.get()
            if event == F8:
                self.type_next()
            elif event == F9:
                self.save()
            else:
                self.info.config(text="F8 veya F9 başka bir program tarafından kullanılıyor")
        self.root.after(50, self.poll)

    def type_next(self):
        if not discord_focused():
            self.info.config(text="Önce Discord penceresindeki ad kutusuna tıkla")
            return
        if self.typed is not None and self.typed == self.current():
            self.next()
        self.typed = self.current()
        if self.typed:
            self.show()
            self.root.update()
            replace_field()

    def current(self):
        n = self.length.get()
        if n not in self.pools:
            self.pools[n] = names(int(n))
        i = self.index[n]
        return self.pools[n][i] if i < len(self.pools[n]) else None

    def show(self):
        name = self.current()
        n = self.length.get()
        self.label.config(text=name or "bitti")
        self.info.config(text=f"{self.index[n]} / {len(self.pools[n])} denendi · ad panoya kopyalandı")
        if name:
            self.root.clipboard_clear()
            self.root.clipboard_append(name)

    def next(self):
        if self.current():
            self.index[self.length.get()] += 1
            STATE.write_text(json.dumps(self.index), encoding="utf-8")
            self.show()

    def save(self):
        name = self.current()
        if name:
            with FOUND.open("a", encoding="utf-8") as f:
                f.write(name + "\n")
            self.info.config(text=f"{name} kaydedildi → bulunanlar.txt")


if __name__ == "__main__":
    window = tk.Tk()
    App(window)
    window.mainloop()
