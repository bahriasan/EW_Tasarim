"""Veri modeli: ön ayarlar, bloklar, tasarım durumu (HTML aracındaki S nesnesinin karşılığı)."""
import copy
import json
import math


class Block(dict):
    """Nokta ile erişilebilen sözlük (b.g, b.nf ...)."""
    __getattr__ = dict.get

    def __setattr__(self, k, v):
        self[k] = v


BANDS = [(6.0, 18.0), (18.0, 26.5), (26.5, 40.0)]
BAND_NAMES = ["6–18 GHz", "18–26.5 GHz", "26.5–40 GHz"]
ANT = ["A1 ön sol", "A2 ön sağ", "A3 arka"]
WINS = {"rect": ("Dikdörtgen", 1.0), "hann": ("Hann", 1.5), "hamming": ("Hamming", 1.36),
        "bh": ("Blackman-Harris", 2.0), "flat": ("Flat-top", 3.77)}
NFFT = [64, 128, 256, 512, 1024, 2048, 4096, 8192, 16384]
SPUR0 = [[35, 0, 60, 45, 65, 55], [70, 58, 70, 62, 78, 72], [85, 72, 85, 68, 88, 82],
         [90, 88, 92, 85, 92, 88], [95, 92, 95, 90, 95, 92]]

P = lambda **k: k  # noqa: E731
# Filter bank kol düzeni: (kol genişliği GHz, komşu kollar arası örtüşme GHz)
ARM_OPTS = {"1 GHz / 0.5 GHz overlap": (1.0, 0.5), "2 GHz / 1 GHz overlap": (2.0, 1.0),
            "3 GHz / 1 GHz overlap": (3.0, 1.0)}
DEFAULT_ARM = "2 GHz / 1 GHz overlap"


def make_arms(lo, hi, w, ov):
    """[lo, hi] bandını w genişliğinde, komşusuyla ov kadar örtüşen kollara böler."""
    arms, a, step = [], lo, w - ov
    while True:
        b = min(a + w, hi)
        arms.append((round(a, 3), round(b, 3)))
        if b >= hi - 1e-9:
            return arms
        a += step


PRESETS = {
    "Antenna cable / passive loss": P(type="loss", il=1.0, iip3=50, iip2=80),
    "Switch": P(type="loss", il=1.5, p1=30, iip3=40, iip2=70),
    "Splitter": P(type="loss", il=3.5, iip3=50, iip2=80),
    "Coupler": P(type="cplout", port=1, iip3=50, iip2=80),
    "Bandpass filter": P(type="filter", il=1.0, f1=14, f2=16, rej=50, iip3=50, iip2=80),
    "YIG bandpass": P(type="filter", il=3.0, f1=14.5, f2=15.5, rej=60, iip3=20, iip2=50),
    "IF filter": P(type="filter", il=2.0, f1=1.75, f2=2.75, rej=50, iip3=50, iip2=80),
    "Filter bank": P(type="manifold", il=2.0, rej=40, auto=True, armsel=DEFAULT_ARM, iip3=35, iip2=65),
    "Digital channelizer (FFT)": P(type="fft", N=512, win="hann", iip3=99, iip2=99),
    "ADC": P(type="adc", fs=3, n=12, nsd=-150, jit=80, pfs=2, hd=70, fixed=75, bw=6.0, fold=True),
    "DRFM core (ADC→memory→DAC)": P(type="drfm", fs=3, n=12, nsd=-150, jit=80, pfs=2, hd=70, fixed=75, bw=6.0, fold=True,
                                         mode="max", gain=30, dac=8, lat=50),
    "Noise oscillator (NO)": P(type="src", pout=0, bn=2000, iip3=60, iip2=90),
    "Switched pad (bypass)": P(type="atten", il=1.0, att=2, on=False, p1=25, iip3=35, iip2=65),
    "Digital step attenuator (DSA)": P(type="dsa", il=1.0, set=0.0, rng=31.5, step=0.5, p1=25, iip3=35, iip2=65),
    "Detector": P(type="det", dlo=-50, dhi=0),
    "Comparator": P(type="cmp", thr=-6, hys=2, auto=True),
    "Limiter": P(type="limiter", il=0.8, leak=12, p1=20, iip3=30, iip2=50),
    "LNA": P(type="amp", g=20, nf=3.5, p1=15, iip3=5, iip2=15, bypath=True, byp=False, bl=1.0, bp1=25, biip3=35, biip2=65),
    "Amplifier": P(type="amp", g=25, nf=6, p1=15, iip3=0, iip2=20),
    "IF amplifier": P(type="amp", g=25, nf=4, p1=27, iip3=27, iip2=45),
    "Mixer (tunable LO)": P(type="mixer", g=-7, nf=7.5, p1=18, p1ref="in", iip3=15, iip2=35, lop=13,
                            lo=dict(follow=True, side="low", ifc=2.25, val=13, rangeAuto=True, min=4, max=16, pw=13),
                            spur=SPUR0),
    "Channel amplifier (fixed gain)": P(type="amp", g=14, nf=6, p1=20, iip3=15, iip2=35),
    "Driver amplifier": P(type="amp", g=15, nf=6, p1=30, iip3=25, iip2=45),
    "MPM (SSPA + TWT)": P(type="amp", g=30, nf=25, p1=50, iip3=28, iip2=50),
    "MPM output + cable + TX antenna": P(type="loss", il=3.0, iip3=60, iip2=90),
}

