"""
SINEMA KITA - Aplikasi Pemesanan Tiket Film (Python Tkinter, tampilan HD)
Alur: Beranda -> Detail Film -> Pilih Tanggal/Bioskop/Jam -> Pilih Kursi
      -> Checkout (snack, voucher, pembayaran) -> E-Tiket -> Tiket Saya

Jalankan : python sinema_kita.py
Opsional : pip install pillow  (agar bisa memakai gambar poster asli)
           Taruh poster di folder  posters/  dengan nama judul huruf kecil
           dan spasi diganti _  contoh: posters/bayangan_malam.jpg
"""
import tkinter as tk
from tkinter import ttk, messagebox
import ctypes
import os
import random
import re
import sqlite3
import hashlib
import webbrowser
import html
from datetime import datetime, timedelta

# ---- Agar tampilan tajam (tidak blur) di Windows ----
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

try:
    from PIL import Image, ImageTk
    PIL_OK = True
except Exception:
    PIL_OK = False

SC = 1.0


def S(x):
    return int(x * SC)


def F(size, bold=False):
    return ("Segoe UI", size, "bold" if bold else "normal")


BG, CARD, ACC, GOLD = "#0d0f1a", "#161a2b", "#e63946", "#f5b301"
TXT, MUTED, LINE = "#ffffff", "#9aa3b8", "#262b42"


def mix(c1, c2, t):
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def rp(n):
    return "Rp" + f"{int(n):,}".replace(",", ".")


HARI = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]

FILMS = [
    dict(title="Cerita Lila", poster_file="cerita_lila.jpg", genre="Horor", year=2026, dur=108, rate=8.1, age="17+", c1="#1b0f2e", c2="#7b1230",
         motif="moon", tag="Jangan menoleh ke belakang", status="now",
         syn="Film Cerita Lila. Pilih jadwal dan kursi untuk melihat detail pemesanan."),
    dict(title="Kuyang", poster_file="kuyang.webp", genre="Aksi", year=2026, dur=131, rate=8.6, age="13+", c1="#03256c", c2="#0fa3b1",
         motif="wave", tag="Satu kapal, satu harapan", status="now",
         syn="Film Kuyang. Pilih jadwal dan kursi untuk melihat detail pemesanan."),
    dict(title="Siksa Kubur", poster_file="siksa_kubur.jpg", genre="Sci-Fi", year=2026, dur=142, rate=8.9, age="13+", c1="#12003d", c2="#ff2e97",
         motif="city", tag="Masa depan sudah menyala", status="now",
         syn="Film Siksa Kubur. Pilih jadwal dan kursi untuk melihat detail pemesanan."),
    dict(title="Wanita Ahli Neraka", poster_file="wanita_ahli_neraka.jpg", genre="Horor", year=2026, dur=99, rate=7.4, age="17+", c1="#0b1f14", c2="#3d6b3a",
         motif="forest", tag="Ada yang menunggu di dalam", status="now",
         syn="Film Wanita Ahli Neraka. Pilih jadwal dan kursi untuk melihat detail pemesanan."),
    dict(title="Kuasa Gelap", poster_file="kuasa_gelap.jpg", genre="Komedi", year=2026, dur=96, rate=7.8, age="SU", c1="#ff9a3c", c2="#ffd166",
         motif="sun", tag="Reuni paling kacau sedunia", status="now",
         syn="Film Kuasa Gelap. Pilih jadwal dan kursi untuk melihat detail pemesanan."),
    dict(title="Pengabdi Setan 2: Communion", poster_file="pengabdi_setan_2.jpg", genre="Aksi", year=2026, dur=124, rate=8.3, age="13+", c1="#7a0010", c2="#f5b301",
         motif="mountain", tag="Terbang demi negeri", status="now",
         syn="Film Pengabdi Setan 2: Communion. Pilih jadwal dan kursi untuk melihat detail pemesanan."),
    dict(title="Cinta di Bulan Juli", genre="Romantis", year=2026, dur=112, rate=8.0, age="13+", c1="#ff758f", c2="#ffd6e0",
         motif="heart", tag="Musim yang mempertemukan kita", status="now",
         syn="Dua orang asing bertemu di festival musim panas dan berjanji bertemu lagi setiap bulan Juli."),
    dict(title="Misi Galaksi X", genre="Animasi", year=2026, dur=101, rate=8.4, age="SU", c1="#240046", c2="#5a189a",
         motif="star", tag="Petualangan tanpa batas", status="now",
         syn="Robot kecil dan sahabat manusianya menjelajah galaksi untuk mengembalikan bintang yang hilang."),
    dict(title="Detektif Senja", genre="Drama", year=2026, dur=118, rate=7.9, age="13+", c1="#2b2d42", c2="#ef8354",
         motif="city", tag="Kasus lama, kebenaran baru", status="now",
         syn="Detektif yang hampir pensiun membuka kembali kasus terakhirnya dan menemukan pelaku ada di dekatnya."),
    dict(title="Naga Api Nusantara", genre="Animasi", year=2027, dur=105, rate=0, age="SU", c1="#9d0208", c2="#ffba08",
         motif="mountain", tag="Legenda akan bangkit", status="soon", rilis="2027-01-08",
         syn="Anak desa bersahabat dengan naga terakhir dan harus melindunginya dari pemburu."),
    dict(title="Sekolah Hantu", genre="Horor", year=2027, dur=95, rate=0, age="13+", c1="#10002b", c2="#3c096c",
         motif="moon", tag="Bel pulang tidak pernah berbunyi", status="soon", rilis="2027-01-15",
         syn="Siswa baru menyadari semua teman sekelasnya sudah lama tidak lulus."),
    dict(title="Balapan Gila", genre="Aksi", year=2027, dur=120, rate=0, age="13+", c1="#001219", c2="#ee9b00",
         motif="sun", tag="Gas sampai garis akhir", status="soon", rilis="2027-01-22",
         syn="Mantan pembalap jalanan terpaksa kembali ke arena demi menyelamatkan bengkel keluarganya."),
    dict(title="Hujan Terakhir", genre="Drama", year=2027, dur=110, rate=0, age="13+", c1="#264653", c2="#8ab17d",
         motif="wave", tag="Kisah yang tak selesai", status="soon", rilis="2027-02-05",
         syn="Dua saudara kembali ke kampung halaman dan menyelesaikan janji yang tertunda puluhan tahun."),
]
GENRES = ["Semua", "Aksi", "Horor", "Komedi", "Drama", "Sci-Fi", "Animasi", "Romantis"]
CINEMAS = [("Sinema Kita Mall A - Regular 2D", 45000, ["12:30", "15:00", "17:30", "20:00"]),
           ("Sinema Kita Mall B - Dolby Atmos", 60000, ["13:00", "16:00", "18:45", "21:15"]),
           ("Sinema Kita Premiere - Sofa Seat", 95000, ["14:00", "17:00", "20:30"])]
SNACKS = [("Popcorn Large", 35000), ("Minuman Large", 20000), ("Paket Combo", 50000)]
PAYS = ["GoPay", "OVO", "DANA", "Transfer Bank (VA)", "Kartu Kredit"]
PROMOS = [("Diskon 20% Tiket", "Berlaku untuk semua film reguler.", "SINEMA20", "#e63946"),
          ("Potongan Rp10.000", "Tanpa minimum pembelian.", "HEMAT10", "#0fa3b1"),
          ("Beli 1 Gratis Popcorn", "Tunjukkan e-tiket ke kasir snack.", "POPCORN", "#f5b301")]


