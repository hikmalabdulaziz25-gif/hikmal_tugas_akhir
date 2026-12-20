"""SIBANTU - Aplikasi DESKTOP seleksi penerima bansos (SPK metode SAW).
Install : pip install customtkinter
Jalankan: python main.py      Login: admin / admin123
"""
import sqlite3
import csv
import hashlib
import hmac
import os
import sys
import datetime
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import customtkinter as ctk

BASE = (os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "SIBANTU")
        if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__)))
os.makedirs(BASE, exist_ok=True)
DB = os.path.join(BASE, "bansos.db")
ACC, ACC2 = "#38bdf8", "#0284c7"
TERANG = dict(SIDE="#0f2a43", BG="#f2f5f9", CARD="#ffffff", INK="#16213a", MUT="#6b7a90", BORDER="#e3e9f0",
              BORDER2="#d5dde7", FIELD="#f4f7fa", ZEBRA="#f6f9fc", HOVER="#e6f1fb", SEL="#a9d8ff", GARIS="#dbe3ec",
              T_TOTAL="#e5e7ff", T_LAYAK="#d6ecff", T_PERTIMBANGAN="#fff3bf", T_TIDAK="#ffe8d6")
GELAP = dict(SIDE="#08121f", BG="#0c1726", CARD="#142339", INK="#e6eef7", MUT="#8fa5bb", BORDER="#233a56",
             BORDER2="#2c4767", FIELD="#0e1b2d", ZEBRA="#112036", HOVER="#1b3350", SEL="#1f5f94", GARIS="#233a56",
             T_TOTAL="#2a2d66", T_LAYAK="#17446b", T_PERTIMBANGAN="#5c4a0f", T_TIDAK="#5c2e14")
# Nama-nama warna didaftarkan di sini agar editor (Pylance) tidak menandainya kuning;
# nilainya diganti otomatis oleh pasang_tema() sesuai mode terang/gelap.
SIDE, BG, CARD, INK, MUT, BORDER, BORDER2, FIELD, ZEBRA, HOVER, SEL, GARIS, T_TOTAL, T_LAYAK, T_PERTIMBANGAN, T_TIDAK = (
    TERANG[k] for k in ("SIDE", "BG", "CARD", "INK", "MUT", "BORDER", "BORDER2", "FIELD", "ZEBRA", "HOVER", "SEL",
                        "GARIS", "T_TOTAL", "T_LAYAK", "T_PERTIMBANGAN", "T_TIDAK"))
TEMA_FILE = os.path.join(BASE, "tema.txt")
MODE_GELAP = False


def pasang_tema(gelap):
    """Ganti seluruh palet warna (dan ingat pilihannya di tema.txt)."""
    global MODE_GELAP
    MODE_GELAP = gelap
    globals().update(GELAP if gelap else TERANG)
    ctk.set_appearance_mode("dark" if gelap else "light")
    try:
        with open(TEMA_FILE, "w") as f:
            f.write("gelap" if gelap else "terang")
    except OSError:
        pass


try:
    with open(TEMA_FILE) as _f:
        pasang_tema(_f.read().strip() == "gelap")
except OSError:
    pasang_tema(False)
FONT = "Segoe UI"

# ---------- Kriteria, bobot, skor (skor 5 = paling membutuhkan) ----------
BOBOT = {"umur": .10, "pekerjaan": .10, "status": .05, "desil": .20, "rumah": .15,
         "tanggungan": .10, "pendapatan": .15, "pendidikan": .05, "disabilitas": .05, "aset": .05}
LABEL = {"umur": "Umur", "pekerjaan": "Pekerjaan", "status": "Status", "desil": "Desil", "rumah": "Rumah",
         "tanggungan": "Tanggungan", "pendapatan": "Pendapatan", "pendidikan": "Pendidikan",
         "disabilitas": "Disabilitas", "aset": "Aset"}
BOBOT_DEFAULT = dict(BOBOT)
CFG = {"layak": .75, "timbang": .55, "kuota": 0}
OPT = {
    "pekerjaan": {"Tidak bekerja": 5, "Buruh harian": 4, "Petani/Nelayan": 3, "Pedagang kecil": 2, "Karyawan/PNS": 1},
    "status": {"Cerai hidup/mati": 5, "Kawin": 4, "Belum kawin": 2},
    "rumah": {"Tidak layak huni": 5, "Semi permanen": 3, "Permanen": 1},
    "pendidikan": {"Tidak sekolah/SD": 5, "SMP": 4, "SMA": 3, "Diploma/Sarjana": 1},
    "disabilitas": {"Ya": 5, "Tidak": 1},
    "aset": {"Tidak ada": 5, "Sedikit": 3, "Banyak": 1},
}
FIELDS = [("nama", "Nama lengkap", "text"), ("nik", "NIK", "text"), ("umur", "Umur (tahun)", "int"),
          ("pekerjaan", "Pekerjaan", "pilih"), ("status", "Status perkawinan", "pilih"),
          ("desil", "Desil (1-10)", "int"), ("rumah", "Kondisi rumah", "pilih"),
          ("tanggungan", "Jumlah tanggungan", "int"), ("pendapatan", "Pendapatan per bulan (Rp)", "int"),
          ("pendidikan", "Pendidikan terakhir", "pilih"), ("disabilitas", "Disabilitas", "pilih"),
          ("aset", "Kepemilikan aset", "pilih")]
COLS = [f[0] for f in FIELDS]


def skor(r):
    u, d, t, p = r["umur"], r["desil"], r["tanggungan"], r["pendapatan"]
    return {
        "umur": 5 if u >= 60 else 4 if u >= 50 else 3 if u >= 40 else 2 if u >= 25 else 1,
        "pekerjaan": OPT["pekerjaan"][r["pekerjaan"]], "status": OPT["status"][r["status"]],
        "desil": {1: 5, 2: 4, 3: 3, 4: 2}.get(d, 1), "rumah": OPT["rumah"][r["rumah"]],
        "tanggungan": 5 if t >= 5 else 4 if t == 4 else 3 if t == 3 else 2 if t == 2 else 1,
        "pendapatan": 5 if p < 500_000 else 4 if p < 1_000_000 else 3 if p < 2_000_000 else 2 if p < 3_000_000 else 1,
        "pendidikan": OPT["pendidikan"][r["pendidikan"]], "disabilitas": OPT["disabilitas"][r["disabilitas"]],
        "aset": OPT["aset"][r["aset"]],
    }


def saw(rows):
    """Normalisasi r = x / 5 (skor maksimum); nilai V = sum(bobot * r)."""
    data = [(r, skor(r)) for r in rows]
    if not data:
        return []
    mx = {k: 5 for k in BOBOT}  # skor maksimum tetap, jadi nilai tidak bergantung jumlah data
    out = []
    for r, s in data:
        n = {k: s[k] / mx[k] for k in BOBOT}
        v = sum(BOBOT[k] * n[k] for k in BOBOT)
        st = "Layak" if v >= CFG["layak"] else "Dipertimbangkan" if v >= CFG["timbang"] else "Tidak layak"
        out.append({"r": r, "n": n, "v": v, "status": st})
    out.sort(key=lambda x: -x["v"])
    for i, x in enumerate(out, 1):
        x["rank"] = i
        k = CFG["kuota"]
        x["putusan"] = "-" if x["status"] != "Layak" else ("Penerima" if not k or i <= k else "Cadangan")
    return out


# ---------- Keamanan password ----------
def hash_pw(pw, salt=None):
    salt = salt or os.urandom(16).hex()
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 120_000).hex()
    return f"{salt}${h}"


def cek_pw(pw, tersimpan):
    return hmac.compare_digest(hash_pw(pw, tersimpan.split("$")[0]), tersimpan)


# ---------- Database ----------
con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
con.execute("""CREATE TABLE IF NOT EXISTS warga(id INTEGER PRIMARY KEY AUTOINCREMENT, nama TEXT, nik TEXT,
    umur INT, pekerjaan TEXT, status TEXT, desil INT, rumah TEXT, tanggungan INT, pendapatan INT,
    pendidikan TEXT, disabilitas TEXT, aset TEXT)""")
con.execute("CREATE TABLE IF NOT EXISTS pengguna(username TEXT PRIMARY KEY, sandi TEXT, peran TEXT)")
con.execute("CREATE TABLE IF NOT EXISTS riwayat(id INTEGER PRIMARY KEY AUTOINCREMENT, waktu TEXT, pengguna TEXT, aksi TEXT)")
con.execute("CREATE TABLE IF NOT EXISTS konfig(kunci TEXT PRIMARY KEY, nilai TEXT)")
if con.execute("SELECT COUNT(*) FROM pengguna").fetchone()[0] == 0:
    con.execute("INSERT INTO pengguna VALUES(?,?,?)", ("admin", hash_pw("admin123"), "admin"))
    con.commit()