BANDADJ = [
    dict(m=1, a={}),
    dict(m=1.4, a={"LNA": (-3, 1, -1), "Amplifier": (-3, 1, -1), "Mixer (tunable LO)": (-1, 1, -1),
                   "Channel amplifier (fixed gain)": (-2, 1, -1), "Driver amplifier": (-2, 1, -2),
                   "MPM (SSPA + TWT)": (-2, 2, -3)}),
    dict(m=1.8, a={"LNA": (-6, 2.5, -2), "Amplifier": (-6, 2.5, -2), "Mixer (tunable LO)": (-2.5, 2.5, -2),
                   "Channel amplifier (fixed gain)": (-4, 2.5, -2), "Driver amplifier": (-4, 2.5, -4),
                   "MPM (SSPA + TWT)": (-4, 4, -6)}),
]

# Eski kayıtlardaki ön ayar adları (JSON uyumluluğu)
PK_RENAME = {"Kuplör çıkışı: ana kol (DR)": "Coupler", "Kuplör çıkışı: bağlı kol (jammer)": "Coupler",
             "Adım attenuator (gain testi)": "Attenuator", "Banda özel attenuator (6 kol)": "Attenuator",
             "Filter bank (ayarlanabilir kol genişliği)": "Filter bank", "LNA (geniş bant)": "LNA",
             "Limiter (PIN)": "Limiter", "Attn.": "Attenuator"}
TR_EN = {"Anten kablosu / pasif kayıp": "Antenna cable / passive loss", "Anten kablosu": "Antenna cable", "Bölücü": "Splitter", "Kuplör": "Coupler", "Band geçiren filtre": "Bandpass filter", "YIG band geçiren": "YIG bandpass", "IF filtresi": "IF filter", "Dijital kanalizör (FFT)": "Digital channelizer (FFT)", "DRFM çekirdeği (ADC→bellek→DAC)": "DRFM core (ADC→memory→DAC)", "Amplifikatör": "Amplifier", "IF amplifikatörü": "IF amplifier", "Mikser (ayarlı LO)": "Mixer (tunable LO)", "Kanal amplifikatörü (sabit kazanç)": "Channel amplifier (fixed gain)", "Sürücü amplifikatör": "Driver amplifier", "MPM çıkışı + kablo + TX anteni": "MPM output + cable + TX antenna", "Anti-alias filtresi": "Anti-alias filter", "FFT kanalizör (FPGA)": "FFT channelizer (FPGA)", "Sürücü": "Driver", "TX çıkışı": "TX output", "Mikser (aşağı)": "Mixer (down)", "Mod anahtarı": "Mode switch", "Kanal amp.": "Channel amp."}
NAME_RENAME = {"Kuplör (DR)": "Coupler", "Kuplör (jammer)": "Coupler", "Filter bank (DR)": "Filter bank",
               "Filter bank (jammer)": "Filter bank", "LNA (DR)": "LNA", "LNA (jammer)": "LNA", "Gain-step att.": "Attenuator",
               "AGC att. (ADC koruma)": "Attenuator", "Banda att.": "Attenuator", "Attn.": "Attenuator",
               "IF filtresi (mikser çıkışı)": "IF filter", "Limiter (PIN)": "Limiter",
               "Kuplör çıkışı: ana kol (DR)": "Coupler", "Kuplör çıkışı: bağlı kol (jammer)": "Coupler",
               "Adım attenuator (gain testi)": "Attenuator", "Banda özel attenuator (6 kol)": "Attenuator",
               "Filter bank (ayarlanabilir kol genişliği)": "Filter bank", "LNA (geniş bant)": "LNA"}