def slug(t):
    return t.lower().replace(" ", "_")


def draw_poster(cv, w, h, f):
    steps = max(h // 3, 1)
    for i in range(steps):
        cv.create_rectangle(0, h * i / steps, w, h * (i + 1) / steps + 1,
                            fill=mix(f["c1"], f["c2"], i / steps), outline="")
    rnd = random.Random(f["title"])
    for _ in range(25):
        x, y, r = rnd.random() * w, rnd.random() * h * .5, rnd.choice([1, 1, 2]) * SC
        cv.create_oval(x, y, x + r, y + r, fill="#ffffff", outline="")
    m = f["motif"]
    if m == "moon":
        cv.create_oval(w * .5, h * .1, w * .85, h * .1 + w * .35, fill="#fff3c4", outline="")
        cv.create_oval(w * .58, h * .08, w * .9, h * .08 + w * .33, fill=f["c1"], outline="")
    elif m == "sun":
        cv.create_oval(w * .3, h * .15, w * .7, h * .15 + w * .4, fill="#fff1a8", outline="")
    elif m == "heart":
        cv.create_text(w / 2, h * .3, text="♥", fill="#ffffff", font=("Segoe UI", -int(w * .5)))
    elif m == "star":
        cv.create_text(w / 2, h * .3, text="★", fill="#ffe66d", font=("Segoe UI", -int(w * .5)))
    elif m == "city":
        x = 0
        while x < w:
            bw, bh = rnd.randint(int(w * .08), int(w * .16)), rnd.randint(int(h * .15), int(h * .45))
            cv.create_rectangle(x, h * .65 - bh, x + bw, h * .65, fill=mix(f["c1"], "#000000", .5), outline="")
            for _ in range(4):
                wx, wy = x + rnd.random() * bw * .8, h * .65 - rnd.random() * bh
                cv.create_rectangle(wx, wy, wx + 3 * SC, wy + 3 * SC, fill=GOLD, outline="")
            x += bw
    elif m == "forest":
        for i in range(7):
            x = w * i / 6
            cv.create_polygon(x, h * .65, x - w * .12, h * .65, x, h * .3 + rnd.random() * h * .1, x + w * .12, h * .65,
                              fill=mix(f["c1"], "#000000", .4), outline="")
    elif m == "wave":
        for k in range(4):
            y = h * (.4 + k * .07)
            pts = []
            for i in range(0, int(w) + 10, 10):
                pts += [i, y + (6 * SC) * (1 if (i // 10 + k) % 2 else -1)]
            cv.create_line(*pts, fill=mix(f["c2"], "#ffffff", .3 + k * .1), width=int(3 * SC), smooth=True)
    elif m == "mountain":
        cv.create_polygon(0, h * .65, w * .3, h * .3, w * .5, h * .5, w * .75, h * .25, w, h * .65,
                          fill=mix(f["c1"], "#000000", .35), outline="")
    cv.create_rectangle(0, h * .6, w, h, fill="#000000", stipple="gray50", outline="")
    cv.create_text(w / 2, h * .76, text=f["title"].upper(), fill="#ffffff", width=w * .9, justify="center",
                   font=("Segoe UI", -int(w * .092), "bold"))
    cv.create_text(w / 2, h * .93, text=f["tag"], fill="#dddddd", width=w * .9,
                   font=("Segoe UI", -int(w * .052), "italic"))
    cv.create_rectangle(S(6), S(6), S(6) + w * .2, S(6) + w * .11, fill="#000000", outline=GOLD)
    cv.create_text(S(6) + w * .1, S(6) + w * .055, text=f["age"], fill=GOLD,
                   font=("Segoe UI", -int(w * .06), "bold"))


def Btn(parent, text, cmd, bg=ACC, fg="white", font=None, padx=16, pady=8):
    b = tk.Label(parent, text=text, bg=bg, fg=fg, font=font or F(10, True), padx=padx, pady=pady,
                 cursor="hand2", relief="flat", bd=0)
    b.bind("<Button-1>", lambda e: cmd())
    b.bind("<Enter>", lambda e: b.config(bg=mix(bg, "#ffffff", .18)))
    b.bind("<Leave>", lambda e: b.config(bg=bg))
    return b


class App(tk.Tk):
    def __init__(self):
        global SC
        super().__init__()
        SC = max(1.0, self.winfo_fpixels("1i") / 96)
        self.title("SINEMA KITA - Pesan Tiket Film")
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h = min(S(1320), int(sw * .96)), min(S(820), int(sh * .92))
        self.geometry(f"{w}x{h}+{(sw - w) // 2}+{max((sh - h) // 3, 0)}")
        self.minsize(S(1000), S(600))
        self.configure(bg=BG)
        self.imgs, self.fav, self.remind, self.orders = [], set(), set(), []
        self.db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sinema_kita_users.db")
        self.init_auth_db()
        self.user, self.page, self.hero_i, self.hero_job, self.cur_cv = None, "", 0, None, None
        self.query = tk.StringVar()
        self.genre = "Semua"
        self.date = datetime.now().date()
        self.bind_all("<MouseWheel>", self.wheel)
        self.navbar()
        self.content = tk.Frame(self, bg=BG)
        self.content.pack(fill="both", expand=True)
        self.show_home()

    # ------------------------------------------------ util
    def wheel(self, e):
        try:
            if self.cur_cv and self.cur_cv.winfo_exists():
                self.cur_cv.yview_scroll(-int(e.delta / 120), "units")
        except tk.TclError:
            pass

    def toast(self, msg):
        t = tk.Label(self, text=msg, bg=GOLD, fg="#000000", font=F(11, True), padx=S(22), pady=S(10))
        t.place(relx=.5, rely=.96, anchor="s")
        self.after(1900, t.destroy)

    def clear(self):
        if self.hero_job:
            self.after_cancel(self.hero_job)
            self.hero_job = None
        for w in self.content.winfo_children():
            w.destroy()

    def scroll_page(self, name):
        self.clear()
        self.page = name
        wrap = tk.Frame(self.content, bg=BG)
        wrap.pack(fill="both", expand=True)
        cv = tk.Canvas(wrap, bg=BG, highlightthickness=0)
        sb = ttk.Scrollbar(wrap, orient="vertical", command=cv.yview)
        cv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        cv.pack(side="left", fill="both", expand=True)
        inner = tk.Frame(cv, bg=BG)
        win = cv.create_window((0, 0), window=inner, anchor="nw")
        inner.bind("<Configure>", lambda e: cv.configure(scrollregion=cv.bbox("all")))
        cv.bind("<Configure>", lambda e: cv.itemconfig(win, width=e.width))
        self.cur_cv = cv
        return inner

    def dialog(self, title, w, h):
        d = tk.Toplevel(self)
        d.title(title)
        d.configure(bg=BG)
        d.geometry(f"{S(w)}x{S(h)}+{self.winfo_x() + S(150)}+{self.winfo_y() + S(80)}")
        d.transient(self)
        d.grab_set()
        return d

    def paint(self, cv, w, h, f):
        img = None
        if PIL_OK:
            candidates = []
            if f.get("poster_file"):
                candidates.append(f["poster_file"])
            candidates.extend(slug(f["title"]) + ext for ext in (".jpg", ".jpeg", ".png", ".webp"))
            for filename in candidates:
                p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "posters", filename)
                if os.path.exists(p):
                    try:
                        rs = getattr(Image, "Resampling", Image).LANCZOS
                        with Image.open(p) as source:
                            poster = source.convert("RGB")
                            img = ImageTk.PhotoImage(poster.resize((int(w), int(h)), rs))
                    except Exception:
                        img = None
                    break
        if img:
            self.imgs.append(img)
            cv.create_image(0, 0, image=img, anchor="nw")
        else:
            draw_poster(cv, w, h, f)

    # ------------------------------------------------ navbar
    def navbar(self):
        nb = tk.Frame(self, bg="#080a14")
        nb.pack(fill="x")
        tk.Label(nb, text="🎬 SINEMA KITA", bg="#080a14", fg=GOLD, font=("Segoe UI", 18, "bold"),
                 cursor="hand2").pack(side="left", padx=S(18), pady=S(10))
        nb.winfo_children()[0].bind("<Button-1>", lambda e: self.show_home())
        for t, c in [("Beranda", self.show_home), ("Sedang Tayang", lambda: self.show_list("now")),
                     ("Coming Soon", lambda: self.show_list("soon")), ("Promo", self.show_promo),
                     ("Tiket Saya", self.show_tickets)]:
            l = tk.Label(nb, text=t, bg="#080a14", fg=TXT, font=F(11), cursor="hand2", padx=S(8))
            l.pack(side="left", padx=S(4))
            l.bind("<Button-1>", lambda e, c=c: c())
            l.bind("<Enter>", lambda e, l=l: l.config(fg=GOLD))
            l.bind("<Leave>", lambda e, l=l: l.config(fg=TXT))
        self.btn_user = Btn(nb, "👤 Masuk", self.login, bg=ACC)
        self.btn_user.pack(side="right", padx=S(14))
        box = tk.Frame(nb, bg=CARD, highlightbackground=LINE, highlightthickness=1)
        box.pack(side="right", padx=S(8))
        e = tk.Entry(box, textvariable=self.query, bd=0, bg=CARD, fg=TXT, insertbackground=TXT, font=F(11), width=22)
        e.pack(side="left", padx=S(8), ipady=S(5))
        e.bind("<Return>", lambda ev: self.show_list("now"))
        tk.Label(box, text="🔍", bg=CARD, fg=TXT, cursor="hand2").pack(side="right", padx=S(6))
        box.winfo_children()[-1].bind("<Button-1>", lambda ev: self.show_list("now"))

    def init_auth_db(self):
        """Database akun terpisah; tidak mengubah data aplikasi lain."""
        with sqlite3.connect(self.db_path) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )""")

    @staticmethod
    def hash_password(password):
        salt = os.urandom(16)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 180000)
        return salt.hex() + ":" + digest.hex()

    @staticmethod
    def verify_password(password, stored):
        try:
            salt_hex, digest_hex = stored.split(":", 1)
            digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), 180000)
            return digest.hex() == digest_hex
        except (ValueError, TypeError):
            return False

    def login(self):
        if self.user:
            if messagebox.askyesno("Keluar", f"Keluar dari akun {self.user['name']}?"):
                self.user = None
                self.btn_user.config(text="👤 Masuk")
                self.toast("Kamu sudah keluar dari akun")
            return
        self.auth_window("login")

    def auth_window(self, mode="login"):
        is_register = mode == "register"
        d = self.dialog("Daftar Akun" if is_register else "Masuk", 420, 430 if is_register else 370)
        d.resizable(False, False)
        tk.Label(d, text="SINEMA KITA", bg=BG, fg=GOLD, font=("Segoe UI", 23, "bold")).pack(pady=(S(20), S(2)))
        tk.Label(d, text="Buat akun untuk mulai memesan tiket" if is_register else "Masuk untuk melanjutkan pemesanan",
                 bg=BG, fg=MUTED, font=F(10)).pack(pady=(0, S(16)))
        fields = {}
        specs = ([ ("Nama lengkap", ""), ("Email", ""), ("Kata sandi", "*") ] if is_register
                 else [("Email", ""), ("Kata sandi", "*")])
        for label, mask in specs:
            tk.Label(d, text=label, bg=BG, fg=MUTED, font=F(10)).pack(anchor="w", padx=S(38))
            ent = tk.Entry(d, show=mask, bg=CARD, fg=TXT, insertbackground=TXT, bd=0,
                           relief="flat", font=F(11))
            ent.pack(fill="x", padx=S(38), pady=(S(4), S(12)), ipady=S(9))
            fields[label] = ent

        def submit():
            email = fields["Email"].get().strip().lower()
            password = fields["Kata sandi"].get()
            if "@" not in email or "." not in email.split("@")[-1] or len(password) < 6:
                messagebox.showwarning("Periksa data", "Masukkan email valid dan kata sandi minimal 6 karakter.", parent=d)
                return
            try:
                with sqlite3.connect(self.db_path) as db:
                    db.row_factory = sqlite3.Row
                    if is_register:
                        name = fields["Nama lengkap"].get().strip()
                        if len(name) < 2:
                            messagebox.showwarning("Nama belum valid", "Masukkan nama lengkap.", parent=d)
                            return
                        db.execute("INSERT INTO users(name,email,password_hash) VALUES(?,?,?)",
                                   (name, email, self.hash_password(password)))
                        self.user = {"name": name, "email": email}
                        message = "Akun berhasil dibuat. Selamat datang!"
                    else:
                        row = db.execute("SELECT name,email,password_hash FROM users WHERE email=?", (email,)).fetchone()
                        if not row or not self.verify_password(password, row["password_hash"]):
                            messagebox.showerror("Login gagal", "Email atau kata sandi salah.", parent=d)
                            return
                        self.user = {"name": row["name"], "email": row["email"]}
                        message = f"Selamat datang kembali, {row['name']}!"
            except sqlite3.IntegrityError:
                messagebox.showwarning("Email sudah terdaftar", "Gunakan email lain atau masuk ke akun tersebut.", parent=d)
                return
            self.btn_user.config(text="👤 " + self.user["name"].split()[0][:10])
            d.destroy()
            self.toast(message)

        Btn(d, "Daftar Sekarang" if is_register else "Masuk", submit, padx=S(90), pady=S(10)).pack(pady=(S(4), S(10)))
        switch = tk.Label(d, text="Sudah punya akun? Masuk" if is_register else "Belum punya akun? Daftar sekarang",
                          bg=BG, fg=GOLD, font=F(10, True), cursor="hand2")
        switch.pack(pady=S(5))
        switch.bind("<Button-1>", lambda e: (d.destroy(), self.auth_window("login" if is_register else "register")))
        fields["Email"].focus_set()

    def require_login(self, action="melanjutkan"):
        if self.user:
            return True
        messagebox.showinfo("Login diperlukan", f"Silakan masuk atau daftar akun terlebih dahulu untuk {action}.")
        self.auth_window("login")
        return False

    # ------------------------------------------------ kartu & grid
    def animate_card(self, box, canvas, film):
        """Efek kartu terangkat singkat sebelum membuka detail film."""
        colors = [GOLD, "#ffffff", ACC]
        box.configure(highlightthickness=S(3), highlightbackground=GOLD, highlightcolor=GOLD)
        try:
            box.configure(relief="raised", bd=S(2))
        except tk.TclError:
            pass

        def pulse(step=0):
            if not box.winfo_exists():
                return
            if step < len(colors):
                box.configure(highlightbackground=colors[step], highlightcolor=colors[step])
                self.after(55, lambda: pulse(step + 1))
            else:
                self.after(70, lambda: self.show_detail(film))
        pulse()

    def card(self, parent, f, r, c):
        w, h = S(170), S(255)
        box = tk.Frame(parent, bg=CARD, cursor="hand2")
        box.grid(row=r, column=c, padx=S(8), pady=S(8), sticky="n")
        cv = tk.Canvas(box, width=w, height=h, highlightthickness=0, bg=CARD)
        cv.pack()
        self.paint(cv, w, h, f)
        cv.create_text(w - S(16), S(18), text="♥", font=F(17, True), tags="heart",
                       fill=ACC if f["title"] in self.fav else "#ffffff")

        def click(e):
            if "heart" in cv.gettags("current"):
                if f["title"] in self.fav:
                    self.fav.discard(f["title"])
                    cv.itemconfig("heart", fill="#ffffff")
                else:
                    self.fav.add(f["title"])
                    cv.itemconfig("heart", fill=ACC)
                    self.toast(f"❤ {f['title']} ditambahkan ke favorit")
            else:
                self.animate_card(box, cv, f)
        cv.bind("<Button-1>", click)
        info = "⭐ %.1f" % f["rate"] if f["status"] == "now" else "Rilis " + f["rilis"]
        for txt, fnt, col in [(f["title"], F(10, True), TXT), (f"{f['genre']} • {f['dur']} mnt", F(9), MUTED),
                              (info, F(9, True), GOLD)]:
            l = tk.Label(box, text=txt, bg=CARD, fg=col, font=fnt, wraplength=w, justify="left", anchor="w")
            l.pack(fill="x", padx=S(4))
            l.bind("<Button-1>", lambda e, f=f: self.show_detail(f))

    def section(self, parent, title, films, action):
        h = tk.Frame(parent, bg=BG)
        h.pack(fill="x", padx=S(30), pady=(S(22), 0))
        tk.Label(h, text=title, bg=BG, fg=TXT, font=("Segoe UI", 17, "bold")).pack(side="left")
        l = tk.Label(h, text="Lihat Semua ›", bg=BG, fg=GOLD, font=F(10, True), cursor="hand2")
        l.pack(side="right")
        l.bind("<Button-1>", lambda e: action())
        g = tk.Frame(parent, bg=BG)
        g.pack(fill="x", padx=S(22))
        for i, f in enumerate(films):
            self.card(g, f, i // 6, i % 6)

    def footer(self, parent):
        f = tk.Frame(parent, bg="#080a14")
        f.pack(fill="x", pady=(S(30), 0))
        tk.Label(f, text="🎬 SINEMA KITA", bg="#080a14", fg=GOLD, font=("Segoe UI", 14, "bold"), pady=S(8)).pack()
        tk.Label(f, text="Tentang Kami  |  Syarat & Ketentuan  |  Kebijakan Privasi  |  Hubungi Kami",
                 bg="#080a14", fg=MUTED, font=F(9)).pack()
        tk.Label(f, text="© 2026 Sinema Kita - Proyek Kuis Praktek", bg="#080a14", fg="#666", font=F(9),
                 pady=S(8)).pack()

    # ------------------------------------------------ BERANDA
    def show_home(self):
        inner = self.scroll_page("home")
        self.hero_films = [f for f in FILMS if f["status"] == "now"][:4]
        self.hero = tk.Canvas(inner, height=S(330), bg=BG, highlightthickness=0)
        self.hero.pack(fill="x")
        self.hero_w = []
        self.hero.bind("<Configure>", lambda e: self.draw_hero())
        self.hero_job = self.after(5000, self.next_hero)
        self.section(inner, "🎞 Sedang Tayang", [f for f in FILMS if f["status"] == "now"][:6],
                     lambda: self.show_list("now"))
        self.section(inner, "✨ Coming Soon", [f for f in FILMS if f["status"] == "soon"],
                     lambda: self.show_list("soon"))
        self.promo_strip(inner)
        self.footer(inner)

    def promo_strip(self, parent):
        tk.Label(parent, text="🎁 Promo Spesial", bg=BG, fg=TXT, font=("Segoe UI", 17, "bold")).pack(
            anchor="w", padx=S(30), pady=(S(24), S(6)))
        row = tk.Frame(parent, bg=BG)
        row.pack(fill="x", padx=S(30))
        for t, d, code, col in PROMOS:
            b = tk.Frame(row, bg=col, cursor="hand2", padx=S(18), pady=S(14))
            b.pack(side="left", padx=(0, S(14)), fill="x", expand=True)
            tk.Label(b, text=t, bg=col, fg="white", font=F(13, True)).pack(anchor="w")
            tk.Label(b, text=d, bg=col, fg="white", font=F(9)).pack(anchor="w")
            tk.Label(b, text="Kode: " + code, bg=col, fg="white", font=F(10, True)).pack(anchor="w", pady=(S(6), 0))
            for w in [b] + b.winfo_children():
                w.bind("<Button-1>", lambda e, c=code: self.copy_code(c))

    def copy_code(self, code):
        self.clipboard_clear()
        self.clipboard_append(code)
        self.toast(f"Kode {code} disalin!")

    def next_hero(self, step=1):
        if self.page != "home":
            return
        self.hero_i = (self.hero_i + step) % len(self.hero_films)
        self.draw_hero()
        if self.hero_job:
            self.after_cancel(self.hero_job)
        self.hero_job = self.after(5000, self.next_hero)

    def draw_hero(self):
        cv = self.hero
        if not cv.winfo_exists():
            return
        for w in self.hero_w:
            w.destroy()
        self.hero_w = []
        cv.delete("all")
        w, h = cv.winfo_width(), S(330)
        if w < 100:
            return
        f = self.hero_films[self.hero_i]
        for i in range(60):
            cv.create_rectangle(w * i / 60, 0, w * (i + 1) / 60 + 1, h, fill=mix(f["c1"], BG, i / 60 * .95), outline="")
        pw, ph = S(200), S(300)
        pc = tk.Canvas(cv, width=pw, height=ph, highlightthickness=0, bg=BG)
        self.paint(pc, pw, ph, f)
        pc.bind("<Button-1>", lambda e: self.show_detail(f))
        cv.create_window(w - S(110), h / 2, window=pc)
        self.hero_w.append(pc)
        x = S(80)
        cv.create_text(x, S(60), text="SEDANG TAYANG", anchor="w", fill=GOLD, font=F(10, True))
        cv.create_text(x, S(110), text=f["title"], anchor="w", fill="#ffffff", font=("Segoe UI", 32, "bold"))
        cv.create_text(x, S(155), text=f"{f['genre']}  •  {f['dur']} menit  •  {f['age']}  •  ⭐ {f['rate']}",
                       anchor="w", fill="#dddddd", font=F(11))
        cv.create_text(x, S(205), text=f["syn"], anchor="nw", fill="#eeeeee", font=F(11), width=w * .5)
        b1 = Btn(cv, "🎟 Pesan Tiket", lambda: self.show_detail(f))
        b2 = Btn(cv, "▶ Trailer", lambda: self.trailer(f), bg="#33384f")
        cv.create_window(x, S(285), window=b1, anchor="w")
        cv.create_window(x + S(170), S(285), window=b2, anchor="w")
        self.hero_w += [b1, b2]
        for sym, xx, st in [("❮", S(28), -1), ("❯", w - S(28), 1)]:
            t = cv.create_text(xx, h / 2, text=sym, fill="#ffffff", font=F(26, True), tags="arrow")
            cv.tag_bind(t, "<Button-1>", lambda e, st=st: self.next_hero(st))
        n = len(self.hero_films)
        for i in range(n):
            cx = w / 2 - (n - 1) * S(12) + i * S(24)
            d = cv.create_oval(cx - S(5), h - S(20), cx + S(5), h - S(10), outline="",
                               fill=GOLD if i == self.hero_i else "#6b7088")
            cv.tag_bind(d, "<Button-1>", lambda e, i=i: self.goto_hero(i))

    def goto_hero(self, i):
        self.hero_i = i - 1
        self.next_hero()

    # ------------------------------------------------ LIST
    def show_list(self, status):
        inner = self.scroll_page("list")
        q = self.query.get().lower().strip()
        tk.Label(inner, text="Sedang Tayang" if status == "now" else "Segera Tayang", bg=BG, fg=TXT,
                 font=("Segoe UI", 22, "bold")).pack(anchor="w", padx=S(30), pady=(S(20), S(6)))
        bar = tk.Frame(inner, bg=BG)
        bar.pack(fill="x", padx=S(30))
        for g in GENRES:
            on = g == self.genre
            Btn(bar, g, lambda g=g: (setattr(self, "genre", g), self.show_list(status)),
                bg=GOLD if on else CARD, fg="#000000" if on else TXT, pady=S(5)).pack(side="left", padx=S(4))
        films = [f for f in FILMS if f["status"] == status and (self.genre == "Semua" or f["genre"] == self.genre)
                 and q in f["title"].lower()]
        sort = ttk.Combobox(bar, values=["Urutkan: Rating", "Urutkan: Judul A-Z"], state="readonly", width=18)
        sort.current(0)
        sort.pack(side="right")

        def do_sort(e=None):
            for w in grid.winfo_children():
                w.destroy()
            fl = sorted(films, key=(lambda f: -f["rate"]) if sort.current() == 0 else (lambda f: f["title"]))
            for i, f in enumerate(fl):
                self.card(grid, f, i // 6, i % 6)
            if not fl:
                tk.Label(grid, text="Film tidak ditemukan.", bg=BG, fg=MUTED, font=F(13)).pack(pady=S(50))
        sort.bind("<<ComboboxSelected>>", do_sort)
        grid = tk.Frame(inner, bg=BG)
        grid.pack(fill="x", padx=S(22), pady=S(10))
        do_sort()
        self.footer(inner)

    # ------------------------------------------------ DETAIL
    def show_detail(self, f):
        inner = self.scroll_page("detail")
        top = tk.Frame(inner, bg=BG)
        top.pack(fill="x", padx=S(40), pady=S(24))
        Btn(inner, "‹ Kembali", self.show_home, bg=CARD, pady=S(5)).place(x=S(10), y=S(2))
        pw, ph = S(300), S(450)
        pc = tk.Canvas(top, width=pw, height=ph, highlightthickness=0, bg=BG)
        pc.pack(side="left", anchor="n")
        self.paint(pc, pw, ph, f)
        right = tk.Frame(top, bg=BG)
        right.pack(side="left", fill="both", expand=True, padx=S(30))
        tk.Label(right, text=f["title"], bg=BG, fg=TXT, font=("Segoe UI", 28, "bold")).pack(anchor="w")
        tk.Label(right, text=f"{f['genre']}  •  {f['dur']} menit  •  {f['year']}  •  {f['age']}", bg=BG, fg=MUTED,
                 font=F(11)).pack(anchor="w", pady=S(4))
        if f["status"] == "now":
            tk.Label(right, text="⭐ %.1f / 10" % f["rate"], bg=BG, fg=GOLD, font=F(14, True)).pack(anchor="w")
        tk.Label(right, text=f["syn"], bg=BG, fg="#dddddd", font=F(11), wraplength=S(620), justify="left").pack(
            anchor="w", pady=S(10))
        row = tk.Frame(right, bg=BG)
        row.pack(anchor="w", pady=S(4))
        Btn(row, "▶ Tonton Trailer", lambda: self.trailer(f), bg="#33384f").pack(side="left", padx=(0, S(8)))
        fav = Btn(row, "", lambda: None, bg=CARD)
        fav.pack(side="left")

        def upd():
            fav.config(text="♥ Favorit" if f["title"] in self.fav else "♡ Favorit",
                       fg=ACC if f["title"] in self.fav else TXT)

        def tog():
            (self.fav.discard if f["title"] in self.fav else self.fav.add)(f["title"])
            upd()
        fav.bind("<Button-1>", lambda e: tog())
        upd()
        if f["status"] == "soon":
            tk.Label(right, text=f"📅 Rilis perdana: {f['rilis']}", bg=BG, fg=GOLD, font=F(13, True)).pack(
                anchor="w", pady=(S(20), S(6)))
            rb = Btn(right, "", lambda: None, bg=ACC)
            rb.pack(anchor="w")

            def rem():
                (self.remind.discard if f["title"] in self.remind else self.remind.add)(f["title"])
                rb.config(text="🔔 Pengingat aktif" if f["title"] in self.remind else "🔔 Ingatkan Saya")
                self.toast("Pengingat diaktifkan" if f["title"] in self.remind else "Pengingat dimatikan")
            rb.bind("<Button-1>", lambda e: rem())
            rb.config(text="🔔 Pengingat aktif" if f["title"] in self.remind else "🔔 Ingatkan Saya")
            return
        tk.Label(right, text="Pilih Tanggal", bg=BG, fg=TXT, font=F(12, True)).pack(anchor="w", pady=(S(16), S(4)))
        dr = tk.Frame(right, bg=BG)
        dr.pack(anchor="w")
        today = datetime.now().date()
        sched = tk.Frame(right, bg=BG)

        def pick(d):
            self.date = d
            self.show_detail(f)
        for i in range(7):
            d = today + timedelta(days=i)
            on = d == self.date
            Btn(dr, f"{HARI[d.weekday()]}\n{d.day} {BULAN[d.month - 1]}", lambda d=d: pick(d),
                bg=GOLD if on else CARD, fg="#000000" if on else TXT, padx=S(12), pady=S(6)).pack(side="left", padx=S(3))
        tk.Label(right, text="Pilih Bioskop & Jam Tayang", bg=BG, fg=TXT, font=F(12, True)).pack(
            anchor="w", pady=(S(16), S(4)))
        now = datetime.now().strftime("%H:%M")
        for name, price, times in CINEMAS:
            box = tk.Frame(right, bg=CARD, padx=S(14), pady=S(10))
            box.pack(fill="x", pady=S(4))
            tk.Label(box, text=name, bg=CARD, fg=TXT, font=F(11, True)).pack(side="left")
            tk.Label(box, text=rp(price), bg=CARD, fg=GOLD, font=F(10, True)).pack(side="right")
            tr = tk.Frame(right, bg=BG)
            tr.pack(anchor="w", pady=(0, S(4)))
            for t in times:
                if self.date == today and t <= now:
                    tk.Label(tr, text=t, bg="#1d2033", fg="#555", font=F(10), padx=S(14), pady=S(6)).pack(
                        side="left", padx=S(3))
                else:
                    Btn(tr, t, lambda n=name, p=price, t=t: self.show_seats(f, n, p, t), bg="#1f6feb",
                        padx=S(14), pady=S(6)).pack(side="left", padx=S(3))
        self.footer(inner)

    def trailer(self, f):
        d = self.dialog("Trailer - " + f["title"], 700, 470)
        cv = tk.Canvas(d, width=S(660), height=S(360), highlightthickness=0, bg="#000000")
        cv.pack(pady=S(10))
        self.paint(cv, S(660), S(360), f)
        st = {"play": False, "pos": 0}

        def render():
            cv.delete("ui")
            cv.create_rectangle(S(20), S(335), S(640), S(341), fill="#444444", outline="", tags="ui")
            cv.create_rectangle(S(20), S(335), S(20) + S(620) * st["pos"] / 100, S(341), fill=ACC, outline="", tags="ui")
            if not st["play"]:
                cv.create_text(S(330), S(170), text="▶", fill="#ffffff", font=F(48, True), tags="ui")

        def tick():
            if not d.winfo_exists():
                return
            if st["play"]:
                st["pos"] = (st["pos"] + 1) % 101
                render()
            d.after(150, tick)

        def toggle():
            st["play"] = not st["play"]
            b.config(text="⏸ Jeda" if st["play"] else "▶ Putar")
            render()
        b = Btn(d, "▶ Putar", toggle)
        b.pack(side="left", padx=S(40))
        Btn(d, "Tutup", d.destroy, bg=CARD).pack(side="right", padx=S(40))
        cv.bind("<Button-1>", lambda e: toggle())
        render()
        tick()

    # ------------------------------------------------ KURSI
    def show_seats(self, f, cinema, price, time):
        if not self.require_login("memesan tiket"):
            return
        inner = self.scroll_page("seats")
        tk.Label(inner, text=f["title"], bg=BG, fg=TXT, font=("Segoe UI", 22, "bold")).pack(pady=(S(18), 0))
        tk.Label(inner, text=f"{cinema}  •  {self.date.strftime('%d-%m-%Y')}  •  {time}", bg=BG, fg=MUTED,
                 font=F(11)).pack()
        sc = tk.Canvas(inner, width=S(560), height=S(50), bg=BG, highlightthickness=0)
        sc.pack(pady=S(14))
        sc.create_arc(S(30), S(10), S(530), S(120), start=0, extent=180, fill="#2a3150", outline="")
        sc.create_text(S(280), S(30), text="L A Y A R", fill="#ffffff", font=F(10, True))
        rows, cols = "ABCDEFGH", 10
        rnd = random.Random(f"{f['title']}{self.date}{time}")
        allseat = [f"{r}{c}" for r in rows for c in range(1, cols + 1)]
        taken = set(rnd.sample(allseat, 24))
        sel = set()
        grid = tk.Frame(inner, bg=BG)
        grid.pack()
        sumv = tk.StringVar()
        btns = {}

        def refresh():
            sumv.set(f"Kursi: {', '.join(sorted(sel)) or '-'}   |   {len(sel)} tiket   |   Total {rp(len(sel) * price)}")
            for s, b in btns.items():
                b.config(bg=GOLD if s in sel else "#3a4160", fg="#000000" if s in sel else "#ffffff")

        def click(s):
            if s in sel:
                sel.discard(s)
            elif len(sel) >= 6:
                self.toast("Maksimal 6 kursi per transaksi")
                return
            else:
                sel.add(s)
            refresh()
        for ri, r in enumerate(rows):
            tk.Label(grid, text=r, bg=BG, fg=MUTED, font=F(10, True), width=2).grid(row=ri, column=0)
            for c in range(1, cols + 1):
                s = f"{r}{c}"
                col = c + (1 if c > 5 else 0)
                if s in taken:
                    tk.Label(grid, text="✕", bg="#5a1a22", fg="#aa5560", width=3, font=F(10, True)).grid(
                        row=ri, column=col, padx=S(3), pady=S(3), ipady=S(3))
                else:
                    b = tk.Label(grid, text=str(c), bg="#3a4160", fg="#ffffff", width=3, font=F(10, True), cursor="hand2")
                    b.grid(row=ri, column=col, padx=S(3), pady=S(3), ipady=S(3))
                    b.bind("<Button-1>", lambda e, s=s: click(s))
                    btns[s] = b
        tk.Label(grid, text="", bg=BG, width=2).grid(row=0, column=6)
        lg = tk.Frame(inner, bg=BG)
        lg.pack(pady=S(12))
        for col, t in [("#3a4160", "Tersedia"), (GOLD, "Dipilih"), ("#5a1a22", "Terisi")]:
            tk.Label(lg, bg=col, width=2).pack(side="left", padx=(S(12), S(4)))
            tk.Label(lg, text=t, bg=BG, fg=MUTED).pack(side="left")
        tk.Label(inner, textvariable=sumv, bg=BG, fg=TXT, font=F(12, True)).pack(pady=S(8))
        rowb = tk.Frame(inner, bg=BG)
        rowb.pack()
        Btn(rowb, "‹ Ganti Jadwal", lambda: self.show_detail(f), bg=CARD).pack(side="left", padx=S(6))

        def go():
            if not sel:
                messagebox.showinfo("Pilih kursi", "Pilih minimal satu kursi.")
                return
            self.order = dict(film=f, cinema=cinema, price=price, time=time, date=self.date, seats=sorted(sel))
            self.show_checkout()
        Btn(rowb, "Lanjut ke Pembayaran ›", go).pack(side="left", padx=S(6))
        refresh()

    # ------------------------------------------------ CHECKOUT
    def show_checkout(self):
        o = self.order
        inner = self.scroll_page("checkout")
        tk.Label(inner, text="Checkout", bg=BG, fg=TXT, font=("Segoe UI", 22, "bold")).pack(pady=S(16))
        body = tk.Frame(inner, bg=BG)
        body.pack(padx=S(60), fill="x")
        left = tk.Frame(body, bg=CARD, padx=S(20), pady=S(16))
        left.pack(side="left", fill="both", expand=True, padx=(0, S(12)))
        right = tk.Frame(body, bg=CARD, padx=S(20), pady=S(16))
        right.pack(side="left", fill="both", expand=True)

        tk.Label(left, text="Data Pemesan", bg=CARD, fg=GOLD, font=F(12, True)).pack(anchor="w")
        ents = {}
        for lbl, val in [("Nama", self.user["name"] if self.user else ""),
                         ("Email", self.user["email"] if self.user else "")]:
            tk.Label(left, text=lbl, bg=CARD, fg=MUTED).pack(anchor="w", pady=(S(6), 0))
            e = tk.Entry(left, bg=BG, fg=TXT, insertbackground=TXT, bd=0, font=F(11))
            e.insert(0, val)
            e.pack(fill="x", ipady=S(6))
            ents[lbl] = e
        tk.Label(left, text="Tambah Snack", bg=CARD, fg=GOLD, font=F(12, True)).pack(anchor="w", pady=(S(14), S(4)))
        qty = {n: tk.IntVar(value=0) for n, _ in SNACKS}
        totv = tk.StringVar()
        voucher = {"code": "", "disc": 0}

        def hitung():
            tiket = o["price"] * len(o["seats"])
            snack = sum(p * qty[n].get() for n, p in SNACKS)
            layan = 3000 * len(o["seats"])
            c = voucher["code"]
            disc = int(tiket * .2) if c == "SINEMA20" else 10000 if c == "HEMAT10" else 0
            total = tiket + snack + layan - disc
            totv.set(f"Tiket ({len(o['seats'])}x)      {rp(tiket)}\nSnack                 {rp(snack)}\n"
                     f"Biaya layanan      {rp(layan)}\nVoucher              -{rp(disc)}\n"
                     f"──────────────────\nTOTAL                 {rp(total)}")
            return tiket, snack, layan, disc, total
        for n, p in SNACKS:
            r = tk.Frame(left, bg=CARD)
            r.pack(fill="x", pady=S(2))
            tk.Label(r, text=f"{n} ({rp(p)})", bg=CARD, fg=TXT).pack(side="left")
            Btn(r, "+", lambda n=n: (qty[n].set(qty[n].get() + 1), hitung()), bg="#1f6feb", padx=S(10), pady=S(2)).pack(
                side="right")
            tk.Label(r, textvariable=qty[n], bg=CARD, fg=GOLD, width=3, font=F(11, True)).pack(side="right")
            Btn(r, "−", lambda n=n: (qty[n].set(max(0, qty[n].get() - 1)), hitung()), bg="#444a66", padx=S(10),
                pady=S(2)).pack(side="right")
        tk.Label(left, text="Kode Voucher", bg=CARD, fg=MUTED).pack(anchor="w", pady=(S(12), 0))
        vr = tk.Frame(left, bg=CARD)
        vr.pack(fill="x")
        ve = tk.Entry(vr, bg=BG, fg=TXT, insertbackground=TXT, bd=0, font=F(11))
        ve.pack(side="left", fill="x", expand=True, ipady=S(6))

        def pakai():
            c = ve.get().strip().upper()
            if c in ("SINEMA20", "HEMAT10"):
                voucher["code"] = c
                self.toast(f"Voucher {c} dipakai")
            else:
                voucher["code"] = ""
                self.toast("Kode voucher tidak valid")
            hitung()
        Btn(vr, "Pakai", pakai, bg=GOLD, fg="#000000", pady=S(4)).pack(side="left", padx=S(6))

        f = o["film"]
        tk.Label(right, text="Ringkasan Pesanan", bg=CARD, fg=GOLD, font=F(12, True)).pack(anchor="w")
        tk.Label(right, text=f"{f['title']}\n{o['cinema']}\n{o['date'].strftime('%d-%m-%Y')} • {o['time']}\n"
                             f"Kursi: {', '.join(o['seats'])}", bg=CARD, fg=TXT, justify="left", font=F(11)).pack(
            anchor="w", pady=S(6))
        tk.Label(right, textvariable=totv, bg=CARD, fg=TXT, justify="left", font=("Consolas", 11)).pack(anchor="w")
        tk.Label(right, text="Metode Pembayaran", bg=CARD, fg=GOLD, font=F(12, True)).pack(anchor="w", pady=(S(14), 0))
        pay = tk.StringVar(value=PAYS[0])
        info = tk.StringVar()

        def pinfo():
            p = pay.get()
            info.set("Nomor VA: 8808 " + "".join(random.choice("0123456789") for _ in range(10))
                     if "VA" in p else "Kartu Kredit: Visa/Mastercard" if "Kartu" in p else f"Bayar lewat aplikasi {p}")
        for p in PAYS:
            tk.Radiobutton(right, text=p, variable=pay, value=p, command=pinfo, bg=CARD, fg=TXT, selectcolor=BG,
                           activebackground=CARD, activeforeground=GOLD, font=F(11)).pack(anchor="w")
        tk.Label(right, textvariable=info, bg=CARD, fg=GOLD, font=F(10)).pack(anchor="w", pady=S(4))
        pinfo()
        busy = {"x": False}

        def bayar():
            if busy["x"]:
                return
            if not ents["Nama"].get().strip() or "@" not in ents["Email"].get():
                messagebox.showwarning("Lengkapi", "Isi nama dan email yang valid.")
                return
            busy["x"] = True
            self.toast("Memproses pembayaran…")
            total = hitung()[4]
            code = "SK" + "".join(random.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(6))
            order = dict(o, code=code, total=total, pay=pay.get(), name=ents["Nama"].get().strip(),
                         snack={n: qty[n].get() for n, _ in SNACKS if qty[n].get()})
            self.after(1200, lambda: self.finish(order))
        bb = tk.Frame(inner, bg=BG)
        bb.pack(pady=S(18))
        Btn(bb, "‹ Kembali", lambda: self.show_seats(f, o["cinema"], o["price"], o["time"]), bg=CARD).pack(
            side="left", padx=S(6))
        Btn(bb, "💳 Bayar Sekarang", bayar, bg=ACC, padx=S(40)).pack(side="left", padx=S(6))
        hitung()

    def finish(self, order):
        self.orders.append(order)
        self.show_ticket(order)

    # ------------------------------------------------ E-TIKET
    def show_ticket(self, o):
        inner = self.scroll_page("ticket")
        tk.Label(inner, text="✔ Pembayaran Berhasil!", bg=BG, fg="#3ddc84", font=("Segoe UI", 22, "bold")).pack(
            pady=(S(20), S(4)))
        tk.Label(inner, text="E-Tiket Anda", bg=BG, fg=MUTED, font=F(11)).pack()
        t = tk.Frame(inner, bg=CARD, padx=S(20), pady=S(20))
        t.pack(pady=S(14))
        pc = tk.Canvas(t, width=S(170), height=S(255), highlightthickness=0, bg=CARD)
        pc.pack(side="left")
        self.paint(pc, S(170), S(255), o["film"])
        d = tk.Frame(t, bg=CARD)
        d.pack(side="left", padx=S(24))
        tk.Label(d, text=o["film"]["title"], bg=CARD, fg=TXT, font=("Segoe UI", 18, "bold")).pack(anchor="w")
        snack = ", ".join(f"{n} x{q}" for n, q in o["snack"].items()) or "-"
        tk.Label(d, text=f"Kode Booking : {o['code']}\nAtas Nama    : {o['name']}\nBioskop      : {o['cinema']}\n"
                         f"Jadwal       : {o['date'].strftime('%d-%m-%Y')} • {o['time']}\n"
                         f"Kursi        : {', '.join(o['seats'])}\nSnack        : {snack}\n"
                         f"Pembayaran   : {o['pay']}\nTotal        : {rp(o['total'])}",
                 bg=CARD, fg=TXT, justify="left", font=("Consolas", 11)).pack(anchor="w", pady=S(8))
        bc = tk.Canvas(d, width=S(330), height=S(60), bg="#ffffff", highlightthickness=0)
        bc.pack(anchor="w")
        rnd = random.Random(o["code"])
        x = S(8)
        while x < S(320):
            w = rnd.choice([1, 2, 3]) * SC
            bc.create_rectangle(x, S(6), x + w, S(54), fill="#000000", outline="")
            x += w + rnd.choice([1, 2, 3]) * SC
        b = tk.Frame(inner, bg=BG)
        b.pack(pady=S(10))
        Btn(b, "🖨 Cetak Tiket", lambda: self.print_ticket(o), bg=ACC).pack(side="left", padx=S(6))
        Btn(b, "🏠 Beranda", self.show_home, bg=CARD).pack(side="left", padx=S(6))
        Btn(b, "🎟 Tiket Saya", self.show_tickets).pack(side="left", padx=S(6))
        self.ticket_beep()

    def ticket_beep(self):
        """Bunyi konfirmasi saat e-tiket ditampilkan."""
        try:
            import winsound
            winsound.Beep(1350, 130)
            winsound.Beep(1750, 170)
        except Exception:
            try:
                self.bell()
            except Exception:
                pass

    def print_ticket(self, order):
        """Buat tiket HTML yang siap dicetak melalui browser."""
        folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tiket_cetak")
        os.makedirs(folder, exist_ok=True)
        safe_code = re.sub(r"[^A-Za-z0-9_-]", "", str(order["code"]))
        path = os.path.join(folder, f"tiket_{safe_code}.html")
        seats = ", ".join(order["seats"])
        snacks = ", ".join(f"{name} x{qty}" for name, qty in order["snack"].items()) or "-"
        rows = [
            ("Kode Booking", order["code"]),
            ("Nama", order["name"]),
            ("Film", order["film"]["title"]),
            ("Bioskop", order["cinema"]),
            ("Tanggal", order["date"].strftime("%d-%m-%Y")),
            ("Jam", order["time"]),
            ("Kursi", seats),
            ("Snack", snacks),
            ("Pembayaran", order["pay"]),
            ("Total", rp(order["total"])),
        ]
        body = "".join(
            f"<tr><th>{html.escape(str(k))}</th><td>{html.escape(str(v))}</td></tr>"
            for k, v in rows
        )
        document = f"""<!doctype html><html lang="id"><head><meta charset="utf-8">
        <title>E-Tiket {html.escape(str(order['code']))}</title>
        <style>
        @page {{ size: A5 portrait; margin: 12mm; }}
        body {{ font-family: 'Segoe UI', Arial, sans-serif; color:#172033; background:#fff; }}
        .ticket {{ max-width:650px; margin:20px auto; border:2px dashed #26334d; border-radius:16px; padding:26px; }}
        h1 {{ margin:0; color:#d9233a; letter-spacing:2px; }}
        .sub {{ color:#68738a; margin:6px 0 20px; }}
        table {{ width:100%; border-collapse:collapse; }}
        th,td {{ text-align:left; padding:9px 5px; border-bottom:1px solid #e4e8ef; }}
        th {{ width:36%; color:#68738a; }}
        .code {{ margin-top:20px; padding:14px; background:#f1f4f8; text-align:center;
                 font-size:22px; font-weight:700; letter-spacing:3px; }}
        .note {{ text-align:center; color:#68738a; font-size:12px; margin-top:18px; }}
        @media print {{ .noprint {{ display:none; }} .ticket {{ margin:0 auto; }} }}
        </style></head><body><div class="ticket">
        <h1>SINEMA KITA</h1><div class="sub">E-TIKET BIOSKOP • Tunjukkan tiket ini saat masuk studio</div>
        <table>{body}</table><div class="code">{html.escape(str(order['code']))}</div>
        <div class="note">Terima kasih telah memesan di SINEMA KITA</div>
        </div><div class="noprint" style="text-align:center"><button onclick="window.print()">Cetak Tiket</button></div>
        <script>window.onload=()=>setTimeout(()=>window.print(),350);</script></body></html>"""
        with open(path, "w", encoding="utf-8") as file:
            file.write(document)
        webbrowser.open("file:///" + os.path.abspath(path).replace("\\", "/"))
        self.toast("Tiket siap dicetak")

    def show_tickets(self):
        if not self.require_login("melihat tiket"):
            return
        inner = self.scroll_page("tickets")
        tk.Label(inner, text="Tiket Saya", bg=BG, fg=TXT, font=("Segoe UI", 22, "bold")).pack(
            anchor="w", padx=S(40), pady=S(20))
        if not self.orders:
            tk.Label(inner, text="Belum ada tiket. Yuk pesan film favoritmu!", bg=BG, fg=MUTED, font=F(12)).pack(
                pady=S(30))
            Btn(inner, "Cari Film", lambda: self.show_list("now")).pack()
            return
        for o in list(self.orders):
            r = tk.Frame(inner, bg=CARD, padx=S(14), pady=S(10))
            r.pack(fill="x", padx=S(40), pady=S(6))
            pc = tk.Canvas(r, width=S(70), height=S(105), highlightthickness=0, bg=CARD)
            pc.pack(side="left")
            self.paint(pc, S(70), S(105), o["film"])
            tk.Label(r, text=f"{o['film']['title']}\n{o['date'].strftime('%d-%m-%Y')} • {o['time']} • "
                             f"Kursi {', '.join(o['seats'])}\nKode: {o['code']}  •  {rp(o['total'])}",
                     bg=CARD, fg=TXT, justify="left", font=F(11)).pack(side="left", padx=S(14))
            Btn(r, "Batalkan", lambda o=o: self.cancel(o), bg="#444a66").pack(side="right", padx=S(4))
            Btn(r, "Lihat Tiket", lambda o=o: self.show_ticket(o)).pack(side="right", padx=S(4))

    def cancel(self, o):
        if messagebox.askyesno("Batalkan", f"Batalkan pesanan {o['code']}?"):
            self.orders.remove(o)
            self.toast("Pesanan dibatalkan")
            self.show_tickets()

    # ------------------------------------------------ PROMO
    def show_promo(self):
        inner = self.scroll_page("promo")
        tk.Label(inner, text="Promo", bg=BG, fg=TXT, font=("Segoe UI", 22, "bold")).pack(anchor="w", padx=S(40),
                                                                                       pady=S(20))
        for t, d, code, col in PROMOS:
            b = tk.Frame(inner, bg=col, padx=S(24), pady=S(18))
            b.pack(fill="x", padx=S(40), pady=S(8))
            tk.Label(b, text=t, bg=col, fg="white", font=F(16, True)).pack(anchor="w")
            tk.Label(b, text=d, bg=col, fg="white", font=F(11)).pack(anchor="w")
            Btn(b, f"Salin Kode: {code}", lambda c=code: self.copy_code(c), bg="#000000").pack(anchor="w", pady=S(8))
        self.footer(inner)


if __name__ == "__main__":
    App().mainloop()