if con.execute("SELECT COUNT(*) FROM warga").fetchone()[0] == 0:
    demo = [("Siti Aminah", "1207010101", 62, "Tidak bekerja", "Cerai hidup/mati", 1, "Tidak layak huni", 4, 300000, "Tidak sekolah/SD", "Tidak", "Tidak ada"),
            ("Budi Santoso", "1207010102", 45, "Buruh harian", "Kawin", 2, "Semi permanen", 5, 900000, "SMP", "Tidak", "Sedikit"),
            ("Rina Hutapea", "1207010103", 33, "Pedagang kecil", "Kawin", 4, "Semi permanen", 3, 1800000, "SMA", "Tidak", "Sedikit"),
            ("Agus Purba", "1207010104", 52, "Petani/Nelayan", "Kawin", 3, "Semi permanen", 4, 1200000, "Tidak sekolah/SD", "Ya", "Sedikit"),
            ("Dewi Lestari", "1207010105", 29, "Karyawan/PNS", "Belum kawin", 7, "Permanen", 1, 4500000, "Diploma/Sarjana", "Tidak", "Banyak")]
    con.executemany(f"INSERT INTO warga({','.join(COLS)}) VALUES({','.join('?' * 12)})", demo)
    con.commit()


SESI = {"user": "", "peran": ""}


def catat(aksi):
    con.execute("INSERT INTO riwayat(waktu, pengguna, aksi) VALUES(?,?,?)",
                (datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), SESI["user"], aksi))
    con.commit()


def muat_konfig():
    def baca(kunci, awal):
        r = con.execute("SELECT nilai FROM konfig WHERE kunci=?", (kunci,)).fetchone()
        return float(r[0]) if r else awal
    for k in BOBOT:
        BOBOT[k] = baca("w_" + k, BOBOT_DEFAULT[k])
    CFG["layak"], CFG["timbang"] = baca("c_layak", .75), baca("c_timbang", .55)
    CFG["kuota"] = int(baca("c_kuota", 0))


def simpan_konfig(bobot, layak, timbang, kuota):
    data = {"w_" + k: v for k, v in bobot.items()}
    data.update(c_layak=layak, c_timbang=timbang, c_kuota=kuota)
    con.executemany("INSERT OR REPLACE INTO konfig VALUES(?,?)", [(k, str(v)) for k, v in data.items()])
    con.commit()
    muat_konfig()


def cadangan_otomatis():
    """Salin database ke folder cadangan (maksimal 7 file terakhir)."""
    try:
        d = os.path.join(BASE, "cadangan")
        os.makedirs(d, exist_ok=True)
        dst = sqlite3.connect(os.path.join(d, f"auto_{datetime.date.today():%Y%m%d}.db"))
        con.backup(dst)
        dst.close()
        for f in sorted(x for x in os.listdir(d) if x.startswith("auto_"))[:-7]:
            os.remove(os.path.join(d, f))
    except Exception:
        pass


def path_foto(u):
    return os.path.join(BASE, f"foto_{u}.png")


def foto_bulat(u, ukuran):
    """CTkImage foto profil berbentuk bulat, atau None bila pengguna belum punya foto."""
    p = path_foto(u)
    if not os.path.exists(p):
        return None
    try:
        from PIL import Image, ImageDraw
        im = Image.open(p).convert("RGBA").resize((ukuran * 2, ukuran * 2))
        m = Image.new("L", im.size, 0)
        ImageDraw.Draw(m).ellipse((0, 0) + im.size, fill=255)
        im.putalpha(m)
        return ctk.CTkImage(light_image=im, dark_image=im, size=(ukuran, ukuran))
    except Exception:
        return None


def simpan_foto(u, sumber):
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(sumber)).convert("RGB")
    ImageOps.fit(im, (400, 400)).save(path_foto(u), "PNG")


muat_konfig()


def semua():
    return [dict(r) for r in con.execute("SELECT * FROM warga")]


def rp(n):
    return "Rp " + f"{n:,}".replace(",", ".")


# ---------- UI helper ----------
def style_tree():
    s = ttk.Style()
    s.theme_use("clam")
    s.configure("Treeview", rowheight=34, font=(FONT, 11), background="white", fieldbackground="white",
                foreground=INK, borderwidth=0)
    s.configure("Treeview.Heading", font=(FONT, 11, "bold"), background="#eef3f8", foreground=MUT,
                relief="flat", padding=8)
    s.map("Treeview", background=[("selected", "#cfe9ff")], foreground=[("selected", INK)])




class GridTabel:
    """Tabel dengan garis sel jelas: header navy, baris belang, hover, dan klik untuk memilih baris."""
    def __init__(self, parent, cols, widths, height, ondbl=None):
        self.ondbl = ondbl
        self.frame = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=16, border_width=1, border_color=BORDER)
        sf = ctk.CTkScrollableFrame(self.frame, fg_color=CARD, corner_radius=16, height=height * 38)
        sf.pack(fill="both", expand=True, padx=4, pady=4)
        self.g = tk.Frame(sf, bg=GARIS)
        self.g.pack(fill="x", padx=8, pady=8)
        self.rows, self.n, self.sel = {}, 0, None
        for j, (c, w) in enumerate(zip(cols, widths)):
            self.g.grid_columnconfigure(j, weight=w, minsize=w)
            tk.Label(self.g, text=c, bg=SIDE, fg="white", font=(FONT, 11, "bold"), anchor="w",
                     padx=12, pady=10).grid(row=0, column=j, sticky="nsew", padx=(0, 1), pady=(0, 1))

    def insert(self, _p, _pos, iid=None, values=(), tags=()):
        self.n += 1
        iid = str(iid if iid is not None else self.n)
        tint = {"Layak": T_LAYAK, "Dipertimbangkan": T_PERTIMBANGAN, "Tidak layak": T_TIDAK}
        base = tint[tags[0]] if tags and tags[0] in tint else (CARD if self.n % 2 else ZEBRA)
        cells = []
        for j, v in enumerate(values):
            l = tk.Label(self.g, text=str(v), bg=base, fg=INK, font=(FONT, 11), anchor="w", padx=12, pady=9)
            l.grid(row=self.n, column=j, sticky="nsew", padx=(0, 1), pady=(0, 1))
            l.bind("<Button-1>", lambda e, i=iid: self.pilih(i))
            l.bind("<Double-Button-1>", lambda e, i=iid: self.ondbl(i) if self.ondbl else None)
            l.bind("<Enter>", lambda e, i=iid: self.warna(i, True))
            l.bind("<Leave>", lambda e, i=iid: self.warna(i, False))
            cells.append(l)
        self.rows[iid] = (cells, base)

    def warna(self, i, hover):
        if i not in self.rows:
            return
        cells, base = self.rows[i]
        c = SEL if self.sel == i else (HOVER if hover else base)
        for l in cells:
            l.configure(bg=c)

    def pilih(self, i):
        lama, self.sel = self.sel, i
        if lama:
            self.warna(lama, False)
        self.warna(i, False)

    def selection(self):
        return (self.sel,) if self.sel in self.rows else ()

    def get_children(self):
        return list(self.rows)

    def delete(self, *ids):
        for i in ids:
            for l in self.rows.pop(i, ([], ""))[0]:
                l.destroy()
        if not self.rows:
            self.n, self.sel = 0, None

    def tag_configure(self, *a, **k):
        pass


def tabel(parent, cols, widths, rows, height=10, ondbl=None):
    """rows = [(iid, values, tag)] -> (frame, tabel)"""
    t = GridTabel(parent, cols, widths, height, ondbl)
    for iid, vals, tag in rows:
        t.insert("", "end", iid=iid, values=vals, tags=(tag,) if tag else ())
    return t.frame, t