# Kuplör: 1. ve 2. çıkışın ideal bölme kaybı (10^(-a/10) + 10^(-b/10) = 1) + ortak kayıp
CPL_BASE = (-10 * math.log10(1 - 10 ** (-6 / 10)), 6.0)  # 1.26 / 6.0 dB
CPL_EXC = 0.7

TYPELABEL = dict(fft="digital", cplout="coupler", drfm="DRFM", src="source", adc="ADC", loss="passive",
                 filter="filter", manifold="filter bank", atten="switched pad", dsa="step attenuator", det="detector", cmp="comparator",
                 limiter="limiter", amp="active", mixer="mixer")


def adc_sync(b):
    b["iip3"] = (b["pfs"] - 1) + b["hd"] / 2
    b["iip2"] = (b["pfs"] - 1) + b["hd"]
    b["p1"] = b["pfs"]


def blk_defaults(b):
    if b.type in ("amp", "mixer") and b.get("p1ref") is None:
        b["p1ref"] = "out"  # P1dB referansı: out = OP1dB (çıkış), in = IP1dB (giriş)
    if b.type == "amp" and b.get("riso") is None:
        b["riso"] = 20
    if b.type == "amp" and b.get("bypath"):  # LNA bypass yolu (iki SPDT)
        for k, v in (("byp", False), ("bl", 1.0), ("bp1", 25), ("biip3", 35), ("biip2", 65)):
            b.setdefault(k, v)
    if b.type == "mixer":
        b.setdefault("lkRF", 25)
        b.setdefault("lkIF", 20)


