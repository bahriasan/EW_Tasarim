"""Tkinter masaüstü arayüzü."""
import math
import tkinter as tk
from tkinter import font as tkfont
from tkinter import filedialog, messagebox, simpledialog, ttk

import matplotlib

matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402

from . import engine as E  # noqa: E402
from .model import ANT, ARM_OPTS, BAND_NAMES, NFFT, PRESETS, TYPELABEL, WINS, Design, adc_sync  # noqa: E402

BW, BH, GAP, X0 = 156, 110, 50, 70
ROW_DR, ROW_JAM = 34, 370
FILL = dict(amp="#e3efe6", mixer="#fbe9cf", loss="#eceff4", filter="#e3ecf8", manifold="#e3ecf8", limiter="#efe2f4",
            adc="#fdf0c8", drfm="#fdf0c8", fft="#dff0e6", src="#fbe3e3", atten="#eceff4", dsa="#eceff4", cplout="#eceff4", det="#e7f0f7", cmp="#e7f0f7")

FIELDS = {
    "loss": [("il", "Kayıp (dB)"), ("iip3", "IIP3 (dBm)"), ("iip2", "IIP2 (dBm)")],
    "cplout": [("iip3", "IIP3 (dBm)"), ("iip2", "IIP2 (dBm)")],
    "filter": [("il", "Kayıp (dB)"), ("fc", "Merkez (GHz)"), ("fbw", "BW (GHz)"), ("rej", "Reddetme (dB)"),
               ("iip3", "IIP3"), ("iip2", "IIP2")],
    "manifold": [("il", "Kayıp (dB)"), ("rej", "Reddetme (dB)"),
                 ("armsel", "Kol genişliği / örtüşme", "choice", list(ARM_OPTS)),
                 ("auto", "Otomatik (f_DR'a göre)", "bool"),
                 ("iip3", "IIP3"), ("iip2", "IIP2")],
    "fft": [("N", "FFT noktası", "choice", NFFT), ("win", "Pencere", "choice", list(WINS))],
    "adc": [("fs", "fs (GSPS)"), ("n", "Bit"), ("nsd", "Termal NSD (dBFS/Hz)"), ("jit", "Jitter (fs)"), ("pfs", "Tam ölçek (dBm)"),
            ("hd", "HD (dBc)"), ("fixed", "Sabit spur (dBc)"),
            ("bw", "Analog giriş BW (GHz, -3 dB)"), ("fold", "Gürültü katlanması hesabı", "bool")],
    "drfm": [("fs", "fs (GSPS)"), ("n", "Bit"), ("nsd", "Termal NSD (dBFS/Hz)"), ("jit", "Jitter (fs)"), ("pfs", "Tam ölçek (dBm)"),
             ("hd", "HD (dBc)"), ("fixed", "Sabit spur (dBc)"), ("bw", "Analog giriş BW (GHz, -3 dB)"),
             ("fold", "Gürültü katlanması hesabı", "bool"), ("mode", "Mod", "choice", ["max", "lin"]),
             ("gain", "Kazanç (dB)"), ("dac", "DAC çıkışı (dBm)"), ("lat", "Gecikme (ns)")],
    "src": [("pout", "Çıkış (dBm)"), ("bn", "Bant (MHz)"), ("iip3", "IIP3"), ("iip2", "IIP2")],
    "atten": [("il", "Bypass kaybı (dB)"), ("att", "Pad ek kaybı (dB)"),
              ("on", "Pad devrede (kapalı=bypass)", "bool"),
              ("iip3", "IIP3 (anahtarlar)"), ("iip2", "IIP2 (anahtarlar)")],
    "dsa": [("il", "0 dB durumu kaybı (dB)"), ("set", "Ayar (dB)"), ("rng", "Aralık max (dB)"), ("step", "Adım (dB)"),
            ("iip3", "IIP3"), ("iip2", "IIP2")],
    "det": [("dlo", "Ölçüm alt sınırı (dBm)"), ("dhi", "Ölçüm üst sınırı (dBm)")],
    "cmp": [("thr", "Eşik: LNA girişi (dBm)"), ("hys", "Histerezis (dB)"),
            ("auto", "Otomatik: eşik aşılınca LNA'yı bypass'a al", "bool")],
    "limiter": [("il", "Kayıp (dB)"), ("leak", "Sızıntı (dBm)"), ("iip3", "IIP3"), ("iip2", "IIP2")],
    "amp": [("g", "Kazanç (dB)"), ("nf", "NF (dB)"), ("p1", "P1dB (dBm)"), ("p1ref", "P1dB referansı (out=çıkış, in=giriş)", "choice", ["out", "in"]),
            ("iip3", "IIP3"), ("iip2", "IIP2"), ("riso", "Ters izolasyon (dB)"),
            ("byp", "Bypass (elle; otomatik kapalıysa)", "bool"), ("bl", "Bypass kaybı (dB)"),
            ("biip3", "Bypass IIP3 (anahtarlar)"), ("biip2", "Bypass IIP2"), ("bp1", "Bypass IP1dB")],
    "mixer": [("g", "Dönüşüm kazancı (dB)"), ("nf", "NF (dB)"), ("p1", "P1dB"), ("p1ref", "P1dB referansı (out=çıkış, in=giriş)", "choice", ["out", "in"]),
              ("iip3", "IIP3"), ("iip2", "IIP2"), ("lop", "İstenen LO sürücü (dBm)"), ("lkRF", "LO→RF izolasyon (dB)"), ("lkIF", "LO→IF izolasyon (dB)")],
}
PASSIVE_NOTE = {
    "semi": "⚠ Yarı iletkenli pasif (attenuator, switch, limiter): IIP3, IP1dB ve (varsa) IIP2 datasheet'ten girilmeli; bunlar toplamı ve ilk sıkışmayı belirleyebilir. IIP2 yazmıyorsa yüksek değer (70–80 dBm) bırakılır.",
    "loss": "ℹ Yarı iletkensiz pasif: datasheet'te IIP3 / IIP2 yoksa yüksek varsayılan değerler (IIP3 50–60, IIP2 70–80 dBm) kullanılır; toplam IIP3 ve IIP2'yi etkilemez.",
    "filter": "ℹ Yarı iletkensiz pasif: datasheet'te IIP3 / IIP2 yoksa yüksek varsayılan değerler (IIP3 50–60, IIP2 70–80 dBm) kullanılır; toplam IIP3 ve IIP2'yi etkilemez.",
    "manifold": "ℹ Yarı iletkensiz pasif: datasheet'te IIP3 / IIP2 yoksa yüksek varsayılan değerler (IIP3 50–60, IIP2 70–80 dBm) kullanılır; toplam IIP3 ve IIP2'yi etkilemez.",
    "cplout": "ℹ Yarı iletkensiz pasif: datasheet'te IIP3 / IIP2 yoksa yüksek varsayılan değerler (IIP3 50–60, IIP2 70–80 dBm) kullanılır; toplam IIP3 ve IIP2'yi etkilemez.",
}

# LO ayrı bir eleman: kendi ayarları (mikserin altındaki LO kutusuna tıklayınca açılır)
LOFIELDS = [("lo.pw", "LO gücü (dBm)"), ("lo.follow", "f_DR'ı izle (LO = f_DR ∓ IF)", "bool"),
            ("lo.side", "LO tarafı", "choice", ["low", "high"]),
            ("lo.val", "LO sabit frekans (GHz)"), ("lo.rangeAuto", "Aralık otomatik (bant ± IF)", "bool"),
            ("lo.min", "LO aralığı min (GHz)"), ("lo.max", "LO aralığı max (GHz)")]


def fmt(v, d=1):
    return "—" if v is None or (isinstance(v, float) and not math.isfinite(v)) else f"{v:.{d}f}"


def block_lines(D, b):
    """Kutu içi satırlar: bloğa özgü değerler + (varsa) bloğun kendi IIP3'ü (kendi girişine göre)."""
    pen = E.lo_pen(b) if b.type == "mixer" and b.en else 0
    b = E.mix_eff(b)  # LO sürücüsü yetersizse hesaba giren (cezalı) değerler gösterilir: kutu, şema ve tablo aynı
    out = _block_lines(D, b)
    if pen > 0 and out:
        out[0] += " ⚠LO"
    if b.type not in ("fft", "src") and b.get("iip3") is not None and len(out) < 4:
        out = out + [f"IIP3: {fmt(b.iip3)} dBm"]
    if b.type in E.PASS_P1 and b.get("p1") is not None and len(out) < 4:
        out = out + [f"IP1dB: {fmt(b.p1)} dBm"]
    return out