def gambar_batik(cv, w, h):
    """Latar navy polos + motif kawung halus (makin jelas ke bawah) + teks bertumpuk rapi."""
    def mix(c1, c2, t):
        a = [int(c1[k:k + 2], 16) for k in (1, 3, 5)]
        b = [int(c2[k:k + 2], 16) for k in (1, 3, 5)]
        return "#%02x%02x%02x" % tuple(int(a[k] + (b[k] - a[k]) * t) for k in range(3))

    step, a, b = 64, 10, 16
    for off in (0, step // 2):
        for cy in range(off - step, h + step, step):
            warna = mix(SIDE, "#2b6a8c", max(0.0, min(1.0, cy / h)) ** 1.6)
            for cx in range(off - step, w + step, step):
                for box in ((cx - a, cy - 2 * b, cx + a, cy), (cx - a, cy, cx + a, cy + 2 * b),
                            (cx - 2 * b, cy - a, cx, cy + a), (cx, cy - a, cx + 2 * b, cy + a)):
                    cv.create_oval(*box, outline=warna, width=1)
    cv.create_text(44, 48, text="SIBANTU", anchor="nw", fill=ACC, font=(FONT, 16, "bold"))
    y = 150
    cv.create_rectangle(44, y, 92, y + 4, fill=ACC, outline="")
    y += 26

    def teks(txt, fnt, warna, gap):
        nonlocal y
        i = cv.create_text(44, y, text=txt, anchor="nw", fill=warna, font=fnt, width=w - 88)
        y = cv.bbox(i)[3] + gap

    teks("Bansos tepat sasaran,\ndihitung adil.", (FONT, 26, "bold"), "white", 14)
    teks("Sistem pendukung keputusan penerima bantuan sosial dengan metode SAW.", (FONT, 12), "#9fb8cc", 22)
    for t in ("Penilaian 10 kriteria", "Perhitungan metode SAW", "Data tersimpan dan bisa diekspor"):
        teks("•  " + t, (FONT, 12), "#d7e6f2", 6)


def grafik_batang(cv, data):
    """Grafik batang horizontal peringkat; digambar ulang saat ukuran berubah."""
    cv.delete("all")
    w = cv.winfo_width()
    if w < 80:
        return
    if not data:
        cv.create_text(10, 30, text="Belum ada data", anchor="w", fill=MUT, font=(FONT, 12))
        return
    warna = {"Layak": ACC, "Dipertimbangkan": "#f59f00", "Tidak layak": "#e8590c"}
    x0, lebar = 150, w - 150 - 64
    for i, (nama, v, st) in enumerate(data):
        y = 4 + i * 30
        cv.create_text(0, y + 12, text=f"{i + 1}. {nama}"[:20], anchor="w", fill=INK, font=(FONT, 11))
        cv.create_rectangle(x0, y + 3, x0 + lebar, y + 21, fill=BORDER, outline="")
        cv.create_rectangle(x0, y + 3, x0 + max(4, lebar * v), y + 21, fill=warna[st], outline="")
        cv.create_text(x0 + lebar + 8, y + 12, text=f"{v:.3f}", anchor="w", fill=INK, font=(FONT, 11, "bold"))


def buat_pdf(path, judul, sub, header, lebar, rows):
    """Tulis PDF tabel sederhana (tanpa pustaka tambahan). Kolom terakhir = status."""
    W, H, M, RH = 595, 842, 40, 22
    tint = {"Layak": "#d6ecff", "Dipertimbangkan": "#fff3bf", "Tidak layak": "#ffe8d6"}

    def rgb(hx):
        return " ".join(f"{int(hx[k:k + 2], 16) / 255:.3f}" for k in (1, 3, 5))

    def esc(t):
        t = str(t).encode("cp1252", "replace").decode("cp1252")
        return t.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    def teks(x, y, ukuran, t, tebal=False, warna="#16213a"):
        return f"BT /F{2 if tebal else 1} {ukuran} Tf {rgb(warna)} rg {x:.1f} {y:.1f} Td ({esc(t)}) Tj ET"

    def kotak(x, y, w, h, warna):
        return f"{rgb(warna)} rg {x:.1f} {y:.1f} {w:.1f} {h:.1f} re f"

    def garis(x1, y1, x2, y2, warna="#cbd5e1"):
        return f"{rgb(warna)} RG 0.5 w {x1:.1f} {y1:.1f} m {x2:.1f} {y2:.1f} l S"

    cap1, cap2 = int((H - 135 - 50) // RH) - 1, int((H - 60 - 50) // RH) - 1
    bagian, sisa = [rows[:cap1]], rows[cap1:]
    while sisa:
        bagian.append(sisa[:cap2])
        sisa = sisa[cap2:]
    halaman = []
    for n, ch in enumerate(bagian, 1):
        c, top = [], H - 60
        if n == 1:
            c += [kotak(0, H - 110, W, 110, "#0f2a43"), kotak(0, H - 114, W, 4, "#38bdf8"),
                  teks(M, H - 55, 21, judul, True, "#ffffff"), teks(M, H - 80, 8.5, sub, False, "#bcd6ee")]
            top = H - 135
        c.append(kotak(M, top - RH, sum(lebar), RH, "#0f2a43"))
        x = M
        for hd, w_ in zip(header, lebar):
            c.append(teks(x + 6, top - RH + 7, 9.5, hd, True, "#ffffff"))
            x += w_
        for k, r in enumerate(ch):
            yy = top - RH * (k + 2)
            c.append(kotak(M, yy, sum(lebar), RH, tint.get(r[-1], "#ffffff" if k % 2 == 0 else "#f6f9fc")))
            c.append(garis(M, yy, M + sum(lebar), yy))
            x = M
            for ci, (v, w_) in enumerate(zip(r, lebar)):
                c.append(teks(x + 6, yy + 7, 9.5, str(v)[:max(4, int(w_ / 5.2))], ci == len(r) - 1))
                x += w_
        bawah = top - RH * (len(ch) + 1)
        x = M
        for w_ in (0,) + tuple(lebar):
            x += w_
            c.append(garis(x, top, x, bawah))
        c.append(teks(M, 28, 8, f"SIBANTU  -  Halaman {n} dari {len(bagian)}", False, "#6b7a90"))
        halaman.append("\n".join(c))
    kids = " ".join(f"{5 + 2 * i} 0 R" for i in range(len(halaman)))
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", f"<< /Type /Pages /Kids [{kids}] /Count {len(halaman)} >>".encode(),
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>"]
    for i, st in enumerate(halaman):
        data = st.encode("cp1252", "replace")
        objs.append((f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {W} {H}] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> "
                     f"/Contents {6 + 2 * i} 0 R >>").encode())
        objs.append(f"<< /Length {len(data)} >>\nstream\n".encode() + data + b"\nendstream")
    out, offs = bytearray(b"%PDF-1.4\n"), []
    for i, o in enumerate(objs, 1):
        offs.append(len(out))
        out += f"{i} 0 obj\n".encode() + o + b"\nendobj\n"
    xr = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    for o in offs:
        out += f"{o:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xr}\n%%EOF".encode()
    with open(path, "wb") as f:
        f.write(out)


def ekspor(nama, header, rows):
    """Simpan ke file CSV (pemisah titik koma, langsung terbaca di Excel)."""
    p = filedialog.asksaveasfilename(defaultextension=".csv", initialfile=nama,
                                     filetypes=[("File Excel (CSV)", "*.csv")])
    if not p:
        return
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f, delimiter=";").writerows([header] + rows)
    messagebox.showinfo("Tersimpan", f"File berhasil disimpan:\n{p}")


# ---------- Login ----------
class Login(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("SIBANTU - Masuk")
        self.geometry("940x540")
        self.resizable(False, False)
        left = ctk.CTkFrame(self, fg_color=SIDE, corner_radius=0, width=470)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)
        cv = tk.Canvas(left, width=470, height=540, bg=SIDE, highlightthickness=0)
        cv.pack(fill="both", expand=True)
        gambar_batik(cv, 470, 540)
        box = ctk.CTkFrame(self, fg_color=CARD, corner_radius=0)
        box.pack(side="right", fill="both", expand=True)
        ctk.CTkLabel(box, text="Masuk", font=(FONT, 28, "bold"), text_color=INK).pack(anchor="w", padx=60, pady=(120, 0))
        ctk.CTkLabel(box, text="Gunakan akun petugas.", font=(FONT, 13), text_color=MUT).pack(anchor="w", padx=60, pady=(0, 20))
        self.u = ctk.CTkEntry(box, placeholder_text="Username", height=44, corner_radius=12)
        self.u.pack(fill="x", padx=60, pady=6)
        self.p = ctk.CTkEntry(box, placeholder_text="Password", show="*", height=44, corner_radius=12)
        self.p.pack(fill="x", padx=60, pady=6)
        self.err = ctk.CTkLabel(box, text="", text_color="#e8590c", font=(FONT, 12))
        self.err.pack(anchor="w", padx=60)
        ctk.CTkButton(box, text="Masuk", height=46, corner_radius=12, fg_color=ACC, hover_color=ACC2,
                      text_color="#062a4a", font=(FONT, 14, "bold"), command=self.masuk).pack(fill="x", padx=60, pady=10)
        self.bind("<Return>", lambda e: self.masuk())

    def masuk(self):
        r = con.execute("SELECT * FROM pengguna WHERE username=?", (self.u.get().strip().lower(),)).fetchone()
        if r and cek_pw(self.p.get(), r["sandi"]):
            SESI.update(user=r["username"], peran=r["peran"])
            catat("Masuk ke aplikasi")
            self.destroy()
            App().mainloop()
        else:
            self.err.configure(text="Username atau password salah. Coba lagi.")