class Design:
    """Tüm tasarım durumu + band/kol geometrisi."""

    def __init__(self):
        self.uid = 1
        self.band = 0
        self.blo, self.bhi = BANDS[0]
        self.tune_f = None
        self.P = dict(f0=15.0, gtx=6.0, grx=6.0, B=10.0, snr=10.0, bwi=1.0, jsrc="rep")
        self.sigs = [dict(id=1, f=15.0, p=-70.0, en=True, mode="level", erp=60.0, dist=10.0, loss=0.0)]
        self.cpl = dict(s1=round(CPL_BASE[0], 2), s2=CPL_BASE[1], exc=CPL_EXC)
        self.jstore = dict(rep=None, drfm=None, no=None)
        self.common = [self.mk("Antenna cable / passive loss", name="Antenna cable"), self.mk("Limiter")]
        self.dr = [
            self.mk("Coupler", port=1),
            self.mk("Switched pad (bypass)", name="Switched pad"),
            self.mk("Filter bank"),
            self.mk("Coupler", port=2, tap=True, own=dict(exc=CPL_EXC, s1=10.0, s2=0.46)),  # 1. çıkış → dedektör (10 dB), 2. çıkış → LNA
            self.mk("LNA"),
            self.mk("Digital step attenuator (DSA)", name="DSA"),  # ADC koruması (AGC)
            self.mk("Mixer (tunable LO)"),
            self.mk("IF filter", il=1.5, rej=40),
            self.mk("IF amplifier"),
            self.mk("IF filter", name="Anti-alias filter", f1=1.5, f2=3.0),  # ADC 2. Nyquist bölgesi (fs=3)
            self.mk("ADC", probe=dict(sig=True, noise=True, snr=False)),  # ölçücü (sink): ADC çıkışı
            self.mk("Digital channelizer (FFT)", name="FFT channelizer (FPGA)"),
        ]
        self.side = [self.mk("Detector"), self.mk("Comparator")]  # kuplörün 2. çıkışındaki yan kol (zincir dışı)
        self.jam = self.jam_template("rep")
        self.iso = dict(m=[[80, 85, 90], [85, 80, 90], [90, 90, 85]], off=[0] * len(self.arms),
                        rx=0, tx=0, drift=3, ripple=2, req=10, pr=-50, gate=0)
        self.sync_b()
        self.calib_rep()

    # --- blok üretimi
    def mk(self, preset, **extra):
        b = Block(id=self.uid, name=preset, pk=preset, en=True)
        self.uid += 1
        b.update(copy.deepcopy(PRESETS[preset]))
        b.update(extra)
        if b.type == "manifold":
            b["arms"] = [1] * len(self.arms_of(b))
        if b.type in ("adc", "drfm"):
            adc_sync(b)
        blk_defaults(b)
        return b

    def jam_template(self, mode):
        mk = self.mk
        k = mk("Coupler", port=2)
        m = mk("Filter bank")
        l = mk("LNA")
        drv = mk("Driver amplifier", name="Driver")
        mpm = mk("MPM (SSPA + TWT)", name="MPM")
        tx = mk("MPM output + cable + TX antenna", name="TX output")
        if mode == "drfm":
            return [k, m, l, mk("Mixer (tunable LO)", name="Mixer (down)"),
                    mk("IF filter", il=1.5, rej=40),
                    mk("IF amplifier"), mk("IF filter", name="Anti-alias filter", f1=1.5, f2=3.0),
                    mk("DRFM core (ADC→memory→DAC)"), drv, mpm, tx]
        if mode == "no":
            return [mk("Noise oscillator (NO)"), mk("Switch", name="Mode switch"), drv, mpm, tx]
        return [k, m, l, mk("Switched pad (bypass)", name="Switched pad", il=0.5, iip3=40, iip2=70),
                mk("Channel amplifier (fixed gain)", name="Channel amp."), drv, mpm, tx]

    # --- bant / kol geometrisi
    def arms_of(self, b):
        """Bu Filter bank bloğunun kol listesi (kol genişliği/örtüşme bloğun kendi ayarıdır)."""
        w, ov = ARM_OPTS.get(b.get("armsel"), ARM_OPTS[DEFAULT_ARM])
        return make_arms(self.blo, self.bhi, w, ov)

    @property
    def arms(self):
        """İzolasyon sapma tablosu için referans kol listesi: DR zincirindeki ilk Filter bank."""
        bank = next((x for x in getattr(self, "dr", []) if x.type == "manifold"), None)
        return self.arms_of(bank if bank is not None else {})

    def arm_of(self, f):
        arms = self.arms
        for i, a in enumerate(arms):
            if a[0] <= f < a[1]:
                return i
        return len(arms) - 1

    def all_blocks(self):
        out = list(self.common) + list(self.dr) + list(self.jam)
        for k in ("rep", "drfm", "no"):
            out += self.jstore.get(k) or []
        return out

    def reset_arms(self):
        """Band veya kol düzeni değişince: tüm bankların kol seçimini ve izolasyon sapmalarını sıfırla."""
        for b in self.all_blocks():
            if b.type == "manifold":
                b["arms"] = [1] * len(self.arms_of(b))
        self.iso["off"] = [0] * len(self.arms)

    def set_band(self, i):
        blo0, bhi0 = self.blo, self.bhi
        self.cpl["exc"] = round(CPL_EXC * BANDADJ[i]["m"], 2)
        self.band = i
        self.blo, self.bhi = BANDS[i]
        sp = self.bhi - self.blo
        rd = lambda x: round(x * 10) / 10  # noqa: E731
        self.P["f0"] = rd(self.blo + 0.75 * sp)
        for x in self.sigs:
            x["f"] = rd(self.blo + (x["f"] - blo0) / (bhi0 - blo0) * sp)
        self.reset_arms()
        self.band_values(i)
        self.calib_rep()

    def band_values(self, i):
        A = BANDADJ[i]
        for b in self.all_blocks():
            base = PRESETS.get(b.get("pk"))
            if not base:
                continue
            if b.type in ("loss", "limiter", "manifold") and "il" in base:
                b["il"] = round(base["il"] * A["m"], 1)
            if b.type in ("amp", "mixer") and "g" in base:
                x = A["a"].get(b["pk"], (0, 0, 0))
                b["g"] = base["g"] + x[0]
                b["nf"] = base["nf"] + x[1]
                # P1dB'yi çıkış referansına çevirip bant kaymasını uygula, sonra bloğun kendi referansına dön
                op = (base["p1"] if base.get("p1ref", "out") == "out" else base["p1"] + base["g"] - 1) + x[2]
                b["p1"] = op if b.get("p1ref", "out") == "out" else op - b["g"] + 1
                b["iip3"] = base["iip3"] + x[2]
                b["iip2"] = base["iip2"] + x[2]

    def calib_rep(self):
        """Repeater: en kötü durum kazancı = izolasyon − req olacak şekilde kanal amp. kazancını ayarla."""
        from . import engine
        arr = self.jam if self.P["jsrc"] == "rep" else self.jstore.get("rep")
        if not arr:
            return
        amp = next((b for b in arr if b.type == "amp" and str(b.get("pk", "")).startswith("Channel amplifier")), None)
        if not amp:
            return
        keep = self.jam
        self.jam = arr
        keep_src = self.P["jsrc"]
        self.P["jsrc"] = "rep"
        try:
            d = engine.loop_analysis(self)["act"]["mn"] - self.iso["req"]
            amp["g"] = round(amp["g"] + d, 1)
        finally:
            self.jam = keep
            self.P["jsrc"] = keep_src

    def set_jam_source(self, mode):
        self.jstore[self.P["jsrc"]] = self.jam
        self.jam = self.jstore.get(mode) or self.jam_template(mode)
        self.jstore[mode] = None
        self.P["jsrc"] = mode

    # --- FFT
    def fft_block(self):
        return next((b for b in self.dr if b.type == "fft" and b.en), None)

    def _chains(self):
        out = [self.common + self.dr, self.jam] + [v for v in self.jstore.values() if v]
        return out

    def sync_if(self):
        """Mikserin IF merkezi = mikserden sonraki ilk filtrenin merkezi (tek kaynak: IF filtresi)."""
        for ch in self._chains():
            for i, b in enumerate(ch):
                if b.type == "mixer":
                    f = next((x for x in ch[i + 1:] if x.type == "filter"), None)
                    if f is not None:
                        b["lo"]["ifc"] = round((f.f1 + f.f2) / 2, 4)
                    # otomatik/izleyen modlarda panelde de güncel değerler görünsün (eski sabit sayılar kalmasın)
                    from . import engine
                    R, L = engine.lo_range(self, b), b["lo"]
                    if L["follow"]:
                        L["val"] = round(R.cur, 4)
                    if L["rangeAuto"]:
                        L["min"], L["max"] = round(R.lo, 4), round(R.hi, 4)

    def ibw(self):
        """DR anlık bant genişliği (GHz) = DR zincirindeki IF filtresinin genişliği."""
        ch = self.common + self.dr
        m = next((i for i, b in enumerate(ch) if b.type == "mixer" and b.en), None)
        f = next((x for x in ch[m + 1:] if x.type == "filter" and x.en), None) if m is not None else None
        return round(f.f2 - f.f1, 4) if f is not None else 1.0

    def sync_b(self):
        from . import engine
        self.sync_if()
        self.P["bwi"] = self.ibw()
        f = self.fft_block()
        if f:
            self.P["B"] = round(engine.fft_info(self, f)["bw"], 3)

    # --- kayıt
    def to_json(self):
        return json.dumps(dict(P=self.P, sigs=self.sigs, cpl=self.cpl, band=self.band, common=self.common,
                               dr=self.dr, jam=self.jam, side=self.side, jstore=self.jstore, iso=self.iso, uid=self.uid), indent=1)

    @classmethod
    def from_json(cls, s):
        d = json.loads(s)
        D = cls()
        D.band = d["band"]
        D.blo, D.bhi = BANDS[D.band]
        D.P = d["P"]
        D.sigs, D.cpl, D.iso, D.uid = d["sigs"], d["cpl"], d["iso"], d["uid"]
        if "c" in D.cpl:  # eski kayıt: C / fazla kayıp / swap -> 1. ve 2. çıkış bölme değerleri
            c, ex = D.cpl["c"], D.cpl.get("exc", 0.7)
            thru = -10 * math.log10(1 - 10 ** (-c / 10))
            D.cpl = dict(s1=round(c if D.cpl.get("swap") else thru, 2), s2=round(thru if D.cpl.get("swap") else c, 2), exc=ex)

        def conv(arr):
            return None if arr is None else [cls._migrate(Block(x)) for x in arr]
        D.common, D.dr, D.jam = conv(d["common"]), conv(d["dr"]), conv(d["jam"])
        D.jstore = {k: conv(v) for k, v in d["jstore"].items()}
        if d.get("side"):
            D.side = conv(d["side"])
        aw = D.P.pop("armW", None)  # eski kayıt: tasarım düzeyi kol genişliği -> bloğun kendi ayarı
        for b in D.all_blocks():
            if b.type == "manifold":
                if "armsel" not in b:
                    b["armsel"] = next((k for k, v in ARM_OPTS.items() if v[0] == aw), DEFAULT_ARM)
                if len(b.get("arms", [])) != len(D.arms_of(b)):
                    b["arms"] = [1] * len(D.arms_of(b))
        if len(D.iso["off"]) != len(D.arms):
            D.iso["off"] = [0] * len(D.arms)
        D.sync_b()
        return D

    @staticmethod
    def _migrate(b):
        """Eski kayıt biçimlerini genel elemanlara çevir."""
        if b.type == "bandatt":  # kola özel attenuator kaldırıldı: tek adımlı Attenuator
            b.type, b["att"], b["on"] = "atten", 2, False
        if b.type == "atten" and b.get("att", 2) > 6:  # eski AGC adım attenuator'ı -> DSA (ayar = açıksa adım, değilse 0)
            b.type, b["set"], b["rng"], b["step"] = "dsa", (b["att"] if b.get("on") else 0.0), 31.5, 0.5
            b.pop("att"), b.pop("on", None)
        if b.type == "atten":
            b.pop("perarm", None)
            b.pop("attl", None)
            for k in ("iip3p", "iip2p", "p1p"):  # eski ara sürüm: yol bazlı değerler kaldırıldı (anahtarlar ortak)
                b.pop(k, None)
        if b.type in ("adc", "drfm") and "snr" in b:  # eski kayıt: SNR (dB) -> eşdeğer NSD (kuantalama dahil sayılır)
            fs = b.get("fs", 3)
            b["nsd"] = round(-b.pop("snr") - 10 * math.log10(fs * 1e9 / 2), 2)
        if b.type == "cplout":
            b["port"] = {"thru": 1, "cpl": 2}.get(b.get("port"), b.get("port"))
        pk = PK_RENAME.get(b.get("pk"), b.get("pk"))
        b["pk"] = TR_EN.get(pk, pk)
        # eski varsayılan adlar -> genel / İngilizce adlar (kullanıcının verdiği özel adlara dokunulmaz)
        nm = NAME_RENAME.get(b.get("name"), b.get("name"))
        b["name"] = TR_EN.get(nm, nm)
        if b.type in ("atten", "dsa"):  # genel "Attenuator" adı -> işlevine göre ad
            dsa = b.type == "dsa"
            if b["pk"] == "Attenuator":
                b["pk"] = "Digital step attenuator (DSA)" if dsa else "Switched pad (bypass)"
            if b["name"] == "Attenuator":
                b["name"] = "DSA" if dsa else "Switched pad"
        return b
