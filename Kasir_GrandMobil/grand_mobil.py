import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3, csv, os, ctypes, hashlib, secrets, shutil

# Aktifkan High-DPI mode Windows agar teks Tkinter lebih tajam pada layar berskala 125%/150%.
if os.name == 'nt':
    try:
        ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))  # Per-monitor DPI v2
    except Exception:
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            try: ctypes.windll.user32.SetProcessDPIAware()
            except Exception: pass
from datetime import datetime, date

DB=os.path.join(os.path.dirname(os.path.abspath(__file__)), "grand_mobil.db")
BG="#F4F7FB"; WHITE="#FFFFFF"; NAVY="#172B4D"; BLUE="#2563EB"
PALE="#EAF1FF"; TEXT="#1F2937"; MUTED="#718096"; BORDER="#E5EAF2"
GREEN="#159B68"; ORANGE="#D97706"; RED="#D94B55"
DEFAULTS=[("Cuci Motor",20000),("Cuci Mobil Small",45000),("Cuci Mobil Medium",55000),
("Cuci Mobil Large",65000),("Cuci + Vacuum",75000),("Detailing Interior",150000),
("Wax & Polish",200000),("Cuci Mesin",100000)]

def rp(n): return "Rp "+f"{int(n):,}".replace(",",".")
def amount(s):
    try: return max(0,int(str(s).replace(".","").replace(",","").strip() or "0"))
    except: return 0