def _block_lines(D, b):
    t = b.type
    if t == "amp" and b.get("byp"):
        return ["BYPASS", f"IL: {fmt(-b.g)} dB · NF: {fmt(b.nf, 2)} dB", f"IP1dB: {fmt(b.p1)} dBm"]
    if t in ("amp", "mixer"):
        out = [f"G: {fmt(b.g)} dB", f"NF: {fmt(b.nf, 2)} dB", f"{'IP1dB' if b.get('p1ref', 'out') == 'in' else 'OP1dB'}: {fmt(b.p1)} dBm"]
        if t == "mixer":
            out[0] = f"Conv. gain: {fmt(b.g)} dB"
        return out
    if t == "manifold":
        rg = E.open_ranges(D, b)
        txt = ", ".join(f"{fmt(a)}–{fmt(c)}" for a, c in rg) + " GHz" if rg else "—"
        return [f"IL: {fmt(b.il)} dB", "Pass: " + txt, f"Reject: {fmt(b.rej, 0)} dB"]
    if t == "filter":
        return [f"IL: {fmt(b.il)} dB", f"Center {fmt((b.f1 + b.f2) / 2, 2)} · BW {fmt(b.f2 - b.f1, 2)} GHz",
                f"Reject: {fmt(b.rej, 0)} dB"]
    if t == "loss":
        return [f"IL: {fmt(b.il)} dB"]
    if t == "cplout":
        return [f"Out 1 loss: {fmt(E.cpl_loss(D, 1, b), 2)} dB", f"Out 2 loss: {fmt(E.cpl_loss(D, 2, b), 2)} dB"]
    if t == "det":
        return [f"Range: {fmt(b.dlo, 0)} … {fmt(b.dhi, 0)} dBm", "Log detector"]
    if t == "cmp":
        return [f"Trip: {fmt(b.thr)} dBm (LNA in)", f"Hysteresis: {fmt(b.hys)} dB",
                "Auto bypass: " + ("on" if b.get("auto") else "off")]
    if t == "limiter":
        return [f"IL: {fmt(b.il)} dB", f"Leakage: {fmt(b.leak, 0)} dBm"]
    if t == "dsa":
        bad = not 0 <= b.set <= b.rng
        return [f"Set: {fmt(E.dsa_set(b))} dB (0–{fmt(b.rng)})" + (" ⚠" if bad else ""), f"IL (0 dB): {fmt(b.il)} dB"]
    if t == "atten":
        return [f"Path: {'pad' if b.on else 'bypass'}", f"IL: {fmt(b.il)} / {fmt(b.il + b.att)} dB"]
    if t in ("adc", "drfm"):
        l = [f"{b.n} bit · {b.fs:g} GSPS", f"IP1dB (full scale): {b.pfs:g} dBm", f"Analog BW: {b.get('bw') or 0:g} GHz"]
        if t == "drfm":
            l.append(f"G: {b.gain:g} dB · DAC {b.dac:g}")
        return l
    if t == "fft":
        i = E.fft_info(D, b)
        return [f"FFT: {b.N} · {WINS[b.win][0]}", f"Bin: {i['bin']:.2f} MHz", f"Detection BW: {i['bw']:.2f} MHz"]
    if t == "src":
        return [f"Pout: {fmt(b.pout)} dBm", f"BW: {b.bn:g} MHz"]
    return []


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Receiver Cascade Tasarım Aracı")
        self.geometry(f"{int(self.winfo_screenwidth()*0.94)}x{int(self.winfo_screenheight()*0.88)}+10+10")
        try:
            self.state("zoomed")  # Windows: tam ekran (büyütülmüş pencere)
        except tk.TclError:
            pass
        self.D = Design()
        self.designs = [dict(name="Design 1", D=self.D)]  # üstteki sekmeler: her biri bağımsız bir tasarım
        self.cur = 0
        self.sel = None  # ('com'|'dr'|'jam', index)
        self.view = tk.StringVar(value="dr")
        self.A = {}
        self.loop = None
        self.jd = None
        self.vars = {}
        self.snap = None
        self._build()
        self.refresh_all()

    # ------------------------------------------------------------ iskelet
    def _build(self):
        m = tk.Menu(self)
        fm = tk.Menu(m, tearoff=0)
        fm.add_command(label="Aç…", command=self.load)
        fm.add_command(label="Kaydet…", command=self.save)
        fm.add_command(label="Save this design (yeni sekme)", command=self.save_design)
        fm.add_separator()
        fm.add_command(label="Varsayılana dön", command=self.reset)
        m.add_cascade(label="Dosya", menu=fm)
        im = tk.Menu(m, tearoff=0)
        im.add_command(label="İzolasyon / döngü ayarları…", command=self.iso_dialog)
        im.add_command(label="Mevcut izolasyon marjını kaydet (karşılaştırma)", command=self.snap_save)
        im.add_command(label="Kaydedilen karşılaştırmayı sil", command=self.snap_clear)
        m.add_cascade(label="İzolasyon", menu=im)
        self.config(menu=m)

        self.tabbar = ttk.Frame(self, padding=(4, 4, 4, 0))
        self.tabbar.pack(fill="x")
        self._draw_tabs()

        top = ttk.Frame(self, padding=4)
        top.pack(fill="x")
        self.pvars = {}
        for k, lbl in [("f0", "DR ayar frekansı (GHz)"),
                       ("B", "Tespit BW (MHz)"), ("snr", "Gerekli SNR (dB)")]:
            f = ttk.Frame(top)
            f.pack(side="left", padx=4)
            ttk.Label(f, text=lbl).pack(anchor="w")
            v = tk.StringVar()
            e = ttk.Entry(f, textvariable=v, width=10)
            e.pack()
            e.bind("<Return>", lambda ev: self.apply_top())
            e.bind("<FocusOut>", lambda ev: self.apply_top())
            self.pvars[k] = (v, e)
        f = ttk.Frame(top)
        f.pack(side="left", padx=6)
        ttk.Label(f, text="Frekans bandı").pack(anchor="w")
        self.band_cb = ttk.Combobox(f, values=BAND_NAMES, state="readonly", width=12)
        self.band_cb.pack()
        self.band_cb.bind("<<ComboboxSelected>>", lambda e: self.on_band())
        f = ttk.LabelFrame(top, text="Jammer kaynağı")
        f.pack(side="left", padx=8)
        self.jv = tk.StringVar(value="rep")
        for t, v in [("Repeater", "rep"), ("DRFM", "drfm"), ("Noise osc.", "no")]:
            ttk.Radiobutton(f, text=t, value=v, variable=self.jv, command=self.on_jsrc).pack(side="left", padx=3)
        f = ttk.LabelFrame(top, text="Tablo/grafik kolu")
        f.pack(side="left", padx=8)
        for t, v in [("DR", "dr"), ("Jammer", "jam")]:
            ttk.Radiobutton(f, text=t, value=v, variable=self.view, command=self.refresh_results).pack(side="left", padx=3)

        self.sigf = ttk.LabelFrame(self, text="Giriş sinyalleri (antenden önce; RX anten kazancı eklenerek zincire girer)", padding=3)
        self.sigf.pack(fill="x", padx=4)

        self.bar = ttk.Frame(self)
        self.bar.pack(side="bottom", fill="x")
        self.bar_btn = ttk.Button(self.bar, text="▼▼  Alt paneli gizle", command=self.toggle_bottom)
        self.bar_btn.pack(fill="x")
        paned = ttk.PanedWindow(self, orient="vertical")
        paned.pack(fill="both", expand=True)
        self.paned = paned
        mid = ttk.PanedWindow(paned, orient="horizontal")
        self.mid = mid
        paned.add(mid, weight=5)

        cf = ttk.Frame(mid)
        self.cv = tk.Canvas(cf, bg="white", height=560, highlightthickness=0)
        hs = ttk.Scrollbar(cf, orient="horizontal", command=self.cv.xview)
        self.cv.configure(xscrollcommand=hs.set)
        vs_ = ttk.Scrollbar(cf, orient="vertical", command=self.cv.yview)
        self.cv.configure(yscrollcommand=vs_.set)
        hs.pack(side="bottom", fill="x")
        vs_.pack(side="right", fill="y")
        self.cv.pack(side="left", fill="both", expand=True)
        mid.add(cf, weight=1)
        self._build_kv(cf)

        # Yan panel: içerik yüksekliği pencereyi aşarsa kaydırılabilir
        self.edit_lf = ttk.LabelFrame(mid, text="Blok ayarları", padding=6, width=420)
        self.edit_lf.pack_propagate(False)
        self._ecv = tk.Canvas(self.edit_lf, highlightthickness=0)
        esb = ttk.Scrollbar(self.edit_lf, orient="vertical", command=self._ecv.yview)
        self._ecv.configure(yscrollcommand=esb.set)
        esb.pack(side="right", fill="y")
        self._ecv.pack(side="left", fill="both", expand=True)
        self.edit = ttk.Frame(self._ecv)
        self._ecv_win = self._ecv.create_window((0, 0), window=self.edit, anchor="nw")
        self.edit.bind("<Configure>", lambda e: self._ecv.configure(scrollregion=self._ecv.bbox("all")))
        self._ecv.bind("<Configure>", lambda e: self._ecv.itemconfigure(self._ecv_win, width=e.width))
        self._ecv.bind("<Enter>", lambda e: self._ecv.bind_all("<MouseWheel>", lambda ev: self._ecv.yview_scroll(-1 * (ev.delta // 120), "units")))
        self._ecv.bind("<Leave>", lambda e: self._ecv.unbind_all("<MouseWheel>"))
        mid.add(self.edit_lf, weight=0)

        self.nb = ttk.Notebook(paned, height=230)
        paned.add(self.nb, weight=1)
        self.t_sum = tk.Text(self.nb, font=("Consolas", 10), wrap="none")
        self.nb.add(self.t_sum, text="Özet")
        self.tv_cas = self._tree(["Blok", "G (dB)", "ΣG", "ΣNF", "IIP3 in (ant. önce)", "IP1dB in (ant. önce)", "ΣIIP3", "ΣIIP2", "ΣIP1dB", "f (GHz)", "Giriş (dBm)", "Çıkış (dBm)", "P1dB marjı (dB)"])
        self.tv_prod = self._tree(["Ürün", "Frekans (GHz)", "Seviye (çıkış)", "Antenden önce ref. (dBm)", "MDS'e göre", "Bant içi"])
        self.nb.add(self.tv_cas.master, text="Blok döküm")
        self.nb.add(self.tv_prod.master, text="Ürünler")
        self.fig = Figure(figsize=(7, 3), dpi=90)
        self.fc = FigureCanvasTkAgg(self.fig, master=self.nb)
        self.nb.add(self.fc.get_tk_widget(), text="Giriş gücü taraması")
        self.fig2 = Figure(figsize=(7, 3), dpi=90)
        self.fc2 = FigureCanvasTkAgg(self.fig2, master=self.nb)
        self.nb.add(self.fc2.get_tk_widget(), text="Repeater döngüsü")
        self.t_adc = tk.Text(self.nb, font=("Consolas", 10), wrap="none")
        self.nb.add(self.t_adc, text="ADC / spur / LO")
        self.t_jam = tk.Text(self.nb, font=("Consolas", 10), wrap="none")
        self.nb.add(self.t_jam, text="Jammer ayrıntı")
        self.t_gs = tk.Text(self.nb, font=("Consolas", 10), wrap="none")
        self.nb.add(self.t_gs, text="Gain-step testi")

        # Varsayılan: yan panel kapalı (bloğa tıklayınca açılır), alt panel gizli
        self.mid.forget(self.edit_lf)
        self.toggle_bottom()

    def _build_kv(self, parent):
        """Sağ altta, şemanın üstünde duran 'Key values' tablosu (başlığa tıklayınca açılır/kapanır)."""
        self.kv = tk.Frame(parent, bg="#fffdf4", bd=1, relief="solid")
        self.kv_open = True
        self.kv_head = tk.Label(self.kv, text="Key values ▾", bg="#f3e6b8", font=("Segoe UI", 9, "bold"),
                                anchor="w", padx=6, cursor="hand2")
        self.kv_head.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.kv_head.bind("<Button-1>", lambda e: self._kv_toggle())
        self.kv_rows = []
        for i in range(7):
            a = tk.Label(self.kv, bg="#fffdf4", font=("Segoe UI", 9), anchor="w", padx=6)
            v = tk.Label(self.kv, bg="#fffdf4", font=("Consolas", 9, "bold"), anchor="e", padx=6)
            a.grid(row=i + 1, column=0, sticky="w")
            v.grid(row=i + 1, column=1, sticky="e")
            self.kv_rows.append((a, v))
        self.kv.place(relx=1.0, rely=1.0, x=-22, y=-22, anchor="se")

    def _kv_toggle(self):
        self.kv_open = not self.kv_open
        self.kv_head.configure(text="Key values ▾" if self.kv_open else "Key values ▸")
        for a, v in self.kv_rows:
            for w in (a, v):
                w.grid() if self.kv_open else w.grid_remove()

    def _kv_update(self, a):
        g = self.D.P["grx"]
        inf = float("inf")

        def lim(attr):
            c = [(getattr(r, attr), b.name) for b, r in zip(a.chain, a.cas.rows) if getattr(r, attr) != inf]
            if not c:
                return "—", "—"
            v, n = min(c)
            return n, f"{v - g:.2f} dBm"
        n1, v1 = lim("ip1r")
        n3, v3 = lim("iip3r")
        rows = [(f"P1dB limiter (in): {n1}", v1), (f"IIP3 limiter (in): {n3}", v3),
                ("MDS (antenden önce)", f"{a.MDS - g:.2f} dBm"),
                ("Total IIP3", f"{a.cas.IIP3 - g:.2f} dBm"), ("Total IIP2", f"{a.cas.IIP2 - g:.2f} dBm"),
                ("Total gain", f"{a.cas.G:.2f} dB"), ("Total NF", f"{a.cas.NF:.2f} dB")]
        for (la, lv), (t, v) in zip(self.kv_rows, rows):
            la.configure(text=t)
            lv.configure(text=v)

    def _tree(self, cols):
        fr = ttk.Frame(self.nb)
        tv = ttk.Treeview(fr, columns=cols, show="headings", height=8)
        for c in cols:
            tv.heading(c, text=c)
            tv.column(c, width=220 if c == cols[0] else 120, anchor="w")
        sb = ttk.Scrollbar(fr, command=tv.yview)
        tv.configure(yscrollcommand=sb.set)
        tv.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        return tv

    # ------------------------------------------------------------ tasarım sekmeleri
    def _draw_tabs(self):
        for w in self.tabbar.winfo_children():
            w.destroy()
        for i, d in enumerate(self.designs):
            act = i == self.cur
            fr = tk.Frame(self.tabbar, bg="#1d6fd8" if act else "#e3e8f0", padx=1, pady=1)
            fr.pack(side="left", padx=(0, 3))
            lb = tk.Label(fr, text=d["name"], bg=fr["bg"], fg="#fff" if act else "#223", padx=10, pady=3,
                          font=("Segoe UI", 10, "bold" if act else "normal"), cursor="hand2")
            lb.pack(side="left")
            lb.bind("<Button-1>", lambda e, i=i: self.switch_design(i))
            lb.bind("<Double-Button-1>", lambda e, i=i: self.rename_design(i))
            if len(self.designs) > 1:
                x = tk.Label(fr, text="✕", bg=fr["bg"], fg="#fff" if act else "#778", padx=4, cursor="hand2")
                x.pack(side="left")
                x.bind("<Button-1>", lambda e, i=i: self.close_design(i))
        ttk.Button(self.tabbar, text="＋ Save this design", command=self.save_design).pack(side="left", padx=6)
        ttk.Label(self.tabbar, text="(sekme adına çift tıkla: yeniden adlandır)", foreground="#889").pack(side="left")

    def switch_design(self, i):
        if i == self.cur:
            return
        self.apply_top()  # yazılmamış üst alan değerleri eski tasarıma işlensin
        self.cur = i
        self.D = self.designs[i]["D"]
        self.sel = None
        self._draw_tabs()
        self.refresh_all()

    def save_design(self):
        """Mevcut tasarımın o anki değerleriyle bağımsız bir kopyasını yeni sekmede açar."""
        self.apply_top()
        name = simpledialog.askstring("Save this design", "Design name:", parent=self,
                                      initialvalue=f"Design {len(self.designs) + 1}")
        if not name or not name.strip():
            return
        cp = Design.from_json(self.D.to_json())
        self.designs.append(dict(name=name.strip(), D=cp))
        self.cur = len(self.designs) - 1
        self.D = cp
        self.sel = None
        self._draw_tabs()
        self.refresh_all()

    def rename_design(self, i):
        name = simpledialog.askstring("Rename design", "Design name:", parent=self, initialvalue=self.designs[i]["name"])
        if name and name.strip():
            self.designs[i]["name"] = name.strip()
            self._draw_tabs()

    def close_design(self, i):
        if len(self.designs) < 2 or not messagebox.askyesno(
                "Close design", f"'{self.designs[i]['name']}' kapatılsın mı? Kaydedilmemiş değişiklikler kaybolur."):
            return
        del self.designs[i]
        self.cur = min(self.cur - (1 if i < self.cur else 0), len(self.designs) - 1)
        self.D = self.designs[self.cur]["D"]
        self.sel = None
        self._draw_tabs()
        self.refresh_all()

    # ------------------------------------------------------------ üst parametreler
    def sync_top(self):
        P = self.D.P
        for k, (v, e) in self.pvars.items():
            v.set(f"{P[k]:g}")
        self.pvars["B"][1].configure(state="disabled" if self.D.fft_block() else "normal")
        self.band_cb.current(self.D.band)
        self.jv.set(P["jsrc"])

    def apply_top(self):
        P = self.D.P
        ch = False
        for k, (v, e) in self.pvars.items():
            try:
                x = float(v.get().replace(",", "."))
            except ValueError:
                continue
            if k == "B" and self.D.fft_block():
                continue
            if abs(P[k] - x) > 1e-12:
                P[k] = x
                ch = True
        if ch:
            self.refresh_all()

    def on_band(self):
        self.D.set_band(self.band_cb.current())
        self.sel = None
        self.refresh_all()

    def on_jsrc(self):
        self.D.set_jam_source(self.jv.get())
        self.sel = None
        self.refresh_all()

    # ------------------------------------------------------------ sinyaller
    def build_sigs(self):
        for w in self.sigf.winfo_children():
            w.destroy()
        D = self.D
        ga = D.P["grx"]
        for i, s in enumerate(D.sigs):
            fr = ttk.Frame(self.sigf)
            fr.pack(fill="x", pady=1)
            link = s.get("mode") == "link"
            en = tk.BooleanVar(value=s["en"])
            fv = tk.StringVar(value=f"{s['f']:g}")
            pv = tk.StringVar(value=f"{s['p']:g}")
            ev = tk.StringVar(value=f"{s.get('erp', 60.0):g}")
            dv = tk.StringVar(value=f"{s.get('dist', 10.0):g}")
            lv = tk.StringVar(value=f"{s.get('loss', 0.0):g}")
            mode = ttk.Combobox(fr, values=["Seviye (dBm)", "Link (ERP + mesafe)"], state="readonly", width=18)
            mode.current(1 if link else 0)

            def cb(ev_=None, i=i, en=en, fv=fv, pv=pv, ev=ev, dv=dv, lv=lv, mode=mode):
                try:
                    D.sigs[i].update(en=en.get(), f=float(fv.get()), mode="link" if mode.current() == 1 else "level",
                                     p=float(pv.get()), erp=float(ev.get()), dist=float(dv.get()), loss=float(lv.get()))
                except ValueError:
                    return
                self.refresh_all()

            ttk.Checkbutton(fr, text=f"S{s['id']}", variable=en, command=cb).pack(side="left")
            def ent(var, unit, w=7):
                e_ = ttk.Entry(fr, textvariable=var, width=w)
                e_.pack(side="left")
                e_.bind("<Return>", cb)
                e_.bind("<FocusOut>", cb)
                ttk.Label(fr, text=unit).pack(side="left", padx=(1, 6))
            ent(fv, "GHz")
            mode.pack(side="left", padx=4)
            mode.bind("<<ComboboxSelected>>", cb)
            if link:
                ent(ev, "dBm ERP")
                ent(dv, "km")
                ent(lv, "dB ek kayıp", 5)
                li = E.link_info(s) if s["f"] > 0 else None
                if li:
                    ttk.Label(fr, foreground="#1d4e89",
                              text=f"EIRP {li.eirp:.1f} dBm − yol kaybı {li.fspl:.1f} dB → antene ulaşan {li.prx:.1f} dBm "
                                   f"(RX anten sonrası {li.prx + ga:.1f})").pack(side="left", padx=6)
            else:
                ent(pv, "dBm (antenden önce)", 7)
            ttk.Button(fr, text="✕", width=2, command=lambda i=i: self.del_sig(i)).pack(side="left", padx=4)
        ttk.Button(self.sigf, text="+ Sinyal ekle", command=self.add_sig).pack(anchor="w", pady=2)

    def add_sig(self):
        D = self.D
        nid = max([s["id"] for s in D.sigs] + [0]) + 1
        D.sigs.append(dict(id=nid, f=round(D.P["f0"] + 0.5, 1), p=-70.0, en=True, mode="level", erp=60.0, dist=10.0,
                           loss=0.0))
        self.refresh_all()

    def del_sig(self, i):
        if len(self.D.sigs) > 1:
            del self.D.sigs[i]
            self.refresh_all()

    # ------------------------------------------------------------ hesap + çizim
    def refresh_all(self):
        D = self.D
        D.sync_b()
        self.sync_top()
        self.build_sigs()
        self.A = {v: E.analyse(D, v) for v in ("dr", "jam")}
        self.loop = E.loop_analysis(D)
        self.jd = E.jam_extra(D, self.loop)
        self.draw()
        self.build_editor()
        self.refresh_results()

    # ------------------------------------------------------------ blok şema
    def _fit(self, text, font, maxw):
        if font.measure(text) <= maxw:
            return text
        while text and font.measure(text + "…") > maxw:
            text = text[:-1]
        return text + "…"

    def _rrect(self, x1, y1, x2, y2, r=12, **kw):
        pts = [x1 + r, y1, x1 + r, y1, x2 - r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y1 + r, x2, y2 - r, x2, y2 - r,
               x2, y2, x2 - r, y2, x2 - r, y2, x1 + r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y2 - r, x1, y1 + r,
               x1, y1 + r, x1, y1]
        return self.cv.create_polygon(pts, smooth=True, **kw)

    def _box(self, b, x, y, A, ci, idx, tg, totals=True, lines=None):
        cv, D = self.cv, self.D
        selected = self.sel == idx
        fill = FILL.get(b.type, "#eee") if b.en else "#f4f4f4"
        self._rrect(x, y, x + BW, y + BH, fill=fill, outline="#1d6fd8" if selected else "#c3c9d6",
                    width=3 if selected else 1, tags=tg)
        wmax = BW - 16
        if b.type == "atten":
            self._bypass_icon(x + BW - 60, y + 7, bool(b.get("on")), tg)
            wmax = BW - 16 - 54
        shown = b
        if b.type == "amp" and b.get("bypath"):  # LNA: bypass yolu (komparatör seçmiş olabilir → analizdeki durum)
            shown = A.chain[ci] if ci is not None and ci < len(A.chain) else b
            self._lna_icon(x + BW - 60, y + 7, bool(shown.get("byp")), tg)
            wmax = BW - 16 - 54
        cv.create_text(x + 8, y + 11, anchor="w", text=self._fit(b.name, self.f_bold, wmax), font=self.f_bold, tags=tg)
        cv.create_text(x + 8, y + 27, anchor="w", fill="#667", font=self.f_small, tags=tg,
                       text=self._fit(TYPELABEL.get(b.type, b.type) + ("" if b.en else " (off)"), self.f_small, wmax))
        for j, ln in enumerate((lines or block_lines(D, shown))[:4]):
            cv.create_text(x + 8, y + 46 + j * 15, anchor="w", text=self._fit(ln, self.f_small, BW - 16),
                           font=self.f_small, tags=tg)
        if ci is not None and b.get("probe"):
            self._probe_box(b, x, y, A, ci, tg)
        if totals and ci is not None:
            r = A.cas.rows[ci]
            ga = self.D.P["grx"]
            for j, s in enumerate((f"ΣG: {fmt(r.Gc)} dB", f"ΣNF: {fmt(r.NFc, 2)} dB",
                                   f"ΣIIP3: {fmt(r.I3c - ga)} dBm", f"ΣIIP2: {fmt(r.I2c - ga)} dBm",
                                   f"IIP3 (in): {fmt(r.iip3r - ga)} dBm", f"IP1dB (in): {fmt(r.ip1r - ga)} dBm")):
                cv.create_text(x + 2, y + BH + 12 + 14 * j, anchor="w", font=self.f_small, fill="#556", text=s)
        cv.tag_bind(tg, "<Button-1>", lambda e, idx=idx: self.select(idx))

    def _bypass_icon(self, x, y, pad, tg):
        """İki anahtarlı (SPDT) bypass + pad yolu; aktif yol kalın ve mavi."""
        cv = self.cv
        on, off, w = "#1d6fd8", "#b4bac6", 2
        xl, xr, yt, yb = x + 6, x + 46, y + 4, y + 22
        cv.create_line(xl, yt, xr, yt, fill=off if pad else on, width=1 if pad else 3, tags=tg)  # bypass
        cv.create_line(xl, yb, x + 17, yb, fill=on if pad else off, width=3 if pad else 1, tags=tg)
        cv.create_rectangle(x + 17, yb - 4, x + 35, yb + 4, outline=on if pad else off, fill="#fff", tags=tg)  # pad
        cv.create_line(x + 35, yb, xr, yb, fill=on if pad else off, width=3 if pad else 1, tags=tg)
        for xx in (xl, xr):
            cv.create_line(xx, yt, xx, yb, fill="#dde1ea", tags=tg)
            cv.create_oval(xx - 3, (yb if pad else yt) - 3, xx + 3, (yb if pad else yt) + 3, fill=on, outline="", tags=tg)

    def _lna_icon(self, x, y, byp, tg):
        """İki SPDT'li LNA / bypass yolu; aktif yol kalın ve mavi."""
        cv = self.cv
        on, off = "#1d6fd8", "#b4bac6"
        xl, xr, yt, yb = x + 6, x + 46, y + 4, y + 22
        cv.create_line(xl, yt, xr, yt, fill=on if byp else off, width=3 if byp else 1, tags=tg)  # bypass
        cv.create_line(xl, yb, x + 16, yb, fill=off if byp else on, width=1 if byp else 3, tags=tg)
        cv.create_polygon(x + 16, yb - 6, x + 16, yb + 6, x + 34, yb, outline=off if byp else on, fill="#fff", tags=tg)
        cv.create_line(x + 34, yb, xr, yb, fill=off if byp else on, width=1 if byp else 3, tags=tg)
        for xx in (xl, xr):
            cv.create_line(xx, yt, xx, yb, fill="#dde1ea", tags=tg)
            cv.create_oval(xx - 3, (yt if byp else yb) - 3, xx + 3, (yt if byp else yb) + 3, fill=on, outline="", tags=tg)

    def _draw_side(self, A, x_br, base, y):
        """Kuplörün 2. çıkışından yukarı ayrılan yan kol: dedektör → komparatör → LNA'nın iki SPDT'si."""
        cv, D, d = self.cv, self.D, A.det
        ys = y - BH - 40
        xt = x_br + (d.ti - base) * (BW + GAP)
        xl = x_br + (d.li - base) * (BW + GAP)
        det, cmp_ = D.side
        self._box(det, xt, ys, A, None, ("side", 0), "b_det", totals=False)
        self._box(cmp_, xl, ys, A, None, ("side", 1), "b_cmp", totals=False)
        xc = xt + BW / 2
        cv.create_line(xc, y, xc, ys + BH, arrow="last", fill="#556", width=2)
        cv.create_text(xc + 6, y - 20, anchor="w", text=fmt(d.det), font=self.f_small, fill="#334")
        self._arrow([xt + BW, ys + BH / 2, xl, ys + BH / 2], fmt(d.det), (xt + BW + xl) / 2, ys + BH / 2 - 10)
        col = "#c0392b" if d.trip else "#2a7f4f"
        xk = xl + BW / 2
        cv.create_line(xk, ys + BH, xk, y, arrow="last", fill=col, width=2, dash=(5, 3))
        cv.create_text(xk + 6, y - 20, anchor="w", font=self.f_small, fill=col,
                       text=f"→ 2×SPDT: {'BYPASS' if d.byp else 'LNA'}")

    def _probe_box(self, b, x, y, A, ci, tg):
        """Ölçücü: bloğun çıkış hattına paralel bağlı, aşağı sarkan okuma kutusu (zincire etkisi yok).
        Satırlara tıklayınca gösterilen değerler açılıp kapanır, ✕ ölçücüyü siler."""
        cv = self.cv
        p = b.probe
        v = E.probe_at(self.D, A, ci)
        items = (("sig", "Signal", f"{fmt(v.sig, 2)} dBm"), ("noise", "Noise", f"{fmt(v.noise, 2)} dBm"),
                 ("snr", "SNR", f"{fmt(v.snr, 2)} dB"))
        xc, ym = x + BW + GAP / 2, y + BH / 2
        top = y + BH + 96
        cv.create_line(xc, ym, xc, top, fill="#b07a1a", width=2, dash=(4, 3), tags=tg)
        cv.create_oval(xc - 4, ym - 4, xc + 4, ym + 4, fill="#b07a1a", outline="", tags=tg)
        self._rrect(xc - 76, top, xc + 76, top + 22 + 15 * len(items) + 4, r=8, fill="#fff6dd", outline="#b07a1a", tags=tg)
        cv.create_text(xc - 70, top + 10, anchor="w", text="Sink", font=self.f_bold, fill="#8a5d0f", tags=tg)
        rm = f"{tg}_prx"
        cv.create_text(xc + 66, top + 10, text="✕", font=self.f_bold, fill="#a33", tags=rm)
        cv.tag_bind(rm, "<Button-1>", lambda e, b=b: self._probe_remove(b))
        for j, (k, name, val) in enumerate(items):
            on = bool(p.get(k))
            t = f"{tg}_pr_{k}"
            cv.create_text(xc - 70, top + 27 + 15 * j, anchor="w", font=self.f_small, tags=t,
                           fill="#000" if on else "#999", text=("☑ " if on else "☐ ") + f"{name}: {val}" if on else f"☐ {name}")
            cv.tag_bind(t, "<Button-1>", lambda e, b=b, k=k: self._probe_toggle(b, k))

    def _probe_toggle(self, b, k):
        b.probe[k] = not b.probe.get(k)
        self.draw()

    def _probe_remove(self, b):
        b.pop("probe", None)
        self.refresh_all()

    def _arrow(self, pts, label=None, lx=None, ly=None):
        self.cv.create_line(*pts, arrow="last", fill="#556", width=2)
        if label is not None:
            self.cv.create_text(lx, ly, text=label, font=self.f_small, fill="#334")

    def draw(self):
        cv, D = self.cv, self.D
        cv.delete("all")
        self.f_bold = tkfont.Font(family="Segoe UI", size=-13, weight="bold")
        self.f_small = tkfont.Font(family="Segoe UI", size=-11)
        ncom = len(D.common)
        no = D.P["jsrc"] == "no"
        Ad, Aj = self.A["dr"], self.A["jam"]
        global ROW_DR, ROW_JAM
        ROW_DR, ROW_JAM = (34 + BH + 40, 370 + BH + 40) if Ad.det else (34, 370)  # üstte yan kol için yer
        has_cpl = bool(D.dr) and D.dr[0].type == "cplout"
        ymid = (ROW_DR + ROW_JAM) / 2
        mid_dr, mid_jam, mid_c = ROW_DR + BH / 2, ROW_JAM + BH / 2, ymid + BH / 2
        # --- ortak zincir (tek sefer) + tek kuplör
        x = X0
        self._ant(30, mid_c, "RX ANT", "grx")
        cv.create_line(46, mid_c, x, mid_c, arrow="last", fill="#556", width=2)
        cv.create_text((46 + X0) / 2, mid_c - 10, text=fmt(Ad.t0.pin[0]), font=self.f_small, fill="#334")
        cv.create_text(X0, ymid - 12, anchor="w", text="Ortak giriş", font=self.f_bold, fill="#1d4e89")
        for i, b in enumerate(D.common):
            if i > 0:
                self._arrow([x - GAP, mid_c, x, mid_c], fmt(Ad.t0.pin[i]), x - GAP / 2, mid_c - 10)
            self._box(b, x, ymid, Ad, i, ("com", i), f"bc_{i}")
            if b.type == "mixer":
                self._lo_box(b, x, ymid, "dr", ("com", i))
            x += BW + GAP
        k0 = ncom
        if has_cpl:
            if ncom:
                self._arrow([x - GAP, mid_c, x, mid_c], fmt(Ad.t0.pin[ncom]), x - GAP / 2, mid_c - 10)
            self._box(D.dr[0], x, ymid, Ad, ncom, ("dr", 0), "b_cpl", totals=False)
            x += BW
            xr = x
            x += GAP
            k0 = ncom + 1
        else:
            xr = x - GAP
        lv_d = Ad.t0.pin[k0] if len(Ad.t0.pin) > k0 else float("nan")
        lv_j = Aj.t0.pin[k0] if len(Aj.t0.pin) > k0 else float("nan")
        x_br = x
        cv.create_text(x_br, ROW_DR - 14, anchor="w", text="DR kolu", font=self.f_bold, fill="#1d4e89")
        cv.create_text(x_br if not no else X0, ROW_JAM - 14, anchor="w", text="Jammer kolu", font=self.f_bold, fill="#1d4e89")
        yo = 14 if has_cpl else 0
        cv.create_line(xr, mid_c - yo, xr + GAP / 2, mid_c - yo, xr + GAP / 2, mid_dr, x_br, mid_dr, arrow="last",
                       fill="#556", width=2)
        cv.create_text(x_br - GAP / 2 + 6, mid_dr - 10, text=fmt(lv_d), font=self.f_small, fill="#334")
        if not no:
            cv.create_line(xr, mid_c + yo, xr + GAP / 2, mid_c + yo, xr + GAP / 2, mid_jam, x_br, mid_jam, arrow="last",
                           fill="#556", width=2)
            cv.create_text(x_br - GAP / 2 + 6, mid_jam - 10, text=fmt(lv_j), font=self.f_small, fill="#334")
        # --- kollar
        dr_blocks = D.dr[1:] if has_cpl else D.dr
        d_off = (1 if has_cpl else 0)
        jm_blocks = D.jam[1:] if (D.jam and D.jam[0].type == "cplout") else D.jam
        j_off = (1 if (D.jam and D.jam[0].type == "cplout") else 0)
        end_d = self._branch(dr_blocks, "dr", ncom + d_off, d_off, Ad, x_br, ROW_DR)
        if Ad.det:
            self._draw_side(Ad, x_br, ncom + d_off, ROW_DR)
        if no:
            end_j = self._branch(D.jam, "jam", 0, 0, Aj, X0, ROW_JAM, first_arrow=True)
        else:
            end_j = self._branch(jm_blocks, "jam", ncom + j_off, j_off, Aj, x_br, ROW_JAM)
        # --- çıkış kutuları
        self._end_box("dr", end_d, mid_dr, Ad)
        self._end_box("jam", end_j, mid_jam, Aj)
        # --- TX anteni ve izolasyon
        xt = end_j[0] + 190 + 40
        self._ant(xt, mid_jam, "TX ANT", "gtx", right=True)
        cv.create_line(end_j[0] + 190, mid_jam, xt - 12, mid_jam, fill="#667", width=2)
        I = D.iso
        if not no:
            drfm = self.jd and D.P["jsrc"] == "drfm"
            act = self.jd.mn if drfm else self.loop.act.mn
            fm = self.jd.fm if drfm else self.loop.act.fm
            col = "#2a7f4f" if act >= I["req"] else "#c0392b"
            yb = ROW_JAM + BH + 125
            cv.create_line(xt, mid_jam + 20, xt, yb, 30, yb, 30, mid_c + 22, dash=(6, 4), fill=col, width=2, arrow="last",
                           tags="iso")
            tag = "S/J marjı" if drfm else "en kötü marj"
            cv.create_text(40, yb - 12, anchor="w", fill=col, font=self.f_bold, tags="iso",
                           text=f"Antenler arası izolasyon {ANT[I['tx']]} → {ANT[I['rx']]} = {I['m'][I['tx']][I['rx']]:g} dB "
                                f"(tıkla: değiştir) · {tag}: {act:.1f} dB @ {fm:.2f} GHz")
            cv.tag_bind("iso", "<Button-1>", lambda e: self.edit_iso())
        cv.configure(scrollregion=(0, 0, max(xt, end_d[0] + GAP + 140) + 60, ROW_JAM + BH + 185))

    def _branch(self, blocks, view, ci0, lst0, A, x, y, first_arrow=False):
        """Bir kolun bloklarını çizer; (son blok sağ kenarı, son seviye) döndürür."""
        cv = self.cv
        mid = y + BH / 2
        end_x = x - GAP
        if first_arrow and blocks:
            cv.create_line(46, mid, x, mid, arrow="last", fill="#556", width=2)
        for k, b in enumerate(blocks):
            ci = ci0 + k
            if k > 0:
                self._arrow([x - GAP, mid, x, mid], fmt(A.t0.pin[ci]), x - GAP / 2, mid - 10)
            self._box(b, x, y, A, ci, (view, lst0 + k), f"b_{view}_{k}")
            if b.type == "mixer":
                self._lo_box(b, x, y, view, (view, lst0 + k))
            end_x = x + BW
            x += BW + GAP
        return end_x, mid

    def _end_box(self, view, end, mid, A):
        cv, D = self.cv, self.D
        x0 = end[0]
        cv.create_line(x0, mid, x0 + GAP, mid, arrow="last", fill="#556", width=2)
        cv.create_text(x0 + GAP / 2, mid - 10, text=fmt(A.t0.end), font=self.f_small, fill="#334")
        x = x0 + GAP
        if view == "dr":
            mo = A.MDS + A.cas.G
            self._rrect(x, mid - 32, x + 140, mid + 32, fill="#eaf0fa", outline="#c3c9d6")
            cv.create_text(x + 70, mid - 19, text="MDS · antenden önce", font=self.f_small, fill="#556")
            cv.create_text(x + 70, mid - 2, text=f"{A.MDS - D.P['grx']:.1f} dBm", font=self.f_bold)
            cv.create_text(x + 70, mid + 17, text=f"çıkışta: {mo:.1f} dBm", font=self.f_small, fill="#556")
        else:
            t = E.tx_output(D, A, self.jd)
            self._rrect(x, mid - 32, x + 140, mid + 32, fill="#eaf0fa", outline="#c3c9d6")
            cv.create_text(x + 70, mid - 17, text=f"Pout: {fmt(t.pout)} dBm", font=self.f_bold)
            cv.create_text(x + 70, mid - 1, text=f"EIRP: {fmt(t.eirp)} dBm", font=self.f_small, fill="#556")
            cv.create_text(x + 70, mid + 14, text=f"maks EIRP: {fmt(t.eirp_max)}", font=self.f_small, fill="#556")

    def _ant(self, x, y, label, key, right=False):
        cv = self.cv
        pts = [x - 12, y - 16, x + 12, y, x - 12, y + 16] if right else [x + 12, y - 16, x - 12, y, x + 12, y + 16]
        tg = "ant_" + key
        cv.create_polygon(pts, fill="#eceff4", outline="#667", tags=tg)
        # RX etiketi: iki satır, antenin üstünde ve solda ("Ortak giriş" yazısı ve sinyal çizgisiyle çakışmasın)
        if right:
            cv.create_text(x - 40, y - 36, anchor="w", font=self.f_small, tags=tg, justify="left",
                           text=f"{label}\n{self.D.P[key]:g} dBi")
        else:
            cv.create_text(2, y - 36, anchor="w", font=self.f_small, tags=tg, justify="left",
                           text=f"{label}\n{self.D.P[key]:g} dBi")
        cv.tag_bind(tg, "<Button-1>", lambda e, k=key: self.edit_ant(k))

    def edit_ant(self, k):
        v = simpledialog.askfloat("Anten kazancı", f"{k[1:].upper()} anten kazancı (dBi):", initialvalue=self.D.P[k],
                                  parent=self)
        if v is not None:
            self.D.P[k] = v
            self.refresh_all()

    def edit_iso(self):
        self.iso_dialog()

    def iso_dialog(self):
        D, I = self.D, self.D.iso
        win = tk.Toplevel(self)
        win.title("İzolasyon ve döngü ayarları")
        win.transient(self)
        vs = {}

        def entry(parent, key, val, w=7):
            v = tk.StringVar(value=f"{val:g}")
            ttk.Entry(parent, textvariable=v, width=w).pack(side="left")
            vs[key] = v

        ttk.Label(win, text="Satır: TX anteni, sütun: RX anteni. Değer = o TX çıkışından o RX girişine izolasyon (dB).",
                  wraplength=520).grid(row=0, column=0, columnspan=2, sticky="w", padx=8, pady=4)
        mt = ttk.Frame(win)
        mt.grid(row=1, column=0, columnspan=2, padx=8)
        ttk.Label(mt, text="TX \\ RX").grid(row=0, column=0)
        for j, a in enumerate(ANT):
            ttk.Label(mt, text=a).grid(row=0, column=j + 1, padx=4)
        for i, a in enumerate(ANT):
            ttk.Label(mt, text=a).grid(row=i + 1, column=0, sticky="w")
            for j in range(3):
                v = tk.StringVar(value=f"{I['m'][i][j]:g}")
                ttk.Entry(mt, textvariable=v, width=7).grid(row=i + 1, column=j + 1, padx=4, pady=1)
                vs[("m", i, j)] = v
        ttk.Label(win, text="Banda göre izolasyon sapması (dB). Platform yansımaları bazı bantlarda izolasyonu düşürür.",
                  wraplength=520).grid(row=2, column=0, columnspan=2, sticky="w", padx=8, pady=(10, 2))
        of = ttk.Frame(win)
        of.grid(row=3, column=0, columnspan=2, padx=8, sticky="w")
        for i, a in enumerate(D.arms):
            c = ttk.Frame(of)
            c.grid(row=i // 6, column=i % 6, padx=4, pady=2)
            ttk.Label(c, text=f"{a[0]:g}–{a[1]:g} GHz").pack()
            e = ttk.Frame(c)
            e.pack()
            v = tk.StringVar(value=f"{I['off'][i]:g}")
            ttk.Entry(e, textvariable=v, width=6).pack()
            vs[("off", i)] = v
        ttk.Separator(win).grid(row=4, column=0, columnspan=2, sticky="ew", pady=6)
        gf = ttk.Frame(win)
        gf.grid(row=5, column=0, columnspan=2, padx=8, sticky="w")
        ttk.Label(gf, text="Aktif kanal: RX anteni").grid(row=0, column=0, sticky="w")
        rxv = ttk.Combobox(gf, values=ANT, state="readonly", width=12)
        rxv.current(I["rx"])
        rxv.grid(row=0, column=1, padx=6)
        ttk.Label(gf, text="Aktif kanal: TX anteni").grid(row=1, column=0, sticky="w")
        txv = ttk.Combobox(gf, values=ANT, state="readonly", width=12)
        txv.current(I["tx"])
        txv.grid(row=1, column=1, padx=6)
        rows = [("drift", "Sıcaklıkla kazanç artışı (dB)"), ("ripple", "Kazanç dalgalanması (dB)"),
                ("req", "İstenen marj (dB): repeater kararlılığı / DRFM S/J"),
                ("pr", "Radar sinyali, jammer RX girişinde (dBm) [DRFM]"),
                ("gate", "Zaman paylaşımı ek bastırma (dB) [DRFM]")]
        for k, (key, lbl) in enumerate(rows):
            ttk.Label(gf, text=lbl).grid(row=k + 2, column=0, sticky="w")
            v = tk.StringVar(value=f"{I[key]:g}")
            ttk.Entry(gf, textvariable=v, width=8).grid(row=k + 2, column=1, padx=6, pady=1)
            vs[key] = v
        calib = tk.BooleanVar(value=False)
        ttk.Checkbutton(win, text="Uygularken repeater kazancını izolasyon − istenen marj'a göre yeniden ayarla",
                        variable=calib).grid(row=6, column=0, columnspan=2, sticky="w", padx=8, pady=6)

        def apply():
            try:
                for k, v in vs.items():
                    x = float(v.get().replace(",", "."))
                    if k[0] == "m":
                        I["m"][k[1]][k[2]] = x
                    elif k[0] == "off":
                        I["off"][k[1]] = x
                    else:
                        I[k] = x
            except ValueError:
                messagebox.showerror("Hata", "Geçersiz sayı", parent=win)
                return
            I["rx"], I["tx"] = rxv.current(), txv.current()
            if calib.get():
                D.calib_rep()
            win.destroy()
            self.refresh_all()

        bf = ttk.Frame(win)
        bf.grid(row=7, column=0, columnspan=2, pady=8)
        ttk.Button(bf, text="Uygula", command=apply).pack(side="left", padx=6)
        ttk.Button(bf, text="Vazgeç", command=win.destroy).pack(side="left")

    def snap_save(self):
        I, L = self.D.iso, self.loop
        self.snap = [I["m"][I["tx"]][I["rx"]] + p.off - p.Gw for p in L.pts]
        self._plot_loop()

    def snap_clear(self):
        self.snap = None
        self._plot_loop()

    def _lo_box(self, b, x, y, view, idx):
        D, cv = self.D, self.cv
        R = E.lo_range(D, b)
        L = b["lo"]
        ly = y + BH + 94 if view == "dr" else y - 120
        sel = self.sel == idx + ("lo",)
        tg = f"lo_{idx[0]}_{idx[1]}"
        self._rrect(x + 4, ly, x + BW - 4, ly + 54, r=8, fill="#fff6e5", outline="#1d6fd8" if sel else "#e1b86a",
                    width=3 if sel else 1, tags=tg)
        wmax = BW - 20
        lines = [(f"LO: {R.cur:.2f} GHz ({L['side']})", self.f_bold, "#000"),
                 (f"IF: {R.ifa:.2f} GHz · P: {L['pw']:g} dBm", self.f_small, "#000"),
                 (f"aralık {R.lo:.2f}–{R.hi:.2f}" + ("" if R.ok else "  ⚠"), self.f_small, "#c0392b" if not R.ok else "#556")]
        for j, (t, f, c) in enumerate(lines):
            cv.create_text(x + BW / 2, ly + 11 + j * 16, text=self._fit(t, f, wmax), font=f, fill=c, tags=tg)
        cv.tag_bind(tg, "<Button-1>", lambda e, i=idx: self.select(i + ("lo",)))
        ax = x + BW - 22
        if view == "dr":
            cv.create_line(ax, ly, ax, y + BH, arrow="last", fill="#b88a2a", width=2)
        else:
            cv.create_line(ax, ly + 54, ax, y, arrow="last", fill="#b88a2a", width=2)

    # ------------------------------------------------------------ seçim ve editör
    def block_of(self, sel):
        if sel is None:
            return None
        kind, i = sel[:2]
        lst = {"com": self.D.common, "dr": self.D.dr, "jam": self.D.jam, "side": self.D.side}[kind]
        return lst[i] if 0 <= i < len(lst) else None

    def toggle_bottom(self):
        if str(self.nb) in self.paned.panes():
            self.paned.forget(self.nb)
            self.bar_btn.configure(text="▲▲  Alt paneli göster")
        else:
            self.paned.add(self.nb, weight=1)
            self.bar_btn.configure(text="▼▼  Alt paneli gizle")

    def close_side(self):
        self.sel = None
        if str(self.edit_lf) in self.mid.panes():
            self.mid.forget(self.edit_lf)
        self.draw()

    def select(self, sel):
        if str(self.edit_lf) not in self.mid.panes():
            self.mid.add(self.edit_lf, weight=0)
        self.sel = sel
        self.draw()
        self.build_editor()
        self.refresh_results()

    def build_editor(self):
        for w in self.edit.winfo_children():
            w.destroy()
        self.vars = {}
        D = self.D
        hd = ttk.Frame(self.edit)
        hd.pack(fill="x")
        ttk.Button(hd, text="Kapat ✕", command=self.close_side).pack(side="right")
        b = self.block_of(self.sel)
        if b is None:
            ttk.Label(self.edit, text="Bir bloğa tıkla.").pack(anchor="w")
            self._cpl_form()
            self._insert_bar()
            return
        if len(self.sel) == 3:
            ttk.Label(self.edit, text=f"LO — {b.name}", font=("Segoe UI", 11, "bold")).pack(anchor="w")
            ttk.Label(self.edit, text="Mikserden bağımsız eleman: kendi girişleri.", foreground="#667").pack(anchor="w")
            for spec in LOFIELDS:
                self._field(spec[0], spec[1], spec[2] if len(spec) > 2 else "num", b, spec[3] if len(spec) > 3 else None)
            ttk.Button(self.edit, text="Uygula (Enter)", command=self.apply_block).pack(anchor="w", pady=6)
            info = tk.Text(self.edit, height=10, wrap="word", font=("Segoe UI", 9))
            info.pack(fill="both", expand=True, pady=4)
            info.insert("1.0", self.lo_info(b))
            info.configure(state="disabled")
            return
        ttk.Label(self.edit, text=b.name, font=("Segoe UI", 11, "bold")).pack(anchor="w")
        self._field("name", "Ad", "str", b, None)
        self._field("en", "Devrede", "bool", b, None)
        for spec in FIELDS.get(b.type, []):
            if spec[0] in ("byp", "bl", "biip3", "biip2", "bp1") and not b.get("bypath"):
                continue  # bypass yolu yalnızca bypath'li amplifikatörde (LNA)
            self._field(spec[0], spec[1], spec[2] if len(spec) > 2 else "num", b, spec[3] if len(spec) > 3 else None)
        if b.type in E.PASS_P1 and b.get("p1") is not None:
            self._field("p1", "IP1dB (dBm, girişte)", "num", b, None)
        note = PASSIVE_NOTE.get("semi" if (b.type in E.PASS_P1 and b.get("p1") is not None)
                                else b.type if b.type in ("loss", "filter", "manifold", "cplout") else "")
        if note:
            ttk.Label(self.edit, text=note, wraplength=380, foreground="#8a5a00").pack(anchor="w", pady=2)
        if b.type == "cplout":
            self._cpl_form(b)
        if b.type == "manifold" and not b.auto:
            ttk.Label(self.edit, text="Açık kollar:").pack(anchor="w")
            fr = ttk.Frame(self.edit)
            fr.pack(anchor="w")
            for i, a in enumerate(D.arms_of(b)):
                v = tk.BooleanVar(value=bool(b.arms[i]))
                self.vars[("arm", i)] = v
                ttk.Checkbutton(fr, text=f"{a[0]:g}", variable=v).grid(row=i // 6, column=i % 6)
        ttk.Button(self.edit, text="Uygula (Enter)", command=self.apply_block).pack(anchor="w", pady=6)
        self._insert_bar()
        info = tk.Text(self.edit, height=9, wrap="word", font=("Segoe UI", 9))
        info.pack(fill="both", expand=True, pady=4)
        info.insert("1.0", self.block_info(b))
        info.configure(state="disabled")
        self._ecv.yview_moveto(0)

    def _field(self, key, lbl, kind, b, opts):
        fr = ttk.Frame(self.edit)
        fr.pack(fill="x", pady=1)
        cur = self._get(b, key)
        if kind == "bool":
            v = tk.BooleanVar(value=bool(cur))
            ttk.Checkbutton(fr, text=lbl, variable=v).pack(anchor="w")
        else:
            ttk.Label(fr, text=lbl, width=21).pack(side="left")
            if kind == "choice":
                v = tk.StringVar(value=str(cur))
                ttk.Combobox(fr, textvariable=v, values=[str(o) for o in opts], state="readonly", width=max(12, max(len(str(o)) for o in opts))).pack(side="left")
            else:
                if kind == "list":
                    cur = ",".join(f"{x:g}" for x in cur)
                elif kind == "num":
                    cur = f"{cur:g}"
                v = tk.StringVar(value=str(cur))
                e = ttk.Entry(fr, textvariable=v, width=14)
                e.pack(side="left")
                e.bind("<Return>", lambda ev: self.apply_block())
        self.vars[(key, kind)] = v

    @staticmethod
    def _get(b, key):
        if key == "fc":
            return (b.f1 + b.f2) / 2
        if key == "fbw":
            return b.f2 - b.f1
        return b["lo"][key[3:]] if key.startswith("lo.") else b.get(key)

    @staticmethod
    def _set(b, key, val):
        if key in ("fc", "fbw"):
            b.setdefault("_fcw", {})[key] = val
        elif key.startswith("lo."):
            b["lo"][key[3:]] = val
        else:
            b[key] = val

    def apply_block(self):
        b = self.block_of(self.sel)
        if b is None:
            return
        n = len(self.D.arms)
        old_arm = b.get("armsel")
        try:
            for k, v in self.vars.items():
                if k[0] == "arm":
                    b.arms[k[1]] = 1 if v.get() else 0
                    continue
                key, kind = k
                raw = v.get()
                if kind == "bool":
                    val = bool(raw)
                elif kind == "str":
                    val = raw
                elif kind == "choice":
                    val = int(raw) if str(raw).isdigit() else raw
                elif kind == "list":
                    val = [float(x) for x in raw.replace(";", ",").split(",") if x.strip()]
                    val = (val + [0] * n)[:n]
                else:
                    val = float(str(raw).replace(",", "."))
                self._set(b, key, val)
        except ValueError as e:
            messagebox.showerror("Hata", f"Geçersiz değer: {e}")
            return
        fcw = b.pop("_fcw", None)  # filtre: merkez + BW -> f1/f2
        if fcw and b.type == "filter":
            b["f1"], b["f2"] = round(fcw["fc"] - fcw["fbw"] / 2, 4), round(fcw["fc"] + fcw["fbw"] / 2, 4)
        if b.type in ("adc", "drfm"):
            adc_sync(b)
        if b.type == "manifold" and b.get("armsel") != old_arm:  # kol düzeni değişti: kol seçimleri ve izolasyon sapmaları sıfırlanır
            self.D.reset_arms()
            self.D.calib_rep()
        self.refresh_all()

    def _cpl_form(self, b=None):
        D = self.D
        tgt = b["own"] if b is not None and b.get("own") else D.cpl
        fr = ttk.LabelFrame(self.edit, text="Kuplör bölme oranları (2 çıkış)", padding=4)
        fr.pack(fill="x", pady=4)

        vs, busy = {}, [False]
        for k, l in (("exc", "Ortak kayıp (dB)"), ("s1", "1. çıkış bölme (dB)"), ("s2", "2. çıkış bölme (dB)")):
            r = ttk.Frame(fr)
            r.pack(fill="x")
            ttk.Label(r, text=l, width=19).pack(side="left")
            v = tk.StringVar(value=f"{tgt[k]:.2f}".rstrip("0").rstrip("."))
            ttk.Entry(r, textvariable=v, width=8).pack(side="left")
            vs[k] = v

        def num(k):
            try:
                return float(vs[k].get().replace(",", "."))
            except ValueError:
                return None

        def link(src, dst):  # biri değişince diğerini güç korunumundan yaz: 10^(-a/10) + 10^(-b/10) = 1
            def cb(*_):
                if busy[0]:
                    return
                x = num(src)
                if x is None or x <= 0.01:
                    return
                busy[0] = True
                vs[dst].set(f"{E.cpl_other(x):.2f}".rstrip("0").rstrip("."))
                busy[0] = False
            vs[src].trace_add("write", cb)

        link("s1", "s2")
        link("s2", "s1")
        info = ttk.Label(fr, foreground="#667")

        def show():
            info.config(text=f"Toplam kayıp: 1. çıkış {E.cpl_loss(D, 1, b):.2f} dB · 2. çıkış {E.cpl_loss(D, 2, b):.2f} dB")

        def ap():
            e, a = num("exc"), num("s1")
            if e is None or a is None or a <= 0.01:
                return
            tgt["exc"], tgt["s1"], tgt["s2"] = e, a, E.cpl_other(a)
            self.refresh_all()

        ttk.Button(fr, text="Kuplörü uygula", command=ap).pack(anchor="w")
        show()
        info.pack(anchor="w")
        ttk.Label(fr, text="Biri yazılınca diğeri otomatik hesaplanır.\n"
                           "İki çıkış da kendi zincirinde hesaba girer.",
                  foreground="#667").pack(anchor="w")

    def _insert_bar(self):
        fr = ttk.LabelFrame(self.edit, text="Zinciri düzenle", padding=4)
        fr.pack(fill="x", pady=4)
        cb = ttk.Combobox(fr, values=list(PRESETS), state="readonly", width=34)
        cb.current(0)
        cb.pack(anchor="w")
        sb = self.block_of(self.sel) if self.sel is not None and len(self.sel) == 2 else None
        self.out_var = tk.StringVar(value=self.OUTS[0])
        if sb is not None and sb.type == "cplout":  # kuplörün hangi çıkışına ekleneceği
            ro = ttk.Frame(fr)
            ro.pack(anchor="w", pady=2)
            ttk.Label(ro, text="Kuplör çıkışı:").pack(side="left")
            ttk.Combobox(ro, textvariable=self.out_var, values=self.OUTS, state="readonly", width=22).pack(side="left", padx=4)
        r = ttk.Frame(fr)
        r.pack(anchor="w", pady=2)
        ttk.Button(r, text="Sonrasına ekle", command=lambda: self.add_block(cb.get())).pack(side="left")
        if sb is not None and not sb.get("probe"):
            ttk.Button(r, text="Sink ekle", command=self.add_probe).pack(side="left", padx=4)
        ttk.Button(r, text="◀", width=3, command=lambda: self.move(-1)).pack(side="left", padx=2)
        ttk.Button(r, text="▶", width=3, command=lambda: self.move(1)).pack(side="left")
        ttk.Button(r, text="Sil", command=self.delete).pack(side="left", padx=4)

    def _list_of(self):
        if self.sel is None or len(self.sel) == 3 or self.sel[0] == "side":
            return None
        return {"com": self.D.common, "dr": self.D.dr, "jam": self.D.jam}[self.sel[0]]

    def add_probe(self):
        b = self.block_of(self.sel) if self.sel is not None and len(self.sel) == 2 else None
        if b is not None:
            b["probe"] = dict(sig=True, noise=True, snr=False)
            self.refresh_all()

    OUTS = ["1. çıkış", "2. çıkış"]

    def add_block(self, preset):
        lst = self._list_of()
        sb = self.block_of(self.sel) if self.sel is not None and len(self.sel) == 2 else None
        if sb is not None and sb.type == "cplout" and sb.get("own") and self.out_var.get() == self.OUTS[0]:
            if preset in ("Detector", "Comparator"):  # 1. çıkış: dedektör → komparatör yan kolu bağlanır
                for x in self.D.dr + self.D.jam:
                    x.pop("tap", None)
                sb["tap"] = True
                self.refresh_all()
            else:
                messagebox.showinfo("Kuplör", "Bu kuplörün 1. çıkışına yalnızca Detector bağlanır; diğer elemanlar 2. çıkışa eklenir.")
            return
        if sb is not None and sb.type == "cplout" and not sb.get("own") and self.out_var.get() == self.OUTS[1]:
            kind, lst = "jam", self.D.jam  # 2. çıkış: jammer kolunun başına (kuplör bloğundan sonra) ekle
            i = 0 if self.D.jam and self.D.jam[0].type == "cplout" else -1
        elif lst is None:
            kind, i = "dr", len(self.D.dr) - 1
            lst = self.D.dr
        else:
            kind, i = self.sel
        nb = self.D.mk(preset)
        if nb.type == "cplout":  # sonradan eklenen kuplör kendi bölme oranlarına sahip (giriş kuplörü ortak kalır)
            nb["own"], nb["port"] = dict(self.D.cpl), 2
        lst.insert(i + 1, nb)
        self.sel = (kind, i + 1)
        self.refresh_all()

    def move(self, d):
        lst = self._list_of()
        if lst is None:
            return
        kind, i = self.sel
        j = i + d
        if 0 <= j < len(lst):
            lst[i], lst[j] = lst[j], lst[i]
            self.sel = (kind, j)
            self.refresh_all()

    def delete(self):
        if self.sel is not None and self.sel[0] == "side":  # yan kolu kopar (kuplörün 1. çıkışı boşta kalır)
            for x in self.D.dr + self.D.jam:
                x.pop("tap", None)
            self.sel = None
            self.refresh_all()
            return
        lst = self._list_of()
        if lst is None:
            return
        del lst[self.sel[1]]
        self.sel = None
        self.refresh_all()

    def lo_info(self, b):
        D = self.D
        R = E.lo_range(D, b)
        out = [f"LO şu an: {R.cur:.3f} GHz ({b['lo']['side']})", f"IF: {R.ifa:.3f} GHz · görüntü (image): {R.img:.3f} GHz",
               f"Gerekli LO aralığı: {R.lo:.2f}–{R.hi:.2f} GHz" + ("" if R.ok else "  ⚠ LO aralık dışında"),
               f"LO sürücü penaltısı: {E.lo_pen(b):.1f} dB (istenen {b.get('lop', 13)} dBm, verilen {b['lo']['pw']:g} dBm)"]
        lk = E.lo_leak(D, b)
        if lk:
            out += ["", f"LO → antene: {lk.toAnt:.1f} dBm", f"LO → IF zinciri sonunda: {lk.atIF:.1f} dBm"]
            for st in lk.st:
                out.append(f"  {st.name}: giriş {st.pin:.1f}, çıkış {st.pout:.1f}, marj {fmt(st.mg)}")
        return "\n".join(out)

    def block_info(self, b):
        D = self.D
        kind = self.sel[0]
        A = self.A["dr"] if (kind in ("dr", "side") or (kind == "com" and self.view.get() == "dr")) else self.A["jam"]
        ci = next((i for i, x in enumerate(A.chain) if x.id == b.id), -1)
        out = []
        if ci >= 0:
            r = A.cas.rows[ci]
            out.append(f"Zincirdeki yeri: {ci + 1}. blok\nGiriş frekansı: {r.f:.2f} GHz\n"
                       f"Kazanç (bu frekansta): {fmt(r.g)} dB\n"
                       f"ΣG: {fmt(r.Gc)} dB · ΣNF: {fmt(r.NFc, 2)} dB\nIIP3 / IP1dB (in, bu blok, antenden önce): {fmt(r.iip3r - D.P['grx'])} / {fmt(r.ip1r - D.P['grx'])} dBm\nZincir toplamı bu bloğa kadar (antenden önce): ΣIIP3 {fmt(r.I3c - D.P['grx'])} · ΣIIP2 {fmt(r.I2c - D.P['grx'])} · ΣIP1dB {fmt(r.P1c - D.P['grx'])} dBm\n"
                       f"Geçen sinyal: giriş {fmt(A.t0.pin[ci])} → çıkış {fmt(A.t0.pout[ci])} dBm")
        if ci >= 0 and E.has_p1(b):
            bc = A.chain[ci]
            ipb = E.ip1(bc)
            opb = ipb + r.g - 1 if b.type in E.PASS_P1 else E.op1(bc)
            out.append(f"\nBu bloğun sıkışması:\n  IP1dB (blok girişi): {fmt(ipb)} dBm · OP1dB (blok çıkışı): {fmt(opb)} dBm\n"
                       f"  Girişe taşınmış (anten portu): {fmt(ipb - r.Gprev)} dBm\n"
                       f"  Antenden önce: {fmt(ipb - r.Gprev - D.P['grx'])} dBm  ← sinyal bundan güçlüyse bu blok sıkışır")
        if b.type == "cmp" and A.det:
            d = A.det
            out.append(f"Komparatörün karşılaştırdığı değer (dedektör girişi): {d.thr_det:.2f} dBm\n"
                       f"  Eşik, LNA girişi: {d.thr:g} dBm\n"
                       f"  → kuplör girişi: {d.thr_det + d.cpl:.2f} dBm (LNA'ya kadar kayıp {d.thr_det + d.cpl - d.thr:.2f} dB)\n"
                       f"  → dedektör girişi: {d.thr_det:.2f} dBm (kuplör 1. çıkış kaybı {d.cpl:.2f} dB)\n"
                       f"Serbest bırakma (histerezis): LNA girişi {d.rel:g} dBm → dedektörde {d.rel_det:.2f} dBm\n"
                       f"Şu anki dedektör seviyesi: {d.det:.2f} dBm")
        if b.type == "fft":
            i = E.fft_info(D, b)
            out.append(f"\nfs = {i['fs']:g} GSPS · bin = {i['bin']:.3f} MHz · ENBW = {i['enbw']}\n"
                       f"Tespit BW = {i['bw']:.3f} MHz (DR bandı ≈ {i['bins']:.0f} bin)\n"
                       f"İşlem kazancı 10·log N = {10 * math.log10(b.N):.1f} dB")
        if b.type == "mixer":
            lk = E.lo_leak(D, b)
            if lk:
                out.append(f"\nLO → antene: {lk.toAnt:.1f} dBm\nLO → IF zinciri sonunda: {lk.atIF:.1f} dBm")
        return "\n".join(out)

    # ------------------------------------------------------------ sonuçlar
    def refresh_results(self):
        A = self.A[self.view.get()]
        D = self.D
        self._kv_update(A)
        s = []
        g = D.P["grx"]
        for nm, key in (("DR KOLU", "dr"), ("JAMMER KOLU", "jam")):
            a = self.A[key]
            s += [f"=== {nm} ===",
                  f"Kazanç (f0)      : {a.cas.G:7.1f} dB        NF (f0): {a.cas.NF:6.2f} dB",
                  f"MDS (antenden önce) : {a.MDS - D.P['grx']:7.1f} / {a.MDSeff - D.P['grx']:.1f} dBm etkin  [anten portunda {a.MDS:.1f}]  (B={D.P['B']:.3g} MHz, SNR={D.P['snr']:g} dB)",
                  f"ΣIIP3 (zincir, antenden önce): {a.cas.IIP3 - g:.2f} dBm",
                  f"IIP2 / IP1dB (antenden önce): {a.cas.IIP2 - g:.1f} / {a.cas.P1 - g:.1f} dBm",
                  *([f"ADC gürültü marjı : zincir {a.adc.nChain:.2f} dBm − ADC {a.adc.nB:.2f} dBm = {a.adc.margin:.2f} dB → ADC'nin NF'e toplam katkısı +{a.adc.dNF:.2f} dB (ayrıntı: ADC sekmesi)"]
                    if a.adc else []),
                  f"SFDR3 / SFDR2    : {a.sfdr3:7.1f} / {a.sfdr2:.1f} dB   Sistem SFDR: {min(a.sfdr2, a.sfdr3):.1f} dB",
                  f"Sıkışmasız DR    : {fmt(a.DR)} dB (MDS'ten ilk sıkışmaya kadar)",
                  f"En kısıtlayıcı blok (IP1dB, in): {self._worst(a)}",
                  "Seviyeler antenden önce (dBm):",
                  f"  ilk sıkışma/doyma : {fmt(a.pCmp - g if a.pCmp is not None else None)}  ({a.cmpName or '—'})",
                  f"  limiter devreye   : {fmt(a.pLim - g if a.pLim is not None else None)}",
                  f"  ilk hayalet ürün  : {fmt(a.pGh - g if a.pGh is not None else None)} {a.ghName}",
                  "  Sıkışma ile limiter arası = alıcı doğrusal değil; koruma yok, azaltma (gain-step/AGC) gerekir.", ""]
        L, I = self.loop, D.iso
        s += ["=== REPEATER DÖNGÜSÜ ===",
              f"En kötü kazanç (zincir + TX/RX anten + {I['drift']} sıcaklık + {I['ripple']} dalgalanma): "
              f"{max(p.Gw for p in L.pts):.1f} dB",
              f"İzolasyon {I['m'][I['tx']][I['rx']]} dB → en kötü marj {L.act.mn:.1f} dB @ {L.act.fm:.2f} GHz "
              f"(istenen {I['req']} dB)"]
        if self.jd and D.P["jsrc"] == "drfm":
            s.append(f"DRFM S/J marjı {self.jd.mn:.1f} dB · ADC giriş {self.jd.adcLvl:.1f} dBm · kafa payı {fmt(self.jd.head)} dB")
        if self.jd and D.P["jsrc"] == "no":
            s.append(f"NO: TX çıkış gücü {self.jd.ptx:.1f} dBm")
        t = E.tx_output(D, self.A["jam"], self.jd)
        s.append(f"Pout {fmt(t.pout)} dBm · EIRP {fmt(t.eirp)} dBm · maks {fmt(t.pmax)} dBm (EIRP {fmt(t.eirp_max)})")
        self._set_text(self.t_sum, "\n".join(s))

        self.tv_cas.delete(*self.tv_cas.get_children())
        for i, b in enumerate(A.chain):
            r = A.cas.rows[i]
            self.tv_cas.insert("", "end", values=(b.name, fmt(r.g), fmt(r.Gc), fmt(r.NFc, 2), fmt(r.iip3r - self.D.P["grx"]), fmt(r.ip1r - self.D.P["grx"]), fmt(r.I3c - self.D.P["grx"]), fmt(r.I2c - self.D.P["grx"]), fmt(r.P1c - self.D.P["grx"]), fmt(r.f, 2),
                                                  fmt(A.t0.pin[i]), fmt(A.t0.pout[i]), fmt(A.run.heads[i])))
        self.tv_prod.delete(*self.tv_prod.get_children())
        for q in A.run.list:
            self.tv_prod.insert("", "end", values=(q.name, fmt(q.frf, 2), fmt(q.tot), fmt(q.ref - self.D.P["grx"]), fmt(q.ref - A.MDS),
                                                   "EVET" if q.inband else ""))
        self._plot_sweep(A)
        self._plot_loop()
        self._adc_text(A)
        self._jam_text()
        self._gs_text(A)

    @staticmethod
    def _set_text(t, s):
        t.configure(state="normal")
        t.delete("1.0", "end")
        t.insert("1.0", s)
        t.configure(state="disabled")

    def _worst(self, a):
        g = self.D.P["grx"]
        c = [(r.ip1r, b.name) for b, r in zip(a.chain, a.cas.rows) if r.ip1r != float("inf")]
        if not c:
            return "—"
        v, n = min(c)
        return f"{n} {v - g:.1f} dBm"

    def _plot_sweep(self, A):
        f = self.fig
        f.clear()
        ax = f.add_subplot(111)
        ga = self.D.P["grx"]
        xs = [p.x - ga for p in A.sweep]
        for k, c, l in (("hd2", "#e07b39", "2. harmonik"), ("hd3", "#c0392b", "3. harmonik"),
                        ("im3", "#2a9d8f", "IM3 (en kötü)"), ("im2", "#7b61c9", "IM2")):
            ax.plot(xs, [max(getattr(p, k), -200) - ga for p in A.sweep], color=c, label=l)
        ax.plot(xs, [p.m - ga for p in A.sweep], color="k", ls="--", label="MDS (etkin)")
        ax.axvline(E.p_ref(self.D) - ga, color="#1d6fd8", ls=":", label="seçili giriş")
        ax.set_ylim(-140, 0)
        ax.set_xlabel("En güçlü sinyalin gücü, antenden önce (dBm)")
        ax.set_ylabel("Ürün seviyesi, antenden önce (dBm)")
        ax.grid(alpha=.3)
        ax.legend(fontsize=7, ncol=3)
        f.tight_layout()
        self.fc.draw_idle()

    def _plot_loop(self):
        f = self.fig2
        f.clear()
        ax = f.add_subplot(111)
        I, L = self.D.iso, self.loop
        xs = [p.f for p in L.pts]
        iso = [I["m"][I["tx"]][I["rx"]] + p.off for p in L.pts]
        ax.plot(xs, [p.Gw for p in L.pts], label="En kötü durum döngü kazancı", color="#c0392b")
        ax.plot(xs, [p.G for p in L.pts], label="Zincir kazancı", color="#888", ls="--")
        ax.plot(xs, iso, label="İzolasyon", color="#2a7f4f")
        ax.plot(xs, [v - I["req"] for v in iso], label=f"İzolasyon − {I['req']} dB", color="#2a7f4f", ls=":")
        if self.snap and len(self.snap) == len(L.pts):
            ax2 = ax.twinx()
            ax2.plot(xs, self.snap, color="#7b61c9", ls="-.", label="Kaydedilen marj (sağ eksen)")
            ax2.plot(xs, [I["m"][I["tx"]][I["rx"]] + p.off - p.Gw for p in L.pts], color="#d98200", label="Güncel marj (sağ eksen)")
            ax2.axhline(I["req"], color="#7b61c9", ls=":", lw=.8)
            ax2.set_ylabel("Marj (dB)")
            ax2.legend(fontsize=7, loc="lower right")
        ax.set_xlabel("Frekans (GHz)")
        ax.set_ylabel("dB")
        ax.grid(alpha=.3)
        ax.legend(fontsize=7)
        f.tight_layout()
        self.fc2.draw_idle()

    def _adc_text(self, A):
        D = self.D
        s = []
        a = A.adc
        d = A.det
        if d:
            s += [f"--- LNA koruma: kuplör → dedektör → komparatör ({A.view.upper()} kolu) ---",
                  f"LNA girişi {d.lna_in:.1f} dBm · LNA IP1dB {d.p1:.1f} dBm → kafa payı {d.head:.1f} dB",
                  f"Dedektör girişi {d.det:.1f} dBm (kuplör 2. çıkış kaybı {d.cpl:.2f} dB) · ölçüm aralığı {d.dlo:g} … {d.dhi:g} dBm",
                  f"Komparatör eşiği {d.thr:g} dBm (dedektörde {d.thr_det:.1f}) → serbest bırakma {d.rel:g} dBm "
                  f"(dedektörde {d.rel_det:.1f}) · eşik–P1dB marjı {d.pmarg:.1f} dB",
                  f"Serbest bırakma noktasının dedektör alt sınırına marjı {d.dmarg:.1f} dB"
                  + (" ⚠ dedektör aralığının kenarında" if d.dmarg < 3 else ""),
                  f"Durum: {'EŞİK AŞILDI' if d.trip else 'eşik altı'} → LNA {'BYPASS' if d.byp else 'devrede'}"
                  + (" (komparatör seçti)" if d.auto else " (elle)")
                  + (" ⚠ komut ile durum uyumsuz" if (not d.auto and d.byp != d.trip) else ""),
                  (f"Giriş seviye taramasında bypass'a geçiş: antenden önce {A.pByp - D.P["grx"]:.0f} dBm" if A.pByp is not None else ""),
                  ""]
        if a:
            s += [f"--- ADC ({A.view.upper()} kolu) ---",
                  f"Giriş frekansı {a.fin:.2f} GHz · Nyquist bölgesi {a.nyq}",
                  f"Gürültü kaynakları (Nyquist bandı, sinyal tam ölçek): termal {a.an.th:.1f} · kuantalama {a.an.qu:.1f} · "
                  f"jitter {a.an.jt:.1f} dBFS (SNR_j {a.sjit:.1f} dB)",
                  f"Toplam {a.an.tot:.1f} dBFS → SNR {a.stot:.1f} dBFS · ENOB {a.enob:.2f} bit",
                  f"Zincirin ADC girişindeki gürültüsü {a.nChain:.2f} dBm (katlanan dahil) vs ADC gürültüsü {a.nB:.2f} dBm → marj {a.margin:.2f} dB"
                  f" ({'zincir baskın' if a.margin > 0 else 'ADC baskın'})",
                  f"ADC'nin NF'e katkısı +{a.dNF:.2f} dB = kendi gürültüsü +{10 * math.log10(1 + 10 ** (-a.margin / 10)):.2f} dB"
                  f" + katlanma +{a.dNF - 10 * math.log10(1 + 10 ** (-a.margin / 10)):.2f} dB",
                  *self._fold_lines(a),
                  f"Tam ölçek (antenden önce) {a.fsRef - D.P["grx"]:.1f} dBm · sabit spur {a.spurRef - D.P["grx"]:.1f} dBm",
                  f"ADC dinamik aralığı (FS − MDS) {a.drAdc:.1f} dB · giriş seviyesi {a.level:.1f} dBm · "
                  f"kafa payı {fmt(a.head)} dB", ""]
        sp = A.spur
        if sp:
            s.append(f"--- Mikser spur: LO={sp.LO:.2f} GHz, IF={sp.IFc:.2f} GHz ---")
            for w in sp.win:
                s.append(f"  {w.m}·RF ∓ {w.nn}·LO → {w.fr:7.2f} GHz  bastırma {w.sup:3.0f} dB  {w.tag}")
            s.append("Bant içi spur vuruşları:" + ("" if sp.hits else " yok"))
            for h in sp.hits:
                s.append(f"  {h.tone} ({h.f:.2f} GHz) {h.m}f−{h.nn}LO → IF {h.ifv:.2f}; antenden önce {h.ref - D.P["grx"]:.1f} dBm")
            s.append("")
        for b in D.dr + D.jam:
            if b.type == "mixer":
                lk = E.lo_leak(D, b)
                if lk:
                    s.append(f"--- LO sızıntısı: {b.name} ({lk.view}) ---")
                    s.append(f"LO {lk.fl:.2f} GHz → antene {lk.toAnt:.1f} dBm · IF zinciri sonunda {lk.atIF:.1f} dBm")
                    for st in lk.st:
                        s.append(f"  {st.name:28s} giriş {st.pin:7.1f}  çıkış {st.pout:7.1f}  marj {fmt(st.mg)}")
                    s.append("")
        self._set_text(self.t_adc, "\n".join(s))

    def _fold_lines(self, a):
        fo, b = a.fold, a.b
        if fo is None or not b.get("fold", True):
            return ["Gürültü katlanması: kapalı"]
        bw = b.get("bw") or 0
        if bw <= b.fs / 2:
            return [f"Gürültü katlanması: yok (analog BW {bw:g} GHz ≤ fs/2 = {b.fs / 2:g} GHz)"]
        lf = fo.lastf
        flt = f"IF'teki son filtre {lf[0]:g}–{lf[1]:g} GHz, dışında {lf[2]:g} dB" if lf else "ADC'den önce filtre YOK"
        s = [f"Gürültü katlanması: analog BW {bw:g} GHz, fs {b.fs:g} GSPS → {bw / (b.fs / 2):.1f} Nyquist bölgesi; {flt}",
             f"  ADC NF: taban {fo.nfb:.2f} dB → etkin {fo.nfe:.2f} dB (katlanma +{fo.pen:.2f} dB); "
             f"ADC girişindeki zincir gürültüsüne +{10 * math.log10(1 + fo.rel):.2f} dB"]
        if fo.imgs:
            s.append("  Banda katlanan frekanslar (GHz, filtre bastırması): "
                     + ", ".join(f"{fi:g} (-{rj:g} dB)" for fi, rj in fo.imgs))
        return s

    def _jam_text(self):
        D, I, L, src = self.D, self.D.iso, self.loop, self.D.P["jsrc"]
        s = []
        ant = f"{ANT[I['rx']]} (RX) ← {ANT[I['tx']]} (TX)"
        if src == "rep":
            s += ["=== REPEATER: döngü kararlılığı ===",
                  f"Aktif kanal              : {ant}",
                  f"İzolasyon                : {I['m'][I['tx']][I['rx']]} dB (+ banda göre sapma)",
                  f"En kötü döngü kazancı    : {max(p.Gw for p in L.pts):.1f} dB (zincir + anten {D.P['gtx'] + D.P['grx']:g} dB "
                  f"+ {I['drift']} sıcaklık + {I['ripple']} dalgalanma)",
                  f"En kötü marj             : {L.act.mn:.1f} dB @ {L.act.fm:.2f} GHz (istenen {I['req']} dB) "
                  + ("OK" if L.act.mn >= I["req"] else ("SALINIM RİSKİ" if L.act.mn < 0 else "marj yetersiz")),
                  "", "Kanal seçimine göre en kötü marj (dB), TX satır / RX sütun:"]
            s.append("  TX \\ RX      " + "".join(f"{a:>22s}" for a in ANT))
            for i, a in enumerate(ANT):
                s.append(f"  {a:12s}" + "".join(f"{L.mat[i][j].mn:12.1f} ({L.mat[i][j].fm:5.2f} GHz)" for j in range(3)))
            s += ["", "Marj = izolasyon − (zincir kazancı + anten kazançları + sıcaklık + dalgalanma).",
                  "Bir RX anteninin aldığı sinyal hangi TX antenine yönlendirilirse o TX→RX izolasyonu döngüyü kapatır.",
                  "Bant bazlı kazanç dalgalanması için Attenuator (FPGA ile frekansa göre ayarlanan değer), izolasyon sapmaları için İzolasyon menüsü."]
        elif src == "drfm":
            J = self.jd
            if not J or not J.b:
                s.append("DRFM: zincirde devrede DRFM çekirdeği yok.")
            else:
                ok, sat = J.mn >= I["req"], J.head >= 6
                lat = J.b.lat
                s += ["=== DRFM: kendi çıkışını geri alma (S/J) ve ADC doyması ===",
                      f"Aktif kanal                               : {ant}",
                      f"TX çıkış gücü (MPM + kablo sonrası)       : {J.ptx:.1f} dBm",
                      f"Etkin izolasyon (+ zaman paylaşımı {I['gate']:g} dB, − anten kazançları): {J.isoMin:.1f} dB @ {J.fm:.2f} GHz",
                      f"Kendi sinyali, RX girişinde               : {J.ptx - J.isoMin:.1f} dBm",
                      f"Radar sinyali, RX girişinde               : {I['pr']:.1f} dBm",
                      f"Radar / kendi sinyali (S/J)               : {J.mn:.1f} dB (istenen {I['req']:g}) " + ("OK" if ok else "BASTIRILIYOR"),
                      f"ADC öncesi kazanç                         : {J.gb:.1f} dB",
                      f"Kendi sinyali, ADC girişinde              : {J.adcLvl:.1f} dBm",
                      f"ADC tam ölçeğe marj (kendi sinyaliyle)    : {J.head:.1f} dB " + ("OK" if sat else "ADC DOYUYOR"),
                      f"Radar, ADC girişinde                      : {J.rxPr:.1f} dBm",
                      f"Bellek gecikmesi                          : {lat:g} ns (≈ {lat * 0.15:.1f} m menzil ofseti)", "",
                      "Repeater'da sorun kazanç < izolasyon iken; DRFM'de kazanç dijital ayarlanır, salınım olmaz.",
                      "Asıl sorun 40–60 dBm'lik çıkışın izolasyonla geri gelip radar sinyalini bastırması ve ADC'yi doyurmasıdır.",
                      "Çözüm: izolasyon, zaman paylaşımı (ek bastırma), band bazlı RX filtre, ADC öncesi attenuator/AGC.",
                      "DRFM çıkış modu 'max' ise TX gücü giriş seviyesinden bağımsızdır."]
        else:
            J, A = self.jd, self.A["jam"]
            chain = A.chain
            mi = max((i for i, b in enumerate(chain) if b.en and b.type == "amp"), default=-1)
            mpm = chain[mi] if mi >= 0 else None
            head = A.run.heads[mi] if mi >= 0 else None
            src0 = next((b for b in chain if b.type == "src" and b.en), None)
            dens = src0.pout - 10 * math.log10(src0.bn) if src0 else None
            s += ["=== NOISE OSCILLATOR: güç bütçesi (RX ve geri besleme yok) ===",
                  f"Kaynak çıkışı                : " + (f"{src0.pout:.1f} dBm / {src0.bn:g} MHz" if src0 else "—"),
                  f"Spektral yoğunluk (kaynak)   : " + (f"{dens:.1f} dBm/MHz" if dens is not None else "—"),
                  f"Zincir kazancı (kaynaktan antene): {A.cas.G:.1f} dB",
                  f"TX çıkış gücü (anten girişinde): {J.ptx:.1f} dBm",
                  f"TX spektral yoğunluk         : " + (f"{dens + A.cas.G:.1f} dBm/MHz" if dens is not None else "—"),
                  f"{mpm.name if mpm else 'son güç katı'} sıkışmaya marj: " + (f"{head:.1f} dB" if head is not None else "—")
                  + ("  SIKIŞIYOR" if head is not None and head < 0 else ""), "",
                  "NO zincirinde döngü yok: izolasyon kararlılığı etkilemez. Önemli olan gürültü seviyesi, bant yoğunluğu",
                  "(J/S hesabının girdisi) ve güç katının sıkışmasıdır. Sıkışan MPM harmonik ve bant dışı yayın üretir."]
        self._set_text(self.t_jam, "\n".join(s))

    def _gs_text(self, A):
        g = E.gain_step(self.D, A)
        if not g:
            self._set_text(self.t_gs, "Bu zincirde devrede bir adım attenuator yok.")
            return
        where = "ilk aktif katın ÖNÜNDE" if g.before else "ilk aktif katın ARKASINDA"
        s = [f"Gain-step testi ({g.att.att:g} dB adım, attenuator {where})", "",
             f"Asıl sinyal düşüşü (çıkış): {g.d1:.1f} dB"]
        s += [f"{n:28s}: {d:.1f} dB" for n, d in g.rows]
        s += ["", ("Harmonik ayırt edilir (" + ("2. derece eğimi ≈ 2×" if g.ok2 else "")
                   + (", " if g.ok2 and g.ok3 else "") + ("3. derece eğimi ≈ 3×" if g.ok3 else "") + ")")
              if g.ok else "Harmonik ayırt edilemez (eğim ≈ 1×)", "",
              "Gerçek sinyal adım kadar, n. dereceden ürün n katı düşer (IM3 ve HD3: 3×, HD2 ve IM2: 2×).",
              "Attenuator ürünü üreten kattan sonra gelirse hepsi aynı kadar düşer ve test işe yaramaz."]
        self._set_text(self.t_gs, "\n".join(s))

    # ------------------------------------------------------------ dosya
    def save(self):
        p = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("Tasarım", "*.json")])
        if p:
            with open(p, "w", encoding="utf-8") as f:
                f.write(self.D.to_json())

    def load(self):
        p = filedialog.askopenfilename(filetypes=[("Tasarım", "*.json")])
        if p:
            with open(p, encoding="utf-8") as f:
                self.D = Design.from_json(f.read())
            self.designs[self.cur]["D"] = self.D
            self.sel = None
            self.refresh_all()

    def reset(self):
        self.D = Design()
        self.designs[self.cur]["D"] = self.D
        self.sel = None
        self.refresh_all()


def main():
    App().mainloop()