# ---------- Aplikasi utama ----------
class App(ctk.CTk):
    NAV = [("dashboard", "▣   Dashboard"), ("data", "☰   Data warga"), ("input", "✚   Input data"),
           ("hasil", "★   Hasil SPK"), ("metode", "ƒ   Metode SAW"), ("pengaturan", "⚙   Pengaturan")]

    def __init__(self):
        super().__init__()
        self.title("SIBANTU - Seleksi Penerima Bansos")
        lw, lh = min(1280, self.winfo_screenwidth() - 40), min(760, self.winfo_screenheight() - 90)
        self.geometry(f"{lw}x{lh}+20+10")
        self.minsize(960, 560)
        style_tree()
        self.protocol("WM_DELETE_WINDOW", self.tutup)
        self.bangun("dashboard")

    def bangun(self, halaman):
        for w in self.winfo_children():
            w.destroy()
        side = ctk.CTkFrame(self, fg_color=SIDE, corner_radius=0, width=240)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        ctk.CTkLabel(side, text="SIBANTU", font=(FONT, 24, "bold"), text_color="white").pack(anchor="w", padx=26, pady=(30, 0))
        ctk.CTkLabel(side, text="Seleksi penerima bansos", font=(FONT, 12), text_color="#8fa9c0").pack(anchor="w", padx=26, pady=(0, 28))
        self.btn = {}
        for k, t in self.NAV:
            b = ctk.CTkButton(side, text=t, anchor="w", height=44, corner_radius=12, fg_color="transparent",
                              hover_color="#17405f", font=(FONT, 14), text_color="#cfe0ef",
                              command=lambda k=k: self.buka(k))
            b.pack(fill="x", padx=14, pady=3)
            self.btn[k] = b
        ctk.CTkButton(side, text="Keluar", height=44, corner_radius=12, fg_color="#17405f", hover_color="#1f5780",
                      command=self.keluar).pack(side="bottom", fill="x", padx=14, pady=20)
        chip = ctk.CTkFrame(side, fg_color="#17405f", corner_radius=14)
        chip.pack(side="bottom", fill="x", padx=14, pady=(0, 2))
        self.ft = foto_bulat(SESI["user"], 40)
        if self.ft:
            ctk.CTkLabel(chip, text="", image=self.ft, width=40, height=40).pack(side="left", padx=10, pady=10)
        else:
            ctk.CTkLabel(chip, text=(SESI["user"][:1].upper() or "A"), width=40, height=40, corner_radius=20, fg_color=ACC,
                         text_color="#062a4a", font=(FONT, 16, "bold")).pack(side="left", padx=10, pady=10)
        ctk.CTkLabel(chip, text=f"{SESI['user']}\n{SESI['peran'].capitalize()}", justify="left", anchor="w", font=(FONT, 12),
                     text_color="#cfe0ef").pack(side="left")
        ctk.CTkButton(side, text="☀  Mode terang" if MODE_GELAP else "☾  Mode gelap", height=40, corner_radius=12,
                      fg_color="transparent", border_width=1, border_color="#2b5578", hover_color="#17405f",
                      text_color="#cfe0ef", command=self.ganti_tema).pack(side="bottom", fill="x", padx=14, pady=(0, 10))
        self.main = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        self.main.pack(side="right", fill="both", expand=True)
        self.buka(halaman)

    def tutup(self):
        catat("Menutup aplikasi")
        cadangan_otomatis()
        self.destroy()

    def keluar(self):
        catat("Keluar dari aplikasi")
        cadangan_otomatis()
        self.destroy()
        Login().mainloop()

    def ganti_tema(self):
        pasang_tema(not MODE_GELAP)
        self.bangun(self.halaman)

    def cetak_pdf(self, h):
        p = filedialog.asksaveasfilename(defaultextension=".pdf", initialfile="laporan_bansos.pdf",
                                         filetypes=[("File PDF", "*.pdf")])
        if not p:
            return
        c = {k: sum(1 for x in h if x["status"] == k) for k in ("Layak", "Dipertimbangkan", "Tidak layak")}
        sub = (f"Metode SAW  |  {datetime.date.today():%d-%m-%Y}  |  Total {len(h)} warga  |  Layak {c['Layak']}, "
               f"Dipertimbangkan {c['Dipertimbangkan']}, Tidak layak {c['Tidak layak']}")
        rows = [(str(x["rank"]), x["r"]["nama"], x["r"]["nik"], f"{x['v']:.4f}", x["putusan"], x["status"]) for x in h]
        try:
            buat_pdf(p, "Laporan Seleksi Penerima Bansos", sub,
                     ("Rank", "Nama", "NIK", "Nilai", "Keputusan", "Status"), (35, 130, 100, 60, 80, 110), rows)
        except OSError as e:
            messagebox.showerror("Gagal menyimpan", f"File PDF tidak bisa disimpan:\n{e}")
            return
        try:
            os.startfile(p)
        except Exception:
            messagebox.showinfo("Tersimpan", f"Laporan PDF berhasil disimpan:\n{p}")

    def buka(self, k):
        self.halaman = k
        for w in self.main.winfo_children():
            w.destroy()
        for kk, b in self.btn.items():
            on = kk == k
            b.configure(fg_color=ACC if on else "transparent", text_color="#062a4a" if on else "#cfe0ef",
                        font=(FONT, 14, "bold" if on else "normal"))
        getattr(self, "p_" + k)()

    def judul(self, t, s):
        ctk.CTkLabel(self.main, text=t, font=(FONT, 28, "bold"), text_color=INK).pack(anchor="w", padx=36, pady=(28, 0))
        ctk.CTkLabel(self.main, text=s, font=(FONT, 13), text_color=MUT).pack(anchor="w", padx=36, pady=(0, 18))

    # --- Dashboard
    def p_dashboard(self):
        h = saw(semua())
        host = ctk.CTkScrollableFrame(self.main, fg_color="transparent")
        host.pack(fill="both", expand=True)
        cnt = {k: sum(1 for x in h if x["status"] == k) for k in ("Layak", "Dipertimbangkan", "Tidak layak")}
        hari = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
        bulan = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September",
                 "Oktober", "November", "Desember"]
        n = datetime.date.today()
        ban = ctk.CTkFrame(host, fg_color="#1769c2", corner_radius=20)
        ban.pack(fill="x", padx=36, pady=(28, 18))
        ctk.CTkLabel(ban, text=f"Selamat datang, {SESI['user']}", font=(FONT, 26, "bold"), text_color="white").pack(anchor="w", padx=28, pady=(20, 0))
        ctk.CTkLabel(ban, text=f"{hari[n.weekday()]}, {n.day} {bulan[n.month - 1]} {n.year}  •  {len(h)} warga sudah dinilai",
                     font=(FONT, 13), text_color="#d6ecff").pack(anchor="w", padx=28, pady=(2, 20))
        row = ctk.CTkFrame(host, fg_color="transparent")
        row.pack(fill="x", padx=36)
        for i, (t, v, c, ik, tn) in enumerate([("Total pendaftar", len(h), "#6366f1", "☰", T_TOTAL),
                                               ("Layak", cnt["Layak"], "#0284c7", "✔", T_LAYAK),
                                               ("Dipertimbangkan", cnt["Dipertimbangkan"], "#c77700", "!", T_PERTIMBANGAN),
                                               ("Tidak layak", cnt["Tidak layak"], "#e8590c", "✖", T_TIDAK)]):
            row.grid_columnconfigure(i, weight=1, uniform="a")
            c1 = ctk.CTkFrame(row, fg_color=CARD, corner_radius=18, border_width=1, border_color=BORDER)
            c1.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 8, 0 if i == 3 else 8))
            ctk.CTkLabel(c1, text=ik, width=42, height=42, corner_radius=12, fg_color=tn, text_color=c,
                         font=(FONT, 18, "bold")).pack(anchor="w", padx=20, pady=(16, 4))
            ctk.CTkLabel(c1, text=str(v), font=(FONT, 34, "bold"), text_color=INK).pack(anchor="w", padx=20)
            ctk.CTkLabel(c1, text=t, font=(FONT, 12), text_color=MUT).pack(anchor="w", padx=20, pady=(0, 14))
        bawah = ctk.CTkFrame(host, fg_color="transparent")
        bawah.pack(fill="both", expand=True, padx=36, pady=18)
        bawah.grid_columnconfigure(0, weight=3)
        bawah.grid_columnconfigure(1, weight=2)
        kiri = ctk.CTkFrame(bawah, fg_color=CARD, corner_radius=18, border_width=1, border_color=BORDER)
        kiri.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        ctk.CTkLabel(kiri, text="10 peringkat teratas", font=(FONT, 16, "bold"), text_color=INK).pack(anchor="w", padx=22, pady=(16, 0))
        ctk.CTkLabel(kiri, text="Panjang batang = nilai preferensi SAW (0 sampai 1)", font=(FONT, 11),
                     text_color=MUT).pack(anchor="w", padx=22, pady=(0, 8))
        data = [(x["r"]["nama"], x["v"], x["status"]) for x in h[:10]]
        cv2 = tk.Canvas(kiri, bg=CARD, highlightthickness=0, height=max(60, len(data) * 30 + 10))
        cv2.pack(fill="x", padx=22, pady=(0, 16))
        cv2.bind("<Configure>", lambda e: grafik_batang(cv2, data))
        kanan = ctk.CTkFrame(bawah, fg_color=CARD, corner_radius=18, border_width=1, border_color=BORDER)
        kanan.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        ctk.CTkLabel(kanan, text="Sebaran status", font=(FONT, 16, "bold"), text_color=INK).pack(anchor="w", padx=22, pady=(16, 0))
        cv = tk.Canvas(kanan, width=200, height=200, bg=CARD, highlightthickness=0)
        cv.pack(pady=6)
        warna = {"Layak": ACC, "Dipertimbangkan": "#f59f00", "Tidak layak": "#e8590c"}
        if h:
            mulai = 90
            for k in cnt:
                sapu = 360 * cnt[k] / len(h)
                if sapu > 0:
                    cv.create_arc(20, 20, 180, 180, start=mulai, extent=-min(sapu, 359.9), style="arc",
                                  width=26, outline=warna[k])
                mulai -= sapu
        else:
            cv.create_oval(20, 20, 180, 180, outline=BORDER, width=26)
        cv.create_text(100, 92, text=str(len(h)), font=(FONT, 30, "bold"), fill=INK)
        cv.create_text(100, 124, text="warga", font=(FONT, 11), fill=MUT)
        for k, c in warna.items():
            ctk.CTkLabel(kanan, text=f"●  {k}: {cnt[k]}", font=(FONT, 12), text_color=c).pack(anchor="w", padx=40)

    # --- Data warga
    def p_data(self):
        self.judul("Data warga", "Klik dua kali pada baris untuk mengedit. Data tersimpan otomatis.")
        rows = semua()
        bar = ctk.CTkFrame(self.main, fg_color="transparent")
        bar.pack(fill="x", padx=36, pady=(0, 10))
        cari = ctk.CTkEntry(bar, placeholder_text="Cari nama atau NIK...", width=300, height=42, corner_radius=12,
                            fg_color=CARD, border_color=BORDER2)
        cari.pack(side="left")
        jml = ctk.CTkLabel(bar, text="", font=(FONT, 12), text_color=MUT)
        jml.pack(side="left", padx=14)
        judul_kolom = [l for _, l, _ in FIELDS]
        contoh = ["Siti Aminah", "1207010101", 62, "Tidak bekerja", "Cerai hidup/mati", 1, "Tidak layak huni", 4, 300000,
                  "Tidak sekolah/SD", "Tidak", "Tidak ada"]
        ctk.CTkButton(bar, text="Simpan ke Excel (CSV)", height=42, fg_color=ACC, hover_color=ACC2, text_color="#062a4a",
                      font=(FONT, 13, "bold"),
                      command=lambda: ekspor("data_warga.csv", judul_kolom, [[r[c] for c in COLS] for r in rows])
                      ).pack(side="right")
        ctk.CTkButton(bar, text="Impor CSV", height=42, fg_color=CARD, border_width=1, border_color=ACC2, hover_color=HOVER,
                      text_color=INK, font=(FONT, 13, "bold"), command=self.impor).pack(side="right", padx=8)
        ctk.CTkButton(bar, text="Template", height=42, fg_color=CARD, border_width=1, border_color=BORDER2, hover_color=HOVER,
                      text_color=INK, font=(FONT, 13), command=lambda: ekspor("template_impor.csv", judul_kolom, [contoh])
                      ).pack(side="right")
        cols = ("Nama", "NIK", "Umur", "Pekerjaan", "Desil", "Tanggungan", "Pendapatan")
        f, tv = tabel(self.main, cols, (200, 130, 60, 150, 60, 100, 140), [], height=14, ondbl=self.edit)
        f.pack(fill="both", expand=True, padx=36)

        def isi(*_):
            q = cari.get().lower()
            tv.delete(*tv.get_children())
            n = 0
            for r in rows:
                if q in r["nama"].lower() or q in r["nik"]:
                    tv.insert("", "end", iid=str(r["id"]), values=(r["nama"], r["nik"], r["umur"], r["pekerjaan"],
                                                                   r["desil"], r["tanggungan"], rp(r["pendapatan"])))
                    n += 1
            jml.configure(text=f"{n} data")
        cari.bind("<KeyRelease>", isi)
        isi()

        def hapus():
            if SESI["peran"] != "admin":
                messagebox.showinfo("Hapus data", "Hanya admin yang boleh menghapus data.")
                return
            sel = tv.selection()
            if not sel:
                messagebox.showinfo("Hapus data", "Pilih satu baris dulu.")
                return
            if messagebox.askyesno("Hapus data", "Hapus data warga yang dipilih?"):
                nm = con.execute("SELECT nama FROM warga WHERE id=?", (sel[0],)).fetchone()
                con.execute("DELETE FROM warga WHERE id=?", (sel[0],))
                con.commit()
                catat(f"Menghapus data warga: {nm['nama'] if nm else sel[0]}")
                self.buka("data")
        ctk.CTkButton(self.main, text="Hapus terpilih", fg_color="#fff0e6", text_color="#e8590c", hover_color="#ffdcc4",
                      height=40, command=hapus).pack(anchor="e", padx=36, pady=16)

    def impor(self):
        p = filedialog.askopenfilename(filetypes=[("File Excel (CSV)", "*.csv")])
        if not p:
            return
        try:
            with open(p, encoding="utf-8-sig") as f:
                baris = f.read().splitlines()
        except (OSError, UnicodeDecodeError) as e:
            messagebox.showerror("Impor gagal", f"File tidak bisa dibaca:\n{e}")
            return
        if not baris:
            messagebox.showwarning("Impor", "File kosong.")
            return
        dl = ";" if baris[0].count(";") >= baris[0].count(",") else ","
        peta = {l: (n, t) for n, l, t in FIELDS}
        ok, gagal = 0, []
        for no, r in enumerate(csv.DictReader(baris, delimiter=dl), 2):
            try:
                d = {}
                for l, (n, t) in peta.items():
                    x = (r.get(l) or "").strip()
                    if not x:
                        raise ValueError(f"kolom '{l}' kosong")
                    if t == "int":
                        d[n] = int(x)
                    elif t == "pilih" and x not in OPT[n]:
                        raise ValueError(f"'{x}' bukan pilihan untuk {l}")
                    else:
                        d[n] = x
                if not 1 <= d["desil"] <= 10:
                    raise ValueError("desil harus 1 sampai 10")
                con.execute(f"INSERT INTO warga({','.join(COLS)}) VALUES({','.join('?' * 12)})", [d[c] for c in COLS])
                ok += 1
            except ValueError as e:
                gagal.append(f"Baris {no}: {e}")
        con.commit()
        catat(f"Impor CSV: {ok} data masuk, {len(gagal)} dilewati")
        pesan = f"{ok} data berhasil diimpor."
        if gagal:
            pesan += f"\n{len(gagal)} baris dilewati:\n" + "\n".join(gagal[:6])
        messagebox.showinfo("Hasil impor", pesan)
        self.buka("data")

    # --- Input data
    def buat_form(self, card, nilai=None):
        v = {}
        hint = {"nama": "Contoh: Siti Aminah", "nik": "Nomor induk kependudukan", "umur": "Contoh: 45",
                "desil": "Angka 1 sampai 10", "tanggungan": "Contoh: 4", "pendapatan": "Contoh: 900000 (tanpa titik)"}
        for i, (n, l, t) in enumerate(FIELDS):
            r, c = divmod(i, 2)
            card.grid_columnconfigure(c, weight=1, uniform="b")
            cell = ctk.CTkFrame(card, fg_color="transparent")
            cell.grid(row=r, column=c, sticky="ew", padx=20, pady=8)
            ctk.CTkLabel(cell, text=l, font=(FONT, 12, "bold"), text_color=INK).pack(anchor="w")
            if t == "pilih":
                w = ctk.CTkOptionMenu(cell, values=list(OPT[n]), height=38, fg_color=FIELD, text_color=INK,
                                      button_color=ACC, button_hover_color=ACC2, dropdown_fg_color=CARD,
                                      dropdown_text_color=INK)
                w.configure(anchor="w")
                if nilai:
                    w.set(nilai[n])
            else:
                w = ctk.CTkEntry(cell, height=38, corner_radius=10, placeholder_text=hint.get(n, ""),
                                 fg_color=FIELD, border_color=BORDER2)
                if nilai:
                    w.insert(0, str(nilai[n]))
            w.pack(fill="x", pady=(4, 0))
            v[n] = w
        return v

    def p_input(self):
        self.judul("Input data warga", "Isi data sesuai 10 kriteria penilaian. Semua kolom wajib diisi.")
        bar = ctk.CTkFrame(self.main, fg_color="transparent")
        bar.pack(side="bottom", anchor="w", padx=36, pady=14)
        sf = ctk.CTkScrollableFrame(self.main, fg_color="transparent")
        sf.pack(fill="both", expand=True, padx=24)
        card = ctk.CTkFrame(sf, fg_color=CARD, corner_radius=18, border_width=1, border_color=BORDER)
        card.pack(fill="x", padx=12)
        self.v = self.buat_form(card)
        ctk.CTkButton(bar, text="Simpan data", height=44, width=180, fg_color=ACC, hover_color=ACC2,
                      text_color="#062a4a", font=(FONT, 14, "bold"), command=self.simpan).pack(side="left")
        ctk.CTkButton(bar, text="Kosongkan form", height=44, width=160, fg_color=BORDER, hover_color=BORDER2,
                      text_color=INK, font=(FONT, 14), command=lambda: self.buka("input")).pack(side="left", padx=12)

    def ambil(self, v):
        d = {}
        try:
            for n, l, t in FIELDS:
                x = v[n].get().strip()
                if not x:
                    raise ValueError(f"{l} belum diisi.")
                d[n] = int(x) if t == "int" else x
            if not 1 <= d["desil"] <= 10:
                raise ValueError("Desil harus antara 1 sampai 10.")
            if min(d["umur"], d["tanggungan"], d["pendapatan"]) < 0:
                raise ValueError("Umur, tanggungan, dan pendapatan tidak boleh negatif.")
        except ValueError as e:
            msg = str(e)
            ok = "belum diisi" in msg or "Desil" in msg or "negatif" in msg
            messagebox.showwarning("Data belum benar", msg if ok else "Isi kolom angka dengan angka saja.")
            return None
        return d

    def simpan(self):
        d = self.ambil(self.v)
        if d is None:
            return
        con.execute(f"INSERT INTO warga({','.join(COLS)}) VALUES({','.join('?' * 12)})", [d[c] for c in COLS])
        con.commit()
        catat(f"Menambah data warga: {d['nama']}")
        messagebox.showinfo("Tersimpan", "Data warga berhasil disimpan.")
        self.buka("data")

    def edit(self, iid):
        r = con.execute("SELECT * FROM warga WHERE id=?", (iid,)).fetchone()
        if not r:
            return
        win = ctk.CTkToplevel(self)
        win.title("Edit data warga")
        win.geometry(f"860x{min(620, self.winfo_screenheight() - 100)}")
        win.configure(fg_color=BG)
        win.after(200, win.focus)
        ctk.CTkLabel(win, text="Edit data warga", font=(FONT, 24, "bold"), text_color=INK).pack(anchor="w", padx=28, pady=(22, 10))
        ctk.CTkButton(win, text="Simpan perubahan", height=44, width=190, fg_color=ACC, hover_color=ACC2,
                      text_color="#062a4a", font=(FONT, 14, "bold"), command=lambda: simpan_edit()
                      ).pack(side="bottom", anchor="w", padx=28, pady=16)
        sf = ctk.CTkScrollableFrame(win, fg_color="transparent")
        sf.pack(fill="both", expand=True, padx=16)
        card = ctk.CTkFrame(sf, fg_color=CARD, corner_radius=18, border_width=1, border_color=BORDER)
        card.pack(fill="x", padx=12)
        v = self.buat_form(card, dict(r))

        def simpan_edit():
            d = self.ambil(v)
            if d is None:
                return
            con.execute("UPDATE warga SET " + ",".join(f"{c}=?" for c in COLS) + " WHERE id=?", [d[c] for c in COLS] + [iid])
            con.commit()
            catat(f"Mengubah data warga: {d['nama']}")
            win.destroy()
            self.buka("data")

    # --- Pengaturan
    def p_pengaturan(self):
        self.judul("Pengaturan", "Kelola akun, lihat riwayat aktivitas, dan cadangkan data.")
        tab = ctk.CTkTabview(self.main, fg_color=BG, segmented_button_selected_color=ACC2,
                             segmented_button_selected_hover_color=ACC2, segmented_button_unselected_color="#4a6783",
                             segmented_button_unselected_hover_color="#3b5775", text_color="white")
        tab.pack(fill="both", expand=True, padx=36, pady=(0, 20))
        try:
            tab._segmented_button.grid_configure(sticky="w")
        except Exception:
            pass
        self.tab_akun(tab.add("Akun"))
        self.tab_kriteria(tab.add("Kriteria"))
        self.tab_riwayat(tab.add("Riwayat"))
        self.tab_data(tab.add("Data"))

    def kartu(self, parent, judul):
        c = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=18, border_width=1, border_color=BORDER)
        c.pack(fill="x", pady=(8, 6))
        ctk.CTkLabel(c, text=judul, font=(FONT, 15, "bold"), text_color=INK).pack(anchor="w", padx=22, pady=(16, 8))
        return c

    def isian(self, parent, ph, show=None, lebar=190):
        e = ctk.CTkEntry(parent, placeholder_text=ph, show=show, width=lebar, height=38, fg_color=FIELD, border_color=BORDER2)
        e.pack(side="left", padx=(0, 10))
        return e

    def tab_akun(self, t):
        sf = ctk.CTkScrollableFrame(t, fg_color="transparent")
        sf.pack(fill="both", expand=True)
        t = sf
        c0 = self.kartu(t, "Foto profil")
        r0 = ctk.CTkFrame(c0, fg_color="transparent")
        r0.pack(fill="x", padx=22, pady=(0, 16))
        self.ft2 = foto_bulat(SESI["user"], 76)
        if self.ft2:
            ctk.CTkLabel(r0, text="", image=self.ft2, width=76, height=76).pack(side="left")
        else:
            ctk.CTkLabel(r0, text=(SESI["user"][:1].upper() or "A"), width=76, height=76, corner_radius=38, fg_color=ACC,
                         text_color="#062a4a", font=(FONT, 30, "bold")).pack(side="left")
        info = ctk.CTkFrame(r0, fg_color="transparent")
        info.pack(side="left", padx=18)
        ctk.CTkLabel(info, text=SESI["user"], font=(FONT, 16, "bold"), text_color=INK).pack(anchor="w")
        ctk.CTkLabel(info, text=f"Peran: {SESI['peran']}", font=(FONT, 12), text_color=MUT).pack(anchor="w")

        def ganti_foto():
            p = filedialog.askopenfilename(filetypes=[("Gambar", "*.png *.jpg *.jpeg *.webp *.bmp")])
            if not p:
                return
            try:
                simpan_foto(SESI["user"], p)
            except Exception as e:
                messagebox.showerror("Foto profil", f"Gambar tidak bisa dipakai:\n{e}")
                return
            catat("Mengganti foto profil")
            self.bangun("pengaturan")

        def hapus_foto():
            if os.path.exists(path_foto(SESI["user"])):
                os.remove(path_foto(SESI["user"]))
                catat("Menghapus foto profil")
                self.bangun("pengaturan")
        ctk.CTkButton(r0, text="Hapus foto", height=38, fg_color=CARD, border_width=1, border_color=BORDER2, hover_color=HOVER,
                      text_color=INK, command=hapus_foto).pack(side="right")
        ctk.CTkButton(r0, text="Ganti foto", height=38, fg_color=ACC, hover_color=ACC2, text_color="#062a4a",
                      font=(FONT, 13, "bold"), command=ganti_foto).pack(side="right", padx=10)
        c = self.kartu(t, "Ganti password saya")
        row = ctk.CTkFrame(c, fg_color="transparent")
        row.pack(fill="x", padx=22, pady=(0, 16))
        e = [self.isian(row, ph, "*") for ph in ("Password lama", "Password baru", "Ulangi password baru")]

        def ganti():
            r = con.execute("SELECT sandi FROM pengguna WHERE username=?", (SESI["user"],)).fetchone()
            if not (r and cek_pw(e[0].get(), r["sandi"])):
                messagebox.showwarning("Ganti password", "Password lama salah.")
            elif len(e[1].get()) < 6 or e[1].get() != e[2].get():
                messagebox.showwarning("Ganti password", "Password baru minimal 6 karakter dan harus sama dengan pengulangannya.")
            else:
                con.execute("UPDATE pengguna SET sandi=? WHERE username=?", (hash_pw(e[1].get()), SESI["user"]))
                con.commit()
                catat("Mengganti password")
                messagebox.showinfo("Ganti password", "Password berhasil diganti.")
                for x in e:
                    x.delete(0, "end")
        ctk.CTkButton(row, text="Simpan", height=38, fg_color=ACC, hover_color=ACC2, text_color="#062a4a",
                      font=(FONT, 13, "bold"), command=ganti).pack(side="left")
        if SESI["peran"] != "admin":
            return
        c2 = self.kartu(t, "Daftar pengguna (khusus admin)")
        f, tv = tabel(c2, ("Username", "Peran"), (300, 200),
                      [(r["username"], (r["username"], r["peran"]), None) for r in con.execute("SELECT * FROM pengguna ORDER BY username")], height=3)
        f.pack(fill="x", padx=22)
        row2 = ctk.CTkFrame(c2, fg_color="transparent")
        row2.pack(fill="x", padx=22, pady=14)
        us, pw = self.isian(row2, "Username baru", lebar=170), self.isian(row2, "Password (min. 6)", "*", 170)
        peran = ctk.CTkOptionMenu(row2, values=["petugas", "admin"], width=120, height=38, fg_color=FIELD, text_color=INK,
                                  button_color=ACC, button_hover_color=ACC2, dropdown_fg_color=CARD, dropdown_text_color=INK)
        peran.pack(side="left", padx=(0, 10))

        def tambah():
            u = us.get().strip().lower()
            if len(u) < 3 or len(pw.get()) < 6:
                messagebox.showwarning("Tambah pengguna", "Username minimal 3 huruf dan password minimal 6 karakter.")
                return
            try:
                con.execute("INSERT INTO pengguna VALUES(?,?,?)", (u, hash_pw(pw.get()), peran.get()))
                con.commit()
            except sqlite3.IntegrityError:
                messagebox.showwarning("Tambah pengguna", "Username itu sudah dipakai.")
                return
            catat(f"Menambah pengguna: {u} ({peran.get()})")
            self.buka("pengaturan")

        def hapus_user():
            sel = tv.selection()
            if not sel:
                messagebox.showinfo("Hapus pengguna", "Pilih satu pengguna dulu.")
            elif sel[0] == SESI["user"]:
                messagebox.showwarning("Hapus pengguna", "Akun yang sedang dipakai tidak bisa dihapus.")
            elif messagebox.askyesno("Hapus pengguna", f"Hapus pengguna '{sel[0]}'?"):
                con.execute("DELETE FROM pengguna WHERE username=?", (sel[0],))
                con.commit()
                catat(f"Menghapus pengguna: {sel[0]}")
                self.buka("pengaturan")
        ctk.CTkButton(row2, text="Tambah", height=38, fg_color=ACC, hover_color=ACC2, text_color="#062a4a",
                      font=(FONT, 13, "bold"), command=tambah).pack(side="left")
        ctk.CTkButton(row2, text="Hapus terpilih", height=38, fg_color="#fff0e6", text_color="#e8590c",
                      hover_color="#ffdcc4", command=hapus_user).pack(side="left", padx=10)

    def tab_kriteria(self, t):
        sf = ctk.CTkScrollableFrame(t, fg_color="transparent")
        sf.pack(fill="both", expand=True)
        t = sf
        admin = SESI["peran"] == "admin"
        st = "normal" if admin else "disabled"
        c = self.kartu(t, "Bobot kriteria")
        ctk.CTkLabel(c, text="Atur seberapa besar pengaruh tiap kriteria. Total harus tepat 100%."
                     + ("" if admin else "  (Hanya admin yang dapat mengubah.)"),
                     font=(FONT, 12), text_color=MUT).pack(anchor="w", padx=22, pady=(0, 8))
        var, lab = {}, {}
        total = ctk.CTkLabel(c, text="", font=(FONT, 14, "bold"))

        def hitung(*_):
            tot = 0
            for k in BOBOT:
                n = int(round(var[k].get()))
                tot += n
                lab[k].configure(text=f"{n}%")
            total.configure(text=f"Total: {tot}%", text_color=INK if tot == 100 else "#e8590c")
            return tot
        for k in BOBOT:
            r = ctk.CTkFrame(c, fg_color="transparent")
            r.pack(fill="x", padx=22, pady=3)
            ctk.CTkLabel(r, text=LABEL[k], width=130, anchor="w", font=(FONT, 12), text_color=INK).pack(side="left")
            var[k] = tk.DoubleVar(value=round(BOBOT[k] * 100))
            ctk.CTkSlider(r, from_=0, to=40, number_of_steps=40, variable=var[k], command=hitung, state=st,
                          button_color=ACC, button_hover_color=ACC2, progress_color=ACC, fg_color=BORDER
                          ).pack(side="left", fill="x", expand=True, padx=10)
            lab[k] = ctk.CTkLabel(r, text="", width=44, font=(FONT, 12, "bold"), text_color=INK)
            lab[k].pack(side="left")
        total.pack(anchor="e", padx=22, pady=(6, 14))
        c2 = self.kartu(t, "Ambang status dan kuota penerima")
        vl, vt = tk.DoubleVar(value=round(CFG["layak"] * 100)), tk.DoubleVar(value=round(CFG["timbang"] * 100))
        tl = {}

        def ambang(*_):
            tl["l"].configure(text=f"{int(round(vl.get()))}%")
            tl["t"].configure(text=f"{int(round(vt.get()))}%")
        for kode, nama, v, a, b in (("l", "Layak jika nilai ≥", vl, 50, 95), ("t", "Dipertimbangkan jika ≥", vt, 20, 90)):
            r = ctk.CTkFrame(c2, fg_color="transparent")
            r.pack(fill="x", padx=22, pady=3)
            ctk.CTkLabel(r, text=nama, width=170, anchor="w", font=(FONT, 12), text_color=INK).pack(side="left")
            ctk.CTkSlider(r, from_=a, to=b, number_of_steps=b - a, variable=v, command=ambang, state=st, button_color=ACC,
                          button_hover_color=ACC2, progress_color=ACC, fg_color=BORDER).pack(side="left", fill="x", expand=True, padx=10)
            tl[kode] = ctk.CTkLabel(r, text="", width=44, font=(FONT, 12, "bold"), text_color=INK)
            tl[kode].pack(side="left")
        rk = ctk.CTkFrame(c2, fg_color="transparent")
        rk.pack(fill="x", padx=22, pady=(8, 16))
        ctk.CTkLabel(rk, text="Kuota penerima (orang)", width=170, anchor="w", font=(FONT, 12), text_color=INK).pack(side="left")
        ek = ctk.CTkEntry(rk, width=120, height=36, placeholder_text="0 = tanpa batas", fg_color=FIELD, border_color=BORDER2,
                          state=st)
        ek.pack(side="left", padx=10)
        if CFG["kuota"]:
            ek.insert(0, str(CFG["kuota"]))
        ctk.CTkLabel(rk, text="Warga berstatus Layak di luar kuota menjadi Cadangan.", font=(FONT, 11), text_color=MUT).pack(side="left")
        hitung()
        ambang()
        if not admin:
            return

        def simpan():
            if hitung() != 100:
                messagebox.showwarning("Bobot kriteria", "Total bobot harus tepat 100%.")
                return
            lay, tim = int(round(vl.get())), int(round(vt.get()))
            if tim >= lay:
                messagebox.showwarning("Ambang status", "Ambang 'Dipertimbangkan' harus lebih kecil dari ambang 'Layak'.")
                return
            try:
                kuota = int(ek.get().strip() or 0)
                if kuota < 0:
                    raise ValueError
            except ValueError:
                messagebox.showwarning("Kuota", "Kuota harus berupa angka 0 atau lebih.")
                return
            simpan_konfig({k: round(var[k].get()) / 100 for k in BOBOT}, lay / 100, tim / 100, kuota)
            catat("Mengubah bobot kriteria, ambang status, dan kuota")
            messagebox.showinfo("Tersimpan", "Pengaturan penilaian disimpan. Hasil SPK langsung memakai nilai baru.")
            self.buka("pengaturan")

        def reset():
            if messagebox.askyesno("Kembalikan standar", "Kembalikan bobot, ambang, dan kuota ke nilai awal?"):
                con.execute("DELETE FROM konfig")
                con.commit()
                muat_konfig()
                catat("Mengembalikan pengaturan penilaian ke standar")
                self.buka("pengaturan")
        bar = ctk.CTkFrame(t, fg_color="transparent")
        bar.pack(anchor="w", pady=10)
        ctk.CTkButton(bar, text="Simpan pengaturan", height=42, fg_color=ACC, hover_color=ACC2, text_color="#062a4a",
                      font=(FONT, 13, "bold"), command=simpan).pack(side="left")
        ctk.CTkButton(bar, text="Kembalikan standar", height=42, fg_color=CARD, border_width=1, border_color=BORDER2,
                      hover_color=HOVER, text_color=INK, command=reset).pack(side="left", padx=10)

    def detail(self, x):
        r, s = x["r"], skor(x["r"])
        win = ctk.CTkToplevel(self)
        win.title(f"Rincian: {r['nama']}")
        win.geometry("760x640")
        win.configure(fg_color=BG)
        win.after(200, win.focus)
        ctk.CTkLabel(win, text=r["nama"], font=(FONT, 24, "bold"), text_color=INK).pack(anchor="w", padx=28, pady=(22, 0))
        ctk.CTkLabel(win, text=f"NIK {r['nik']}  •  Peringkat {x['rank']}  •  Nilai {x['v']:.4f}  •  {x['status']}  •  {x['putusan']}",
                     font=(FONT, 12), text_color=MUT).pack(anchor="w", padx=28, pady=(2, 14))
        isian = {"umur": f"{r['umur']} tahun", "pekerjaan": r["pekerjaan"], "status": r["status"], "desil": r["desil"],
                 "rumah": r["rumah"], "tanggungan": r["tanggungan"], "pendapatan": rp(r["pendapatan"]),
                 "pendidikan": r["pendidikan"], "disabilitas": r["disabilitas"], "aset": r["aset"]}
        kon = {k: BOBOT[k] * s[k] / 5 for k in BOBOT}
        rows = [(k, (LABEL[k], isian[k], s[k], f"{int(round(BOBOT[k] * 100))}%", f"{kon[k]:.3f}"), None) for k in BOBOT]
        f, _ = tabel(win, ("Kriteria", "Isian", "Skor (1-5)", "Bobot", "Kontribusi"), (140, 200, 90, 70, 100), rows, height=10)
        f.pack(fill="x", padx=28)
        top = sorted(BOBOT, key=lambda k: -kon[k])[:3]
        ctk.CTkLabel(win, text="Faktor yang paling menaikkan nilai: " + ", ".join(LABEL[k] for k in top) + ".",
                     font=(FONT, 13), text_color=INK, wraplength=700, justify="left").pack(anchor="w", padx=28, pady=(16, 4))
        ctk.CTkLabel(win, text=f"Nilai akhir = jumlah semua kontribusi = {sum(kon.values()):.4f}", font=(FONT, 12),
                     text_color=MUT).pack(anchor="w", padx=28)

    def tab_riwayat(self, t):
        f, _ = tabel(t, ("Waktu", "Pengguna", "Aktivitas"), (170, 130, 520),
                     [(str(r["id"]), (r["waktu"], r["pengguna"], r["aksi"]), None)
                      for r in con.execute("SELECT * FROM riwayat ORDER BY id DESC LIMIT 200")], height=13)
        f.pack(fill="both", expand=True, pady=8)

    def tab_data(self, t):
        c = self.kartu(t, "Cadangan data warga")
        ctk.CTkLabel(c, text="Cadangkan sebelum memindahkan aplikasi ke komputer lain, lalu pulihkan di sana.\n"
                             "Pemulihan mengganti seluruh data warga dengan isi file cadangan (khusus admin).\n"
                             f"Cadangan otomatis harian (7 terakhir) disimpan saat aplikasi ditutup di: {os.path.join(BASE, 'cadangan')}",
                     font=(FONT, 12), text_color=MUT, justify="left").pack(anchor="w", padx=22)
        row = ctk.CTkFrame(c, fg_color="transparent")
        row.pack(anchor="w", padx=22, pady=16)

        def cadangkan():
            p = filedialog.asksaveasfilename(defaultextension=".db", initialfile=f"cadangan_bansos_{datetime.date.today():%Y%m%d}.db",
                                             filetypes=[("Database", "*.db")])
            if not p:
                return
            dst = sqlite3.connect(p)
            con.backup(dst)
            dst.close()
            catat("Membuat cadangan data")
            messagebox.showinfo("Cadangan", f"Cadangan tersimpan:\n{p}")

        def pulihkan():
            if SESI["peran"] != "admin":
                messagebox.showinfo("Pulihkan", "Hanya admin yang boleh memulihkan data.")
                return
            p = filedialog.askopenfilename(filetypes=[("Database", "*.db")])
            if not p or not messagebox.askyesno("Pulihkan data", "Semua data warga saat ini akan diganti dengan isi file cadangan. Lanjutkan?"):
                return
            try:
                con.execute("ATTACH DATABASE ? AS cad", (p,))
                con.execute("DELETE FROM warga")
                con.execute(f"INSERT INTO warga({','.join(COLS)}) SELECT {','.join(COLS)} FROM cad.warga")
                con.commit()
                con.execute("DETACH DATABASE cad")
            except sqlite3.Error as e:
                con.rollback()
                try:
                    con.execute("DETACH DATABASE cad")
                except sqlite3.Error:
                    pass
                messagebox.showerror("Gagal memulihkan", f"File itu bukan cadangan yang valid:\n{e}")
                return
            catat("Memulihkan data dari cadangan")
            messagebox.showinfo("Pulihkan", "Data berhasil dipulihkan.")
            self.buka("data")
        ctk.CTkButton(row, text="Cadangkan data", height=42, fg_color=ACC, hover_color=ACC2, text_color="#062a4a",
                      font=(FONT, 13, "bold"), command=cadangkan).pack(side="left")
        ctk.CTkButton(row, text="Pulihkan dari cadangan", height=42, fg_color=CARD, border_width=1, border_color=ACC2,
                      hover_color=HOVER, text_color=INK, font=(FONT, 13, "bold"), command=pulihkan).pack(side="left", padx=10)

    # --- Hasil SPK
    def p_hasil(self):
        self.judul("Hasil perhitungan SAW", "Klik dua kali pada baris untuk melihat rincian skor dan alasannya.")
        h = saw(semua())
        peta = {str(x["rank"]): x for x in h}
        bar = ctk.CTkFrame(self.main, fg_color="transparent")
        bar.pack(fill="x", padx=36, pady=(0, 8))
        ctk.CTkLabel(bar, text=(f"Kuota penerima: {CFG['kuota']} orang" if CFG["kuota"] else "Kuota penerima: tidak dibatasi"),
                     font=(FONT, 12), text_color=MUT).pack(side="left")
        ctk.CTkButton(bar, text="Simpan hasil ke Excel (CSV)", height=40, fg_color=ACC, hover_color=ACC2,
                      text_color="#062a4a", font=(FONT, 13, "bold"),
                      command=lambda: ekspor("hasil_spk_saw.csv",
                                             ["Rank", "Nama", "NIK", "Nilai preferensi", "Status", "Keputusan"] + [LABEL[k] for k in BOBOT],
                                             [[x["rank"], x["r"]["nama"], x["r"]["nik"], f"{x['v']:.4f}", x["status"], x["putusan"]] +
                                              [f"{x['n'][k]:.2f}" for k in BOBOT] for x in h])
                      ).pack(side="right")
        ctk.CTkButton(bar, text="Cetak laporan PDF", height=40, fg_color=CARD, border_width=1, border_color=ACC2,
                      hover_color=HOVER, text_color=INK, font=(FONT, 13, "bold"),
                      command=lambda: self.cetak_pdf(h)).pack(side="right", padx=10)
        tab = ctk.CTkTabview(self.main, fg_color=BG, segmented_button_selected_color=ACC2,
                             segmented_button_selected_hover_color=ACC2, segmented_button_unselected_color="#4a6783",
                             segmented_button_unselected_hover_color="#3b5775", text_color="white")
        tab.pack(fill="both", expand=True, padx=36, pady=(0, 20))
        try:
            tab._segmented_button.grid_configure(sticky="w")
        except Exception:
            pass
        t1, t2 = tab.add("Peringkat"), tab.add("Matriks normalisasi")
        f, _ = tabel(t1, ("Rank", "Nama", "NIK", "Nilai preferensi", "Status", "Keputusan"), (70, 220, 150, 130, 150, 120),
                     [(str(x["rank"]), (x["rank"], x["r"]["nama"], x["r"]["nik"], f"{x['v']:.4f}", x["status"], x["putusan"]), x["status"])
                      for x in h], height=14, ondbl=lambda i: self.detail(peta[i]))
        f.pack(fill="both", expand=True)
        cols = ("Nama",) + tuple(LABEL.values())
        f2, _ = tabel(t2, cols, (130,) + (84,) * 10,
                      [(str(x["rank"]), (x["r"]["nama"],) + tuple(f"{x['n'][k]:.2f}" for k in BOBOT), None) for x in h], height=14)
        f2.pack(fill="both", expand=True)

    # --- Metode
    def p_metode(self):
        self.judul("Metode SAW", "Simple Additive Weighting: menjumlahkan nilai ternormalisasi yang dikali bobot.")
        row = ctk.CTkFrame(self.main, fg_color="transparent")
        row.pack(fill="both", expand=True, padx=36, pady=(0, 24))
        row.grid_columnconfigure(0, weight=3, uniform="m")
        row.grid_columnconfigure(1, weight=2, uniform="m")
        row.grid_rowconfigure(0, weight=1)
        a = ctk.CTkFrame(row, fg_color=CARD, corner_radius=18, border_width=1, border_color=BORDER)
        a.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        ctk.CTkLabel(a, text="Langkah perhitungan", font=(FONT, 17, "bold"), text_color=INK).pack(anchor="w", padx=24, pady=(20, 6))
        lay, tim = int(round(CFG["layak"] * 100)), int(round(CFG["timbang"] * 100))
        langkah = [("Beri skor 1 sampai 5", None, "Setiap kriteria diubah menjadi skor. Skor 5 berarti paling membutuhkan bantuan."),
                   ("Normalisasi", "r = x / 5", "Skor dibagi nilai maksimum (5), sehingga hasilnya berada di antara 0 dan 1."),
                   ("Hitung nilai preferensi", "V = Σ (bobot × r)", "Jumlahkan hasil kali bobot dan nilai normalisasi dari semua kriteria."),
                   ("Tentukan status", None, "Nilai V dibandingkan dengan ambang batas (bisa diubah admin di Pengaturan):")]
        for i, (jd, rumus, ket) in enumerate(langkah, 1):
            baris = ctk.CTkFrame(a, fg_color="transparent")
            baris.pack(fill="x", padx=24, pady=10)
            ctk.CTkLabel(baris, text=str(i), width=36, height=36, corner_radius=18, fg_color=ACC, text_color="#062a4a",
                         font=(FONT, 15, "bold")).pack(side="left", anchor="n")
            isi = ctk.CTkFrame(baris, fg_color="transparent")
            isi.pack(side="left", fill="x", expand=True, padx=14)
            ctk.CTkLabel(isi, text=jd, font=(FONT, 14, "bold"), text_color=INK).pack(anchor="w")
            if rumus:
                ctk.CTkLabel(isi, text=f"   {rumus}   ", font=("Consolas", 14, "bold"), text_color=ACC if MODE_GELAP else ACC2,
                             fg_color=FIELD, corner_radius=8, height=32).pack(anchor="w", pady=(6, 2))
            ctk.CTkLabel(isi, text=ket, font=(FONT, 12), text_color=MUT, wraplength=420, justify="left").pack(anchor="w", pady=(2, 0))
            if i == 4:
                pil = ctk.CTkFrame(isi, fg_color="transparent")
                pil.pack(anchor="w", pady=(8, 0))
                for t, bg, fg in ((f"Layak  ≥ {lay}%", T_LAYAK, "#0284c7"), (f"Dipertimbangkan  ≥ {tim}%", T_PERTIMBANGAN, "#c77700"),
                                  (f"Tidak layak  < {tim}%", T_TIDAK, "#e8590c")):
                    ctk.CTkLabel(pil, text=f"  {t}  ", fg_color=bg, text_color=fg, corner_radius=12, height=28,
                                 font=(FONT, 12, "bold")).pack(side="left", padx=(0, 8))
        b = ctk.CTkFrame(row, fg_color=CARD, corner_radius=18, border_width=1, border_color=BORDER)
        b.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        ctk.CTkLabel(b, text="Bobot kriteria", font=(FONT, 17, "bold"), text_color=INK).pack(anchor="w", padx=24, pady=(20, 10))
        for k, w in BOBOT.items():
            r = ctk.CTkFrame(b, fg_color="transparent")
            r.pack(fill="x", padx=24, pady=5)
            ctk.CTkLabel(r, text=LABEL[k], width=110, anchor="w", font=(FONT, 12), text_color=INK).pack(side="left")
            pb = ctk.CTkProgressBar(r, height=10, progress_color=ACC, fg_color=BORDER)
            pb.pack(side="left", fill="x", expand=True, padx=8)
            pb.set(min(1, w / .40))
            ctk.CTkLabel(r, text=f"{int(round(w * 100))}%", width=40, font=(FONT, 12, "bold"), text_color=INK).pack(side="left")


if __name__ == "__main__":
    Login().mainloop()