class App:
 def __init__(self,root):
    self.root=root; root.title("Grand Mobil V8 | Sistem Kasir & Antrean")
    sw=root.winfo_screenwidth(); sh=root.winfo_screenheight()
    root.geometry(f"{min(1280,sw-60)}x{min(780,sh-90)}+30+20"); root.minsize(980,650); root.configure(bg=BG)
    existed=os.path.exists(DB) and os.path.getsize(DB)>0
    self.db=sqlite3.connect(DB); self.db.row_factory=sqlite3.Row
    # Backup konsisten SQLite dibuat SEBELUM migrasi apa pun.
    self.backup_path=None
    if existed:
      backup_dir=os.path.join(os.path.dirname(DB),"backups");os.makedirs(backup_dir,exist_ok=True)
      stamp=datetime.now().strftime("%Y%m%d_%H%M%S")
      self.backup_path=os.path.join(backup_dir,f"grand_mobil_backup_{stamp}.db")
      with sqlite3.connect(self.backup_path) as backup_db:self.db.backup(backup_db)
    self.setup_db(); self.styles(); self.login_screen()
 def setup_db(self):
    c=self.db.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS transactions(
    id INTEGER PRIMARY KEY AUTOINCREMENT, invoice TEXT UNIQUE, customer TEXT NOT NULL,
    vehicle TEXT NOT NULL, plate TEXT, service TEXT NOT NULL, price INTEGER NOT NULL,
    discount INTEGER DEFAULT 0,total INTEGER NOT NULL,payment INTEGER DEFAULT 0,
    change_amount INTEGER DEFAULT 0,method TEXT DEFAULT 'Tunai',cashier TEXT,
    wash_status TEXT DEFAULT 'Menunggu',payment_status TEXT DEFAULT 'Belum Bayar',
    created_at TEXT NOT NULL,updated_at TEXT)""")
    cols={r["name"] for r in c.execute("PRAGMA table_info(transactions)")}
    for col,typ in [("wash_status","TEXT DEFAULT 'Menunggu'"),("payment_status","TEXT DEFAULT 'Sudah Bayar'"),("updated_at","TEXT")]:
      if col not in cols: c.execute(f"ALTER TABLE transactions ADD COLUMN {col} {typ}")
    c.execute("CREATE TABLE IF NOT EXISTS services(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT UNIQUE,price INTEGER NOT NULL)")
    c.execute("CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT)")
    c.execute("""CREATE TABLE IF NOT EXISTS users(
      id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL,
      password_hash TEXT NOT NULL, salt TEXT NOT NULL, role TEXT NOT NULL,
      active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL)""")
    for username,password,role in [("admin","admin123","admin"),("kasir","kasir123","kasir")]:
      found=c.execute("SELECT id FROM users WHERE username=?",(username,)).fetchone()
      if not found:
        salt=secrets.token_hex(16); digest=hashlib.pbkdf2_hmac("sha256",password.encode(),salt.encode(),180000).hex()
        c.execute("INSERT INTO users(username,password_hash,salt,role,created_at) VALUES(?,?,?,?,?)",(username,digest,salt,role,datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    for n,p in DEFAULTS: c.execute("INSERT OR IGNORE INTO services(name,price) VALUES(?,?)",(n,p))
    for k,v in [("business_name","Grand Mobil"),("cashier","Admin"),("address","")]:
      c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)",(k,v))
    c.execute("UPDATE transactions SET wash_status='Menunggu' WHERE wash_status IS NULL OR wash_status=''")
    c.execute("UPDATE transactions SET payment_status='Sudah Bayar' WHERE payment_status IS NULL OR payment_status=''")
    self.db.commit()
 def password_hash(self,password,salt):
    return hashlib.pbkdf2_hmac("sha256",password.encode("utf-8"),salt.encode("utf-8"),180000).hex()
 def login_screen(self):
    # Bangun ulang halaman login dari satu layar bersih; tidak ada widget dashboard
    # yang tertinggal di belakang form login.
    for widget in self.root.winfo_children():
      try: widget.destroy()
      except tk.TclError: pass
    self.root.title("Grand Mobil | Login")
    sw=self.root.winfo_screenwidth(); sh=self.root.winfo_screenheight()
    width=min(1200, max(900, sw-80)); height=min(760, max(620, sh-100))
    self.root.geometry(f"{width}x{height}+{max(0,(sw-width)//2)}+{max(0,(sh-height)//2)}")
    self.root.minsize(900,620); self.root.configure(bg="#F3F6FC")

    page=tk.Frame(self.root,bg="#F3F6FC"); page.pack(fill="both",expand=True,padx=18,pady=18)
    left_w=max(390,int((width-36)*0.46)); right_w=max(430,(width-36)-left_w)
    hero_canvas=tk.Canvas(page,width=left_w,height=height-36,bg="#F3F6FC",highlightthickness=0)
    hero_canvas.pack(side="left",fill="both",expand=True,padx=(0,10))
    right_canvas=tk.Canvas(page,width=right_w,height=height-36,bg="#F3F6FC",highlightthickness=0)
    right_canvas.pack(side="left",fill="both",expand=True,padx=(10,0))

    def rounded_points(x1,y1,x2,y2,r):
      return [x1+r,y1,x2-r,y1,x2,y1,x2,y1+r,x2,y2-r,x2,y2,x2-r,y2,x1+r,y2,x1,y2,x1,y2-r,x1,y1+r,x1,y1]
    def paint_hero(_event=None):
      hero_canvas.delete("hero_bg")
      w=max(380,hero_canvas.winfo_width());h=max(560,hero_canvas.winfo_height())
      hero_canvas.create_polygon(rounded_points(2,2,w-3,h-3,34),smooth=True,fill=NAVY,outline=NAVY,tags="hero_bg")
      hero_canvas.tag_lower("hero_bg")
    hero_canvas.bind("<Configure>",paint_hero)

    hero=tk.Frame(hero_canvas,bg=NAVY)
    hero_id=hero_canvas.create_window(0,0,anchor="nw",window=hero,width=left_w-12,height=height-60)
    def size_hero(_event=None):
      hero_canvas.coords(hero_id,6,6);hero_canvas.itemconfigure(hero_id,width=max(360,hero_canvas.winfo_width()-12),height=max(540,hero_canvas.winfo_height()-12))
    hero_canvas.bind("<Configure>",lambda e:(paint_hero(e),size_hero(e)))
    brand=tk.Frame(hero,bg=NAVY);brand.pack(expand=True,fill="both",padx=42)
    tk.Label(brand,text="✦",bg=NAVY,fg="#60A5FA",font=("Segoe UI",48,"bold")).pack(anchor="w",pady=(35,8))
    tk.Label(brand,text="GRAND MOBIL",bg=NAVY,fg=WHITE,font=("Segoe UI",27,"bold"),anchor="w").pack(anchor="w",pady=(0,8))
    tk.Label(brand,text="SISTEM KASIR & ANTREAN\nPENCUCIAN MOBIL",bg=NAVY,fg="#D8E5F7",font=("Segoe UI",13,"bold"),justify="left").pack(anchor="w")
    tk.Frame(brand,bg="#3B82F6",height=4,width=78).pack(anchor="w",pady=24)
    tk.Label(brand,text="Kelola transaksi, antrean, dan pembayaran\ndengan mudah dalam satu aplikasi.",bg=NAVY,fg="#B9C9DF",font=("Segoe UI",10),justify="left").pack(anchor="w")
    tk.Label(hero,text="GRAND MOBIL POS  •  DESKTOP EDITION",bg=NAVY,fg="#91A4C2",font=("Segoe UI",8,"bold")).pack(side="bottom",anchor="w",padx=42,pady=25)

    # Kartu login menggunakan latar rounded dan konten yang diposisikan responsif.
    card_w,card_h=470,540
    card=tk.Frame(right_canvas,bg=WHITE)
    def place_login_card(_event=None):
      right_canvas.delete("card_bg")
      cw=right_canvas.winfo_width();ch=right_canvas.winfo_height()
      x=max(8,(cw-card_w)//2);y=max(8,(ch-card_h)//2)
      right_canvas.create_polygon(rounded_points(x,y,x+card_w,y+card_h,32),smooth=True,fill=WHITE,outline="#E3EAF4",width=1,tags="card_bg")
      right_canvas.tag_lower("card_bg")
      right_canvas.coords(card_id,x+34,y+30)
    card_id=right_canvas.create_window(0,0,anchor="nw",window=card,width=card_w-68,height=card_h-60)
    right_canvas.bind("<Configure>",place_login_card)

    tk.Label(card,text="Selamat Datang",bg=WHITE,fg=TEXT,font=("Segoe UI",22,"bold")).pack(anchor="w",padx=30,pady=(34,5))
    tk.Label(card,text="Masuk untuk mengelola operasional Grand Mobil.",bg=WHITE,fg=MUTED,font=("Segoe UI",9),wraplength=360,justify="left").pack(anchor="w",padx=30,pady=(0,22))
    tk.Label(card,text="USERNAME",bg=WHITE,fg="#526176",font=("Segoe UI",9,"bold")).pack(anchor="w",padx=30)

    def rounded_input(parent, password=False):
      cv=tk.Canvas(parent,height=52,bg=WHITE,highlightthickness=0)
      cv.pack(fill="x",padx=30,pady=(7,17))
      def draw(_e=None):
        cv.delete("field")
        w=max(300,cv.winfo_width())
        cv.create_polygon(rounded_points(1,1,w-1,50,18),smooth=True,fill="#F5F8FC",outline="#D9E2EF",width=1,tags="field")
        cv.tag_lower("field")
        if password:
          cv.coords(entry_id,15,26);cv.itemconfigure(entry_id,width=max(150,w-92))
          cv.coords(eye_id,w-48,26)
        else:
          cv.coords(entry_id,15,26);cv.itemconfigure(entry_id,width=max(180,w-30))
      entry=tk.Entry(cv,show="●" if password else "",relief="flat",bd=0,font=("Segoe UI",11),bg="#F5F8FC",fg=TEXT,insertbackground=TEXT)
      entry_id=cv.create_window(15,26,anchor="w",window=entry,width=300)
      if password:
        eye=tk.Canvas(cv,width=40,height=40,bg="#F5F8FC",highlightthickness=0,cursor="hand2")
        eye_id=cv.create_window(350,26,window=eye)
        self.password_visible=False
        def draw_eye():
          eye.delete("all")
          # Ikon mata yang jelas: bentuk kelopak, iris, dan pupil.
          eye.create_line(4,20,11,12,20,9,29,12,36,20,29,28,20,31,11,28,4,20,
                          smooth=True,fill="#53657D",width=2)
          eye.create_oval(14,14,26,26,outline="#53657D",width=2)
          eye.create_oval(18,18,22,22,fill="#53657D",outline="#53657D")
          if not self.password_visible: eye.create_line(7,33,33,7,fill="#53657D",width=2)
        def toggle(_event=None):
          self.password_visible=not self.password_visible
          entry.config(show="" if self.password_visible else "●")
          draw_eye()
        eye.bind("<Button-1>",toggle)
        eye.bind("<Enter>",lambda e:eye.config(bg="#EAF1FF"))
        eye.bind("<Leave>",lambda e:eye.config(bg="#F5F8FC"))
        self.eye_button=eye; self.toggle_login_password=toggle
        draw_eye()
      cv.bind("<Configure>",draw)
      return entry

    self.login_user=rounded_input(card);self.login_user.insert(0,"admin")
    tk.Label(card,text="PASSWORD",bg=WHITE,fg="#526176",font=("Segoe UI",9,"bold")).pack(anchor="w",padx=30)
    self.login_pass=rounded_input(card,password=True)
    self.login_pass.bind("<Return>",lambda e:self.do_login())

    btn=tk.Canvas(card,height=54,bg=WHITE,highlightthickness=0,cursor="hand2")
    btn.pack(fill="x",padx=30,pady=(5,15))
    def draw_btn(_e=None):
      btn.delete("all");w=max(300,btn.winfo_width())
      btn.create_polygon(rounded_points(1,1,w-1,52,22),smooth=True,fill=BLUE,outline=BLUE)
      btn.create_text(w/2,27,text="MASUK KE GRAND MOBIL  →",fill=WHITE,font=("Segoe UI",10,"bold"))
    btn.bind("<Configure>",draw_btn);btn.bind("<Button-1>",lambda e:self.do_login())
    btn.bind("<Enter>",lambda e:btn.config(bg="#EAF1FF"));btn.bind("<Leave>",lambda e:btn.config(bg=WHITE))
    tk.Label(card,text="Akun awal: admin / admin123  •  kasir / kasir123",bg=WHITE,fg=MUTED,font=("Segoe UI",8)).pack(pady=(2,4))
    tk.Label(card,text="Demi keamanan, ubah password awal setelah login.",bg=WHITE,fg=ORANGE,font=("Segoe UI",8,"bold")).pack()
    self.login_user.focus_set()

 def toggle_login_password(self):
    # Callback aktual dipasang pada ikon mata di kolom password.
    self.password_visible=not self.password_visible
    self.login_pass.config(show="" if self.password_visible else "●")
 def do_login(self):
    username=self.login_user.get().strip();password=self.login_pass.get()
    row=self.db.execute("SELECT * FROM users WHERE username=? AND active=1",(username,)).fetchone()
    if not row or not secrets.compare_digest(self.password_hash(password,row["salt"]),row["password_hash"]):
      messagebox.showerror("Login gagal","Username atau password tidak sesuai.");self.login_pass.delete(0,"end");return
    self.current_user={"username":row["username"],"role":row["role"]}
    for widget in self.root.winfo_children():
      try: widget.destroy()
      except tk.TclError: pass
    self.root.title("Grand Mobil | Sistem Kasir & Antrean")
    sw=self.root.winfo_screenwidth();sh=self.root.winfo_screenheight()
    self.root.geometry(f"{min(1280,sw-60)}x{min(780,sh-90)}+30+20");self.root.minsize(980,650)
    self.shell();self.dashboard()
 def logout(self):
    if messagebox.askyesno("Keluar akun","Yakin ingin keluar dari akun ini?"):
      self.current_user=None;self.login_screen()
 def styles(self):
    s=ttk.Style()
    try:s.theme_use("clam")
    except:pass
    s.configure("Treeview",background=WHITE,foreground=TEXT,fieldbackground=WHITE,rowheight=38,borderwidth=0,font=("Segoe UI",10))
    s.configure("Treeview.Heading",background="#EEF2F7",foreground="#526176",font=("Segoe UI",9,"bold"),relief="flat",padding=9)
    s.map("Treeview",background=[("selected",PALE)],foreground=[("selected",NAVY)])
    s.configure("TCombobox",padding=7,font=("Segoe UI",10)); s.configure("TEntry",padding=8,font=("Segoe UI",10))
 def shell(self):
    side=tk.Frame(self.root,bg=NAVY,width=246); side.pack(side="left",fill="y"); side.pack_propagate(False)
    brandbox=tk.Frame(side,bg=NAVY);brandbox.pack(fill="x",padx=10,pady=(25,28))
    tk.Label(brandbox,text="✦",bg=NAVY,fg="#60A5FA",font=("Segoe UI",20,"bold")).pack()
    tk.Label(brandbox,text="GRAND MOBIL",bg=NAVY,fg=WHITE,font=("Segoe UI",15,"bold"),anchor="center",justify="center").pack(fill="x")
    tk.Label(brandbox,text="CAR WASH MANAGEMENT",bg=NAVY,fg="#91A4C2",font=("Segoe UI",7,"bold")).pack(pady=(3,0))
    tk.Label(side,text="MENU UTAMA",bg=NAVY,fg="#91A4C2",font=("Segoe UI",8,"bold")).pack(anchor="w",padx=22,pady=(0,10))
    self.nav={}
    menu_items=[("dashboard","▦  Dashboard"),("cashier","＋  Transaksi Kasir"),("queue","◷  Antrean & Status"),("history","▤  Riwayat Transaksi")]
    if self.current_user["role"]=="admin":menu_items += [("services","⚙  Layanan & Harga"),("reports","▥  Laporan"),("settings","☷  Pengaturan")]
    for key,label in menu_items:
      b=tk.Button(side,text=label,anchor="w",bd=0,bg=NAVY,fg="#D5DEEC",activebackground="#29446E",activeforeground=WHITE,font=("Segoe UI",10),padx=20,pady=13,cursor="hand2",command=lambda k=key:self.go(k))
      b.pack(fill="x",padx=9,pady=2); self.nav[key]=b
    tk.Label(side,text="GRAND MOBIL POS  •  v8.0",bg=NAVY,fg="#91A4C2",font=("Segoe UI",8)).pack(side="bottom",pady=18)
    main=tk.Frame(self.root,bg=BG); main.pack(side="left",fill="both",expand=True)
    top=tk.Frame(main,bg=WHITE,height=68,highlightbackground=BORDER,highlightthickness=1);top.pack(fill="x");top.pack_propagate(False)
    self.title=tk.Label(top,text="Dashboard",bg=WHITE,fg=TEXT,font=("Segoe UI",16,"bold"));self.title.pack(side="left",padx=28)
    tk.Button(top,text="Keluar",command=self.logout,bg="#FDECEC",fg=RED,bd=0,padx=12,pady=7,cursor="hand2").pack(side="right",padx=(8,18),pady=12)
    role_text="Administrator" if self.current_user["role"]=="admin" else "Kasir"
    tk.Label(top,text=f'{self.current_user["username"]} • {role_text}',bg=WHITE,fg=BLUE,font=("Segoe UI",9,"bold")).pack(side="right",padx=10)
    tk.Label(top,text=date.today().strftime("%d %B %Y"),bg=WHITE,fg=MUTED,font=("Segoe UI",9)).pack(side="right",padx=12)
    self.body=tk.Frame(main,bg=BG);self.body.pack(fill="both",expand=True,padx=24,pady=22)
 def go(self,k):
    {"dashboard":self.dashboard,"cashier":self.cashier,"queue":self.queue,"history":self.history,"services":self.services,"reports":self.reports,"settings":self.settings}[k]()
 def clear(self,title,key):
    for w in self.body.winfo_children():w.destroy()
    self.title.config(text=title)
    for k,b in self.nav.items():b.config(bg="#29446E" if k==key else NAVY,fg=WHITE if k==key else "#D5DEEC")
 def q(self,sql,args=()):return self.db.execute(sql,args).fetchall()
 def card(self,parent,title,value,sub,color=BLUE):
    f=tk.Frame(parent,bg=WHITE,highlightbackground=BORDER,highlightthickness=1)
    tk.Label(f,text=title,bg=WHITE,fg=MUTED,font=("Segoe UI",9,"bold")).pack(anchor="w",padx=16,pady=(14,4))
    tk.Label(f,text=value,bg=WHITE,fg=TEXT,font=("Segoe UI",19,"bold")).pack(anchor="w",padx=16)
    tk.Label(f,text=sub,bg=WHITE,fg=color,font=("Segoe UI",8)).pack(anchor="w",padx=16,pady=(4,13))
    return f
 def tree(self,parent,cols,rows,money=()):
    wrap=tk.Frame(parent,bg=WHITE);wrap.pack(fill="both",expand=True,padx=13,pady=(0,13))
    t=ttk.Treeview(wrap,columns=[c[0] for c in cols],show="headings")
    sy=ttk.Scrollbar(wrap,orient="vertical",command=t.yview);sx=ttk.Scrollbar(wrap,orient="horizontal",command=t.xview)
    t.configure(yscrollcommand=sy.set,xscrollcommand=sx.set)
    for k,label,width in cols:t.heading(k,text=label);t.column(k,width=width,minwidth=65,anchor="w",stretch=True)
    for r in rows:
      vals=[]
      for k,_,_ in cols:
        v=r[k]
        if k in money:v=rp(v)
        vals.append(v if v is not None else "-")
      t.insert("","end",values=vals)
    t.pack(fill="both",expand=True);sx.pack(fill="x");sy.pack(side="right",fill="y")
    return t
 def field(self,parent,label,default=""):
    f=tk.Frame(parent,bg=WHITE);tk.Label(f,text=label,bg=WHITE,fg="#526176",font=("Segoe UI",9,"bold")).pack(anchor="w",pady=(0,5))
    e=ttk.Entry(f);e.pack(fill="x")
    if default:e.insert(0,default)
    return f,e
 def setting(self,k,default=""):
    r=self.q("SELECT value FROM settings WHERE key=?",(k,));return r[0]["value"] if r else default
 def dashboard(self):
    self.clear("Dashboard","dashboard");today=date.today().isoformat();month=date.today().strftime("%Y-%m")
    d=self.q("SELECT COUNT(*) n,COALESCE(SUM(total),0) total FROM transactions WHERE substr(created_at,1,10)=?",(today,))[0]
    m=self.q("SELECT COUNT(*) n,COALESCE(SUM(total),0) total FROM transactions WHERE strftime('%Y-%m',created_at)=?",(month,))[0]
    w=self.q("SELECT COUNT(*) n FROM transactions WHERE wash_status!='Selesai'")[0]["n"]
    u=self.q("SELECT COUNT(*) n FROM transactions WHERE payment_status='Belum Bayar'")[0]["n"]
    row=tk.Frame(self.body,bg=BG);row.pack(fill="x")
    for i,x in enumerate([("Pendapatan Hari Ini",rp(d["total"]),f'{d["n"]} transaksi',GREEN),("Pendapatan Bulan Ini",rp(m["total"]),f'{m["n"]} transaksi',BLUE),("Antrean Aktif",str(w),"Belum selesai dicuci",ORANGE),("Belum Bayar",str(u),"Menunggu pembayaran",RED)]):
      self.card(row,*x).pack(side="left",fill="x",expand=True,padx=(0 if i==0 else 10,0))
    panel=tk.Frame(self.body,bg=WHITE,highlightbackground=BORDER,highlightthickness=1);panel.pack(fill="both",expand=True,pady=18)
    tk.Label(panel,text="Antrean Kendaraan Terbaru",bg=WHITE,fg=TEXT,font=("Segoe UI",12,"bold")).pack(anchor="w",padx=18,pady=15)
    rows=self.q("SELECT invoice,customer,plate,service,wash_status,payment_status FROM transactions WHERE wash_status!='Selesai' ORDER BY id ASC LIMIT 12")
    self.tree(panel,[("invoice","Invoice",145),("customer","Pelanggan",140),("plate","No. Polisi",100),("service","Layanan",150),("wash_status","Status Cuci",130),("payment_status","Pembayaran",125)],rows)
 def cashier(self):
    self.clear("Transaksi Kasir","cashier")
    outer=tk.Frame(self.body,bg=BG);outer.pack(fill="both",expand=True)
    form=tk.Frame(outer,bg=WHITE,highlightbackground=BORDER,highlightthickness=1);form.pack(side="left",fill="both",expand=True,padx=(0,14))
    side=tk.Frame(outer,bg=WHITE,width=380,highlightbackground=BORDER,highlightthickness=1);side.pack(side="right",fill="y");side.pack_propagate(False)
    tk.Label(form,text="Transaksi Baru",bg=WHITE,fg=TEXT,font=("Segoe UI",14,"bold")).pack(anchor="w",padx=22,pady=(20,4))
    tk.Label(form,text="Daftarkan kendaraan yang datang untuk masuk ke antrean.",bg=WHITE,fg=MUTED,font=("Segoe UI",9)).pack(anchor="w",padx=22,pady=(0,15))
    g=tk.Frame(form,bg=WHITE);g.pack(fill="x",padx=22)
    self.cf,self.customer=self.field(g,"Nama Pelanggan");self.vf,self.vehicle=self.field(g,"Jenis Kendaraan","Mobil");self.pf,self.plate=self.field(g,"Nomor Polisi")
    for i,f in enumerate([self.cf,self.vf,self.pf]):f.grid(row=i//2,column=i%2,sticky="ew",padx=(0,14),pady=8)
    g.columnconfigure(0,weight=1);g.columnconfigure(1,weight=1)
    tk.Label(form,text="Pilih Layanan",bg=WHITE,fg=TEXT,font=("Segoe UI",10,"bold")).pack(anchor="w",padx=22,pady=(15,6))
    self.srows=self.q("SELECT name,price FROM services ORDER BY name")
    self.service=ttk.Combobox(form,state="readonly",values=[f'{r["name"]} — {rp(r["price"])}' for r in self.srows])
    if self.srows:self.service.current(0)
    self.service.pack(fill="x",padx=22);self.service.bind("<<ComboboxSelected>>",lambda e:self.calc())
    df,self.discount=self.field(form,"Diskon (Rp)","0");df.pack(anchor="w",padx=22,pady=16);self.discount.bind("<KeyRelease>",lambda e:self.calc())
    tk.Label(side,text="RINGKASAN TAGIHAN",bg=WHITE,fg=MUTED,font=("Segoe UI",9,"bold")).pack(anchor="w",padx=20,pady=(22,18))
    self.price_lbl=self.line(side,"Harga Layanan",rp(0));self.disc_lbl=self.line(side,"Diskon",rp(0))
    tk.Frame(side,bg=BORDER,height=1).pack(fill="x",padx=20,pady=14)
    totalbox=tk.Frame(side,bg="#F4F7FB",padx=12,pady=10);totalbox.pack(fill="x",padx=18,pady=(2,8))
    tk.Label(totalbox,text="TOTAL TAGIHAN",bg="#F4F7FB",fg=TEXT,font=("Segoe UI",9,"bold")).pack(anchor="w")
    self.total_lbl=tk.Label(totalbox,text=rp(0),bg="#F4F7FB",fg=BLUE,font=("Segoe UI",16,"bold"),anchor="w")
    self.total_lbl.pack(anchor="w",pady=(3,0))
    tk.Label(side,text="KAPAN PELANGGAN MEMBAYAR?",bg=WHITE,fg="#526176",font=("Segoe UI",9,"bold")).pack(anchor="w",padx=20,pady=(18,7))
    self.paychoice=tk.StringVar(value="Bayar sekarang")
    choicebox=tk.Frame(side,bg="#F4F7FB",padx=8,pady=7);choicebox.pack(fill="x",padx=20)
    ttk.Radiobutton(choicebox,text="Bayar sekarang",variable=self.paychoice,value="Bayar sekarang",command=self.payment_mode).pack(anchor="w",pady=3)
    ttk.Radiobutton(choicebox,text="Bayar nanti",variable=self.paychoice,value="Bayar nanti",command=self.payment_mode).pack(anchor="w",pady=3)
    tk.Label(side,text="Pilih 'Bayar sekarang' jika pelanggan melunasi saat transaksi. Pilih 'Bayar nanti' jika belum membayar.",bg=WHITE,fg=MUTED,font=("Segoe UI",8),wraplength=320,justify="left").pack(anchor="w",padx=20,pady=(5,8))
    self.payment_fields=tk.Frame(side,bg=WHITE);self.payment_fields.pack(fill="x")
    tk.Label(self.payment_fields,text="Metode Pembayaran",bg=WHITE,fg="#526176",font=("Segoe UI",9,"bold")).pack(anchor="w",padx=20,pady=(5,5))
    self.method=tk.StringVar(value="Tunai");self.method_box=ttk.Combobox(self.payment_fields,textvariable=self.method,state="readonly",values=["Tunai","QRIS","Transfer","Debit"]);self.method_box.pack(fill="x",padx=20)
    tk.Label(self.payment_fields,text="Uang Diterima (Rp)",bg=WHITE,fg="#526176",font=("Segoe UI",9,"bold")).pack(anchor="w",padx=20,pady=(10,5))
    self.paid=ttk.Entry(self.payment_fields);self.paid.pack(fill="x",padx=20);self.paid.insert(0,"0");self.paid.bind("<KeyRelease>",lambda e:self.calc())
    self.change_lbl=self.line(self.payment_fields,"Kembalian",rp(0))
    tk.Label(side,text="Status cuci awal: MENUNGGU",bg=PALE,fg=BLUE,font=("Segoe UI",9,"bold"),pady=8).pack(fill="x",padx=20,pady=(15,5))
    tk.Button(side,text="SIMPAN & MASUKKAN ANTREAN",command=self.save,bg=BLUE,fg=WHITE,bd=0,font=("Segoe UI",9,"bold"),pady=12,justify="center",height=2).pack(fill="x",padx=18,pady=10)
    self.payment_mode()
    self.calc()
 def line(self,parent,label,value,bold=False):
    f=tk.Frame(parent,bg=WHITE);f.pack(fill="x",padx=20,pady=4)
    tk.Label(f,text=label,bg=WHITE,fg=TEXT if bold else MUTED,font=("Segoe UI",10,"bold" if bold else "normal")).pack(side="left")
    v=tk.Label(f,text=value,bg=WHITE,fg=BLUE if bold else TEXT,font=("Segoe UI",11 if bold else 9,"bold"));v.pack(side="right");return v
 def calc(self):
    if not hasattr(self,"service") or not self.service.winfo_exists():return
    i=self.service.current();p=int(self.srows[i]["price"]) if i>=0 else 0;d=min(p,amount(self.discount.get()));t=p-d;paid=amount(self.paid.get())
    self.price_lbl.config(text=rp(p));self.disc_lbl.config(text=rp(d));self.total_lbl.config(text=rp(t));self.change_lbl.config(text=rp(max(0,paid-t)))
 def payment_mode(self):
    now=self.paychoice.get()=="Bayar sekarang"
    state="readonly" if now else "disabled"
    if now:
      self.payment_fields.pack(fill="x")
    else:
      self.payment_fields.pack_forget()
      self.change_lbl.config(text=rp(0))
    self.method_box.configure(state=state)
    self.paid.configure(state="normal" if now else "disabled")
    self.calc()
 def save(self):
    c=self.customer.get().strip();v=self.vehicle.get().strip()
    if not c or not v:messagebox.showwarning("Data belum lengkap","Nama pelanggan dan kendaraan wajib diisi.");return
    if self.service.current()<0:messagebox.showwarning("Layanan","Pilih layanan terlebih dahulu.");return
    p=int(self.srows[self.service.current()]["price"]);d=min(p,amount(self.discount.get()));t=p-d;ps="Sudah Bayar" if self.paychoice.get()=="Bayar sekarang" else "Belum Bayar";paid=amount(self.paid.get())
    if ps=="Sudah Bayar":
      if self.method.get()=="Tunai" and paid<t:messagebox.showwarning("Pembayaran kurang","Uang diterima belum cukup.");return
      if self.method.get()!="Tunai" and paid==0:paid=t
    else:paid=0
    change=max(0,paid-t) if ps=="Sudah Bayar" else 0
    inv="GM-"+datetime.now().strftime("%y%m%d%H%M%S%f")[:-3];now=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    self.db.execute("""INSERT INTO transactions(invoice,customer,vehicle,plate,service,price,discount,total,payment,change_amount,method,cashier,wash_status,payment_status,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
      (inv,c,v,self.plate.get().strip(),self.srows[self.service.current()]["name"],p,d,t,paid,change,self.method.get(),self.setting("cashier","Admin"),"Menunggu",ps,now,now))
    self.db.commit();self.receipt(inv)
 def receipt(self,inv):
    r=self.q("SELECT * FROM transactions WHERE invoice=?",(inv,))[0]
    w=tk.Toplevel(self.root);w.title("Bukti Transaksi");w.configure(bg=WHITE);w.resizable(False,False)
    sw=w.winfo_screenwidth();sh=w.winfo_screenheight()
    final_w,final_h=min(440,sw-40),min(650,sh-80)
    x=max(0,(sw-final_w)//2);y=max(0,(sh-final_h)//2)
    # Jendela langsung dibuat berukuran penuh agar isi struk tidak terpotong.
    # Animasi hanya menggeser posisi jendela, bukan mengubah tinggi kontennya.
    w.geometry(f"{final_w}x{final_h}+{x}+{y+24}")
    def slide_in(step=0):
      offset=max(0,24-step*4)
      w.geometry(f"{final_w}x{final_h}+{x}+{y+offset}")
      if offset>0:w.after(12,lambda:slide_in(step+1))
    w.after(10,slide_in)
    try:
      import winsound
      winsound.Beep(1450,75)
      winsound.Beep(1850,65)
    except Exception:
      try:w.bell()
      except Exception:pass
    tk.Label(w,text="✦ GRAND MOBIL",bg=WHITE,fg=NAVY,font=("Segoe UI",18,"bold")).pack(pady=(20,3))
    tk.Label(w,text="BUKTI TRANSAKSI / TAGIHAN",bg=WHITE,fg=MUTED).pack()
    b=tk.Frame(w,bg=WHITE);b.pack(fill="x",padx=26,pady=18)
    for k,val in [("Invoice",r["invoice"]),("Tanggal",r["created_at"]),("Pelanggan",r["customer"]),("Kendaraan",r["vehicle"]),("No. Polisi",r["plate"] or "-"),("Layanan",r["service"]),("Total",rp(r["total"])),("Status Cuci",r["wash_status"]),("Pembayaran",r["payment_status"]),("Metode",r["method"]),("Dibayar",rp(r["payment"])),("Kembalian",rp(r["change_amount"]))]:
      x=tk.Frame(b,bg=WHITE);x.pack(fill="x",pady=4);tk.Label(x,text=k,bg=WHITE,fg=MUTED).pack(side="left");tk.Label(x,text=val,bg=WHITE,fg=TEXT,font=("Segoe UI",9,"bold")).pack(side="right")
    tk.Button(w,text="Simpan Struk TXT",command=lambda:self.export_receipt(r),bg=PALE,fg=BLUE,bd=0,padx=16,pady=10).pack(pady=8)
 def export_receipt(self,r):
    p=filedialog.asksaveasfilename(defaultextension=".txt",initialfile=r["invoice"]+".txt",filetypes=[("Text","*.txt")])
    if not p:return
    keys=["invoice","created_at","customer","vehicle","plate","service","total","wash_status","payment_status","method","payment","change_amount"]
    labels=["Invoice","Tanggal","Pelanggan","Kendaraan","No Polisi","Layanan","Total","Status Cuci","Pembayaran","Metode","Dibayar","Kembalian"]
    with open(p,"w",encoding="utf-8") as f:
      f.write("GRAND MOBIL\\nBUKTI TRANSAKSI\\n"+"-"*32+"\\n")
      for k,l in zip(keys,labels):f.write(f"{l}: {rp(r[k]) if k in ('total','payment','change_amount') else r[k]}\\n")
    messagebox.showinfo("Sukses","Struk disimpan.")
 def queue(self):
    self.clear("Antrean & Status Kendaraan","queue")
    top=tk.Frame(self.body,bg=BG);top.pack(fill="x",pady=(0,10))
    tk.Label(top,text="Pilih kartu kendaraan, lalu perbarui progres cuci atau pembayaran.",bg=BG,fg=MUTED).pack(side="left")
    tk.Button(top,text="Muat Ulang",command=self.queue,bg=BLUE,fg=WHITE,bd=0,padx=14,pady=8,cursor="hand2").pack(side="right")
    stats=tk.Frame(self.body,bg=BG);stats.pack(fill="x",pady=(0,10))
    for i,(label,status,col) in enumerate([("Menunggu","Menunggu",ORANGE),("Sedang Dicuci","Sedang Dicuci",BLUE),("Selesai Dicuci","Selesai",GREEN)]):
      n=self.q("SELECT COUNT(*) n FROM transactions WHERE wash_status=?",(status,))[0]["n"]
      self.card(stats,label,str(n),"Kendaraan",col).pack(side="left",fill="x",expand=True,padx=(0 if i==0 else 10,0))
    panel=tk.Frame(self.body,bg=WHITE,highlightbackground=BORDER,highlightthickness=1);panel.pack(fill="both",expand=True)
    tk.Label(panel,text="Daftar Antrean Kendaraan",bg=WHITE,fg=TEXT,font=("Segoe UI",12,"bold")).pack(anchor="w",padx=18,pady=(14,8))
    list_area=tk.Frame(panel,bg=WHITE);list_area.pack(fill="both",expand=True,padx=12,pady=(0,8))
    cv=tk.Canvas(list_area,bg=WHITE,highlightthickness=0);sy=ttk.Scrollbar(list_area,orient="vertical",command=cv.yview)
    rows_frame=tk.Frame(cv,bg=WHITE);win=cv.create_window((0,0),window=rows_frame,anchor="nw")
    rows_frame.bind("<Configure>",lambda e:cv.configure(scrollregion=cv.bbox("all")))
    cv.bind("<Configure>",lambda e:cv.itemconfigure(win,width=e.width))
    cv.configure(yscrollcommand=sy.set);cv.pack(side="left",fill="both",expand=True);sy.pack(side="right",fill="y")
    rows=self.q("SELECT * FROM transactions ORDER BY CASE wash_status WHEN 'Menunggu' THEN 1 WHEN 'Sedang Dicuci' THEN 2 ELSE 3 END,id ASC")
    self.selected_queue_invoice=None;row_widgets={}
    def pill(parent,text,bg,fg):
      width=max(112, min(170, len(text)*8+30))
      c=tk.Canvas(parent,width=width,height=30,bg=WHITE,highlightthickness=0)
      c.create_polygon([14,1,width-14,1,width,1,width,15,width,29,width-14,29,14,29,0,29,0,15,0,1],smooth=True,fill=bg,outline=bg)
      c.create_text(width/2,15,text=text,fill=fg,font=("Segoe UI",8,"bold"))
      return c
    def select_invoice(inv):
      self.selected_queue_invoice=inv
      for key,frame in row_widgets.items():
        frame.config(highlightbackground=BLUE if key==inv else BORDER,highlightthickness=2 if key==inv else 1)
    for r in rows:
      inv=r["invoice"]
      frame=tk.Frame(rows_frame,bg=WHITE,highlightbackground=BORDER,highlightthickness=1)
      frame.pack(fill="x",pady=4,padx=3)
      row_widgets[inv]=frame
      info=tk.Frame(frame,bg=WHITE);info.pack(side="left",fill="both",expand=True,padx=13,pady=9)
      tk.Label(info,text=f'{r["customer"]}  •  {r["vehicle"]}',bg=WHITE,fg=TEXT,font=("Segoe UI",10,"bold"),anchor="w").pack(anchor="w")
      tk.Label(info,text=f'{r["plate"] or "Tanpa nomor polisi"}   |   {r["service"]}',bg=WHITE,fg=MUTED,font=("Segoe UI",8),anchor="w").pack(anchor="w",pady=(3,0))
      badges=tk.Frame(frame,bg=WHITE);badges.pack(side="right",padx=12,pady=8)
      wash=r["wash_status"] or "Menunggu"
      if wash=="Selesai": wash_label="Selesai Dicuci";wash_bg="#E7F7EF";wash_fg=GREEN
      elif wash=="Sedang Dicuci":wash_label=wash;wash_bg=PALE;wash_fg=BLUE
      else:wash_label="Menunggu";wash_bg="#FFF4DF";wash_fg=ORANGE
      pill(badges,wash_label,wash_bg,wash_fg).pack(anchor="e",pady=(0,4))
      pay=r["payment_status"] or "Belum Bayar"
      pay_bg="#E7F7EF" if pay=="Sudah Bayar" else "#FFF4DF"
      pay_fg=GREEN if pay=="Sudah Bayar" else ORANGE
      pill(badges,pay,pay_bg,pay_fg).pack(anchor="e")
      for widget in (frame,info,badges):widget.bind("<Button-1>",lambda e,i=inv:select_invoice(i))
      for widget in info.winfo_children():widget.bind("<Button-1>",lambda e,i=inv:select_invoice(i))
      for widget in badges.winfo_children():widget.bind("<Button-1>",lambda e,i=inv:select_invoice(i))
    if not rows:tk.Label(rows_frame,text="Belum ada kendaraan dalam antrean.",bg=WHITE,fg=MUTED,font=("Segoe UI",10)).pack(pady=35)
    actions=tk.Frame(panel,bg=WHITE);actions.pack(fill="x",padx=16,pady=(0,14))
    tk.Label(actions,text="Perbarui status kendaraan terpilih:",bg=WHITE,fg=MUTED).pack(side="left",padx=(0,8))
    def chosen():
      inv=self.selected_queue_invoice
      if not inv:messagebox.showwarning("Pilih kendaraan","Klik kartu kendaraan yang ingin diperbarui.");return None
      return inv
    def wash(status):
      inv=chosen()
      if inv:
        self.db.execute("UPDATE transactions SET wash_status=?,updated_at=? WHERE invoice=?",(status,datetime.now().strftime("%Y-%m-%d %H:%M:%S"),inv));self.db.commit();self.queue()
    def paid():
      inv=chosen()
      if not inv:return
      r=self.q("SELECT * FROM transactions WHERE invoice=?",(inv,))[0]
      if r["payment_status"]=="Sudah Bayar":messagebox.showinfo("Info","Transaksi sudah dibayar.");return
      if messagebox.askyesno("Konfirmasi",f"Tandai {rp(r['total'])} sebagai SUDAH BAYAR?"):
        self.db.execute("UPDATE transactions SET payment_status='Sudah Bayar',payment=total,change_amount=0,updated_at=? WHERE invoice=?",(datetime.now().strftime("%Y-%m-%d %H:%M:%S"),inv));self.db.commit();self.queue()
    for label,status,bg,fg in [("Menunggu","Menunggu","#FFF4DF",ORANGE),("Sedang Dicuci","Sedang Dicuci",PALE,BLUE),("Selesai Dicuci","Selesai","#E7F7EF",GREEN)]:
      tk.Button(actions,text=label,command=lambda s=status:wash(s),bg=bg,fg=fg,bd=0,padx=12,pady=8,cursor="hand2",font=("Segoe UI",8,"bold")).pack(side="left",padx=3)
    tk.Button(actions,text="Tandai Sudah Bayar",command=paid,bg=BLUE,fg=WHITE,bd=0,padx=12,pady=8,cursor="hand2").pack(side="left",padx=5)
 def history(self):
    self.clear("Riwayat Transaksi","history")
    head=tk.Frame(self.body,bg=BG);head.pack(fill="x",pady=(0,10))
    tk.Label(head,text="Cari invoice, pelanggan, atau nomor polisi",bg=BG,fg=MUTED).pack(side="left")
    search=ttk.Entry(head,width=32);search.pack(side="left",padx=10)
    tk.Button(head,text="Ekspor CSV",command=self.csv,bg=BLUE,fg=WHITE,bd=0,padx=14,pady=8).pack(side="right")
    panel=tk.Frame(self.body,bg=WHITE,highlightbackground=BORDER,highlightthickness=1);panel.pack(fill="both",expand=True)
    tree=self.tree(panel,[("invoice","No. Invoice",180),("customer","Pelanggan",110),("vehicle","Kendaraan",82),("plate","No. Polisi",88),("service","Layanan",112),("total","Total",92),("wash_status","Status Cuci",92),("payment_status","Bayar",88),("created_at","Tanggal",125)],self.q("SELECT * FROM transactions ORDER BY id DESC"),("total",))
    def refresh(*_):
      q="%"+search.get()+"%";rows=self.q("SELECT * FROM transactions WHERE invoice LIKE ? OR customer LIKE ? OR plate LIKE ? ORDER BY id DESC",(q,q,q));tree.delete(*tree.get_children())
      for r in rows:tree.insert("","end",values=(r["invoice"],r["customer"],r["vehicle"],r["plate"] or "-",r["service"],rp(r["total"]),r["wash_status"],r["payment_status"],r["created_at"]))
    search.bind("<KeyRelease>",refresh)
 def csv(self):
    rows=self.q("SELECT invoice,customer,vehicle,plate,service,price,discount,total,payment,change_amount,method,cashier,wash_status,payment_status,created_at,updated_at FROM transactions ORDER BY id DESC")
    p=filedialog.asksaveasfilename(defaultextension=".csv",initialfile="laporan_grand_mobil.csv",filetypes=[("CSV","*.csv")])
    if not p:return
    with open(p,"w",newline="",encoding="utf-8-sig") as f:
      w=csv.writer(f);w.writerow(rows[0].keys() if rows else ["invoice","customer","wash_status","payment_status"])
      for r in rows:w.writerow(list(r))
    messagebox.showinfo("Sukses","Laporan CSV berhasil diekspor.")
 def services(self):
    self.clear("Layanan & Harga","services")
    panel=tk.Frame(self.body,bg=WHITE,highlightbackground=BORDER,highlightthickness=1);panel.pack(fill="both",expand=True)
    head=tk.Frame(panel,bg=WHITE);head.pack(fill="x",padx=18,pady=16)
    tk.Label(head,text="Daftar Layanan",bg=WHITE,fg=TEXT,font=("Segoe UI",13,"bold")).pack(side="left")
    tk.Button(head,text="+ Tambah Layanan",command=self.service_form,bg=BLUE,fg=WHITE,bd=0,padx=14,pady=8).pack(side="right")
    tree=self.tree(panel,[("id","ID",60),("name","Nama Layanan",300),("price","Harga",150)],self.q("SELECT * FROM services ORDER BY id"),("price",))
    def edit():
      s=tree.selection()
      if not s:messagebox.showinfo("Pilih","Pilih layanan dulu.");return
      v=tree.item(s[0],"values");self.service_form(v[1],v[2].replace("Rp ","").replace(".",""))
    def delete():
      s=tree.selection()
      if s:
        v=tree.item(s[0],"values")
        if messagebox.askyesno("Hapus",f"Hapus layanan {v[1]}?"):self.db.execute("DELETE FROM services WHERE id=?",(v[0],));self.db.commit();self.services()
    a=tk.Frame(panel,bg=WHITE);a.pack(anchor="e",padx=18,pady=(0,16))
    tk.Button(a,text="Edit",command=edit,bg=PALE,fg=BLUE,bd=0,padx=14,pady=8).pack(side="left",padx=4)
    tk.Button(a,text="Hapus",command=delete,bg="#FDECEC",fg=RED,bd=0,padx=14,pady=8).pack(side="left",padx=4)
 def service_form(self,name="",price=""):
    w=tk.Toplevel(self.root);w.title("Data Layanan");w.geometry("360x250");w.configure(bg=WHITE);w.resizable(False,False)
    tk.Label(w,text="Data Layanan",bg=WHITE,fg=TEXT,font=("Segoe UI",14,"bold")).pack(anchor="w",padx=22,pady=(20,12))
    f,n=self.field(w,"Nama Layanan",name);f.pack(fill="x",padx=22,pady=5)
    f,p=self.field(w,"Harga (angka)",price);f.pack(fill="x",padx=22,pady=5)
    def save():
      if not n.get().strip() or amount(p.get())<=0:messagebox.showwarning("Data","Isi nama dan harga dengan benar.");return
      try:
        if name:self.db.execute("UPDATE services SET name=?,price=? WHERE name=?",(n.get().strip(),amount(p.get()),name))
        else:self.db.execute("INSERT INTO services(name,price) VALUES(?,?)",(n.get().strip(),amount(p.get())))
        self.db.commit();w.destroy();self.services()
      except sqlite3.IntegrityError:messagebox.showerror("Duplikat","Nama layanan sudah ada.")
    tk.Button(w,text="Simpan",command=save,bg=BLUE,fg=WHITE,bd=0,pady=10).pack(fill="x",padx=22,pady=14)
 def reports(self):
    self.clear("Laporan Pendapatan","reports")
    d=self.q("SELECT COUNT(*) n,COALESCE(SUM(total),0) total FROM transactions WHERE substr(created_at,1,10)=?",(date.today().isoformat(),))[0]
    m=self.q("SELECT COUNT(*) n,COALESCE(SUM(total),0) total FROM transactions WHERE strftime('%Y-%m',created_at)=?",(date.today().strftime("%Y-%m"),))[0]
    row=tk.Frame(self.body,bg=BG);row.pack(fill="x")
    self.card(row,"Pendapatan Hari Ini",rp(d["total"]),f'{d["n"]} transaksi',GREEN).pack(side="left",fill="x",expand=True)
    self.card(row,"Pendapatan Bulan Ini",rp(m["total"]),f'{m["n"]} transaksi',BLUE).pack(side="left",fill="x",expand=True,padx=12)
    panel=tk.Frame(self.body,bg=WHITE,highlightbackground=BORDER,highlightthickness=1);panel.pack(fill="both",expand=True,pady=16)
    tk.Label(panel,text="Rekap Pendapatan per Hari",bg=WHITE,fg=TEXT,font=("Segoe UI",12,"bold")).pack(anchor="w",padx=18,pady=14)
    rows=self.q("SELECT substr(created_at,1,10) tanggal,COUNT(*) transaksi,SUM(total) pendapatan FROM transactions GROUP BY substr(created_at,1,10) ORDER BY tanggal DESC")
    self.tree(panel,[("tanggal","Tanggal",180),("transaksi","Jumlah Transaksi",180),("pendapatan","Pendapatan",180)],rows,("pendapatan",))
    tk.Button(self.body,text="Ekspor Semua Transaksi CSV",command=self.csv,bg=BLUE,fg=WHITE,bd=0,padx=15,pady=9).pack(anchor="e")
 def settings(self):
    self.clear("Pengaturan","settings")
    panel=tk.Frame(self.body,bg=WHITE,highlightbackground=BORDER,highlightthickness=1);panel.pack(fill="x")
    tk.Label(panel,text="Profil Usaha & Kasir",bg=WHITE,fg=TEXT,font=("Segoe UI",13,"bold")).pack(anchor="w",padx=22,pady=(20,12))
    f,n=self.field(panel,"Nama Usaha",self.setting("business_name","Grand Mobil"));f.pack(fill="x",padx=22,pady=6)
    f,a=self.field(panel,"Alamat Usaha",self.setting("address",""));f.pack(fill="x",padx=22,pady=6)
    f,c=self.field(panel,"Nama Kasir",self.setting("cashier","Admin"));f.pack(fill="x",padx=22,pady=6)
    def save():
      for k,v in [("business_name",n.get().strip()),("address",a.get().strip()),("cashier",c.get().strip())]:self.db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)",(k,v))
      self.db.commit();messagebox.showinfo("Tersimpan","Pengaturan berhasil disimpan.")
    tk.Button(panel,text="Simpan Pengaturan",command=save,bg=BLUE,fg=WHITE,bd=0,padx=18,pady=10).pack(anchor="w",padx=22,pady=18)
    if self.current_user["role"]=="admin":
      accounts=tk.Frame(self.body,bg=WHITE,highlightbackground=BORDER,highlightthickness=1);accounts.pack(fill="x",pady=14)
      tk.Label(accounts,text="Keamanan & Akun Pengguna",bg=WHITE,fg=TEXT,font=("Segoe UI",12,"bold")).pack(anchor="w",padx=22,pady=(16,8))
      tk.Label(accounts,text="Akun bawaan: admin dan kasir. Ganti password awal agar akun tidak mudah ditebak.",bg=WHITE,fg=MUTED,font=("Segoe UI",9),wraplength=850,justify="left").pack(anchor="w",padx=22,pady=(0,10))
      af=tk.Frame(accounts,bg=WHITE);af.pack(fill="x",padx=22,pady=(0,14))
      f,u=self.field(af,"Username akun","kasir");f.pack(side="left",fill="x",expand=True,padx=(0,8))
      f,pw=self.field(af,"Password baru");pw.config(show="●");f.pack(side="left",fill="x",expand=True,padx=8)
      f,role=self.field(af,"Peran (admin/kasir)","kasir");f.pack(side="left",fill="x",expand=True,padx=8)
      def save_user():
        un=u.get().strip();password=pw.get();rl=role.get().strip().lower()
        if not un or len(password)<6 or rl not in ("admin","kasir"):
          messagebox.showwarning("Data akun","Isi username, password minimal 6 karakter, dan peran admin/kasir.");return
        salt=secrets.token_hex(16);digest=self.password_hash(password,salt)
        try:
          self.db.execute("INSERT INTO users(username,password_hash,salt,role,created_at) VALUES(?,?,?,?,?) ON CONFLICT(username) DO UPDATE SET password_hash=excluded.password_hash,salt=excluded.salt,role=excluded.role,active=1",(un,digest,salt,rl,datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
          self.db.commit();pw.delete(0,"end");messagebox.showinfo("Akun tersimpan",f"Akun {un} berhasil dibuat/diperbarui.")
        except sqlite3.Error as e:messagebox.showerror("Gagal",str(e))
      tk.Button(accounts,text="Simpan / Perbarui Akun",command=save_user,bg=BLUE,fg=WHITE,bd=0,padx=14,pady=9).pack(anchor="e",padx=22,pady=(0,16))
      tk.Label(self.body,text="Backup database otomatis dibuat di folder backups setiap aplikasi dibuka.",bg=BG,fg=GREEN,font=("Segoe UI",9,"bold")).pack(anchor="w",pady=5)
    tk.Label(self.body,text="Database transaksi tersimpan pada grand_mobil.db. Jangan hapus file database atau folder backups.",bg=BG,fg=MUTED).pack(anchor="w",pady=8)
 def close(self):
    self.db.close();self.root.destroy()

if __name__=="__main__":
 root=tk.Tk();app=App(root);root.protocol("WM_DELETE_WINDOW",app.close);root.mainloop()
