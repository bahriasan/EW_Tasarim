"""Hesap motoru: cascade (Friis, IIP3/IIP2), ürünler (HD/IM), spur, ADC, repeater döngüsü, DRFM/NO, LO sızıntısı."""
import math

from .model import Block, WINS

INF = float("inf")


def lin(db):
    return 10 ** (db / 10)


def dbl(x):
    return 10 * math.log10(x) if x > 0 else -INF


# ---------------------------------------------------------------- yardımcılar
def lo_of(b, P):
    L = b["lo"]
    if L["follow"]:
        return P["f0"] + L["ifc"] if L["side"] == "high" else P["f0"] - L["ifc"]
    return L["val"]


def cpl_loss(D, port, b=None):
    """Kuplörün 1. veya 2. çıkışındaki toplam kayıp (dB) = ideal bölme kaybı + ortak kayıp.
    Bloğun kendi bölme oranları (own) varsa onlar, yoksa tasarımın genel kuplör değerleri kullanılır."""
    c = b.get("own") if b is not None and b.get("own") else D.cpl
    return (c["s1"] if str(port) in ("1", "thru") else c["s2"]) + c["exc"]


def cpl_other(s):
    """Bir çıkışın bölme kaybı s (dB) ise diğer çıkışınki (güç korunumu)."""
    return -10 * math.log10(1 - 10 ** (-s / 10))


def adc_noise(b, fin):
    """ADC gürültüsü (Nyquist bandında, dBFS): termal (NSD) + kuantalama (bit) + jitter (fin). Sinyal tam ölçek kabul edilir.

    Termal ve kuantalama sinyal seviyesinden bağımsız mutlak dBFS seviyeleridir; jitter sinyale göre dBc verilir
    (SNR_j = -20log(2*pi*f*tj)), tam ölçek sinyalde gürültüsü = -SNR_j (dBFS).
    """
    nyq = 10 * math.log10(b["fs"] * 1e9 / 2)
    th = b["nsd"] + nyq
    qu = -(6.02 * b["n"] + 1.76)
    sj = -20 * math.log10(2 * math.pi * fin * 1e9 * b["jit"] * 1e-15)
    tot = 10 * math.log10(10 ** (th / 10) + 10 ** (qu / 10) + 10 ** (-sj / 10))
    return Block(th=th, qu=qu, sj=sj, jt=-sj, tot=tot, stot=-tot, enob=(-tot - 1.76) / 6.02, nyq=nyq)


def adc_nf(b, fin, B):
    Bz = B * 1e6
    nB = b["pfs"] + adc_noise(b, fin).tot - 10 * math.log10(b["fs"] * 1e9 / 2 / Bz)
    kTB = -174 + 10 * math.log10(Bz)
    return 10 * math.log10(1 + 10 ** ((nB - kTB) / 10))


def alias_images(fs, fb, bw, f_wanted):
    """fb (0..fs/2) frekansına alias olan, ADC analog bant genişliği (bw) içindeki diğer frekanslar (GHz)."""
    out, k = set(), 0
    while k * fs - fb <= bw + 1e-9:
        for fi in (k * fs + fb, k * fs - fb):
            if 1e-9 < fi <= bw + 1e-9 and abs(fi - f_wanted) > 1e-6:
                out.add(round(fi, 9))
        k += 1
    return sorted(out)


def fold_info(b, f, F, W, lastf):
    """ADC girişinde gürültü katlanması.

    Gürültü düz (beyaz) varsayılır ve ADC'nin analog giriş bant genişliğine (bw) kadar uzanır; ADC bunun hepsini
    0..fs/2 aralığına katlar. Banda düşen her ek görüntü frekansı, o frekanstaki gürültüyü ekler.
      F     : ADC önündeki toplam gürültü çarpanı (lineer, kaynak dahil)
      W     : IF'teki son filtreden sonra eklenen (filtrelenmemiş) kısmı
      lastf : o son filtre (f1, f2, rej) ya da None
    Dönüş: F'ye göreli ek gürültü (lineer, F cinsinden), görüntü listesi [(f, bastırma dB)]
    """
    fs, bw = b["fs"], b.get("bw")
    if not b.get("fold", True) or not bw or bw <= fs / 2:
        return 0.0, []
    r = f % fs
    fb = r if r <= fs / 2 else fs - r
    imgs = alias_images(fs, fb, bw, f)
    P = max(F - W, 0.0)
    extra, det = 0.0, []
    for fi in imgs:
        if lastf is None:
            rej = 0.0
        else:
            f1, f2, rj = lastf
            rej = 0.0 if f1 <= fi <= f2 else rj
        extra += P * 10 ** (-rej / 10) + W
        det.append((fi, rej))
    return extra, det


def op1(b):
    """Çıkış P1dB (dBm). Blokta p1ref='in' ise giriş P1dB'sine kazanç eklenir."""
    if b.type in ("amp", "mixer") and b.get("p1ref", "out") == "in":
        return b.p1 + b.g - 1  # OP1dB = IP1dB + G - 1
    return b.p1


PASS_P1 = ("atten", "dsa", "limiter", "loss")  # yarı iletkenli pasifler: P1dB opsiyonel (datasheet'te varsa girilir, girişe göre)


def dsa_set(b):
    """DSA ayarı: adıma yuvarlanır, 0..aralık ile sınırlanır."""
    st = b.get("step") or 0.5
    return min(max(round(b["set"] / st) * st, 0.0), b["rng"])


def has_p1(b):
    """P1dB'si olan (sıkışabilen) blok mu? Aktifler hep; pasiflerde yalnızca p1 girilmişse."""
    return b.type in ("amp", "mixer", "adc", "drfm") or (b.type in PASS_P1 and b.get("p1") is not None)


def ip1(b):
    """Giriş P1dB (dBm)."""
    if b.type in ("amp", "mixer") and b.get("p1ref", "out") == "out":
        return b.p1 - b.g + 1  # IP1dB = OP1dB - G + 1
    return b.p1


def lo_pen(b):
    return max(0, (b.get("lop") if b.get("lop") is not None else 13) - b["lo"]["pw"])


def mix_eff(b):
    if b.type == "amp" and b.en and b.get("byp"):  # LNA bypass modu: kazanç yerine bypass yolu (anahtarlar + pad)
        c = Block(b)
        c.update(p1n=ip1(b), g=-b.get("bl", 1.0), nf=b.get("bl", 1.0), p1=b.get("bp1", 25.0), p1ref="in",
                 iip3=b.get("biip3", 35.0), iip2=b.get("biip2", 65.0))
        return c
    if b.type != "mixer" or not b.en:
        return b
    pen = lo_pen(b)
    if pen <= 0:
        return b
    c = Block(b)
    c.update(g=b.g - 0.5 * pen, nf=b.nf + 0.5 * pen,
             p1=b.p1 - (0.5 * pen if b.get("p1ref", "out") == "in" else pen),  # giriş referansında OP1dB −pen ile eşdeğer
             iip3=b.iip3 - pen, iip2=b.iip2 - pen,
             spur=[[v if (mi == 0 and n == 1) else v - pen for n, v in enumerate(row)]
                   for mi, row in enumerate(b["spur"])])
    return c


def gain_at(D, b, f):
    if not b.en:
        return 0.0
    t = b.type
    if t in ("amp", "mixer"):
        return b.g
    if t == "cplout":
        return -cpl_loss(D, b.port, b)
    if t in ("adc", "src"):
        return 0.0
    if t == "drfm":
        return b.gain
    if t in ("loss", "limiter"):
        return -b.il
    if t == "atten":
        return -(b.il + (b.att if b.on else 0))
    if t == "dsa":
        return -(b.il + dsa_set(b))
    if t == "filter":
        return -(b.il + (0 if b.f1 <= f <= b.f2 else b.rej))
    if t == "manifold":
        ft = D.tune_f if D.tune_f is not None else D.P["f0"]
        arms = D.arms_of(b)
        n = len(arms)
        inb = any(f >= arms[i][0] and (f < arms[i][1] or (i == n - 1 and f <= arms[i][1]))
                  for i in open_idx(D, b, ft))
        return -(b.il + (0 if inb else b.rej))
    return 0.0


def open_idx(D, b, ft):
    """Açık kolların indeksleri. Manuelde seçili kollar. Otomatikte anlık bandı örtmeye yetecek en az kol:
    bandı tamamen içeren kol varsa o (örtüşme bunun için var; birden fazlaysa merkezi ft'ye en yakın),
    yoksa bandı en çok örten kol ve kalan kısmı örtecek komşular."""
    arms = D.arms_of(b)
    if not b.auto:
        return [i for i in range(len(arms)) if i < len(b.arms) and b.arms[i]]
    bw = D.ibw()
    lo, hi = max(ft - bw / 2, arms[0][0]), min(ft + bw / 2, arms[-1][1])  # bant sınırına kırp
    cen = lambda i: abs((arms[i][0] + arms[i][1]) / 2 - ft)  # noqa: E731
    full = [i for i, a in enumerate(arms) if a[0] <= lo + 1e-9 and a[1] >= hi - 1e-9]
    if full:
        return [min(full, key=cen)]
    chosen, a0 = [], lo
    while a0 < hi - 1e-9:
        cand = [i for i, a in enumerate(arms) if a[0] <= a0 + 1e-9 and a[1] > a0 + 1e-9 and i not in chosen]
        if not cand:
            break
        i = max(cand, key=lambda k: (arms[k][1], -cen(k)))  # a0'dan en ileriye uzanan kol
        chosen.append(i)
        a0 = arms[i][1]
    return sorted(chosen)


def open_ranges(D, b):
    arms = D.arms_of(b)
    out = []
    for i in open_idx(D, b, D.P["f0"]):
        a = arms[i]
        if out and a[0] <= out[-1][1] + 1e-9:
            out[-1][1] = max(out[-1][1], a[1])
        else:
            out.append([a[0], a[1]])
    return out


def fft_info(D, b):
    adc = next((x for x in D.dr if x.type == "adc" and x.en), None)
    fs = adc.fs if adc else 3
    enbw = WINS[b.win][1]
    binw = fs * 1e3 / b.N
    return dict(fs=fs, enbw=enbw, bin=binw, bw=binw * enbw, bins=D.ibw() * 1e3 / binw)


def chain_of(D, view):
    if view == "dr":
        c = D.common + D.dr
    else:
        c = list(D.jam) if D.P["jsrc"] == "no" else D.common + D.jam
    return [mix_eff(b) for b in c]


# ---------------------------------------------------------------- cascade
def cascade(D, chain, P):
    G, F, inv3, inv2, inv1, f = 0.0, 1.0, 0.0, 0.0, 0.0, P["f0"]
    rows = []
    W, lastf = 1.0, None  # gürültü katlanması için: filtrelenmemiş gürültü payı, IF'teki son filtre
    mixer_last = max((i for i, x in enumerate(chain) if x.en and x.type == "mixer"), default=-1)
    for idx, b in enumerate(chain):
        g = gain_at(D, b, f)
        nf = 0.0
        fold = None
        if b.en:
            if b.type in ("amp", "mixer"):
                nf = b.nf
            elif b.type in ("adc", "drfm"):
                nf = nfb = adc_nf(b, f, P["B"])
                extra, imgs = fold_info(b, f, F, W, lastf)
                if extra > 0:
                    nf = dbl(lin(nfb) + extra * lin(G))  # katlanan gürültü ADC'nin etkin NF'ine eklenir
                fold = Block(nfb=nfb, nfe=nf, pen=nf - nfb, rel=extra / F, imgs=imgs, lastf=lastf)
            elif b.type == "src":
                nf = 0
            else:
                nf = max(0, -g)
        c = (lin(nf) - 1) / lin(G)
        F += c
        if b.en:
            if b.type == "mixer":
                W, lastf = F, None  # mikser çıkışında yukarı akıştaki gürültünün tamamı filtrelenmemiş
            elif b.type == "filter" and idx > mixer_last:
                W, lastf = 0.0, (b.f1, b.f2, b.rej)
            else:
                W += c
        if b.en:
            inv3 += lin(-(b.iip3 - G))
            inv2 += 10 ** (-(b.iip2 - G) / 20)
            if has_p1(b):
                inv1 += lin(-(ip1(b) - G))  # blok girişi -> zincir girişi: önündeki kazanç çıkarılır
        rows.append(Block(g=g, Gprev=G, Gc=G + g, NFc=dbl(F), f=f, I3c=-dbl(inv3) if inv3 > 0 else INF,
                         P1c=-dbl(inv1) if inv1 > 0 else INF,
                         I2c=-20 * math.log10(inv2) if inv2 > 0 else INF,
                         iip2r=(b.iip2 - G) if (b.en and b.get("iip2") is not None) else INF,
                         # RTI (referred to input): bloğun kendi değerinin zincir girişine (anten portu) indirgenmiş hâli
                         ip1r=(ip1(b) - G) if (b.en and has_p1(b)) else INF,
                         iip3r=(b.iip3 - G) if (b.en and b.get("iip3") is not None) else INF, fold=fold))
        G += g
        if b.en and b.type == "mixer":
            f = abs(f - lo_of(b, P))
        if b.en and b.type == "drfm":
            f = P["f0"]
    return Block(G=G, NF=dbl(F), IIP3=-dbl(inv3), IIP2=-20 * math.log10(inv2) if inv2 > 0 else INF,
                 P1=-dbl(inv1) if inv1 > 0 else INF, rows=rows)


def probe_at(D, A, ci):
    """Ölçücü: zincirin ci. bloğunun ÇIKIŞINDAKİ okuma (hesabı etkilemez).
    sig: en güçlü sinyalin seviyesi (dBm), noise: P["B"] bandındaki gürültü gücü (dBm) = kTB + ΣNF + ΣG."""
    r = A.cas.rows[ci]
    sig = A.t0.pout[ci]
    noise = -174 + 10 * math.log10(D.P["B"] * 1e6) + r.NFc + r.Gc
    return Block(sig=sig, noise=noise, snr=sig - noise, B=D.P["B"])


def tone(D, cb, P, f, p0):
    fin, pin, pout, gl, lim = [], [], [], [], []
    fc, p, extra = f, p0, 0.0
    for b in cb:
        fin.append(fc)
        pin.append(p)
        gk = gain_at(D, b, fc)
        pl = p + gk
        po = pl
        l = False
        if b.en and b.type == "limiter" and pl > b.leak:
            po = b.leak + 0.05 * (pl - b.leak)
            l = True
            extra += pl - po
        if b.en and b.type in ("amp", "mixer") and po > op1(b) + 2:
            po = op1(b) + 2
        if b.en and b.type == "src":
            po = b.pout
        if b.en and b.type == "drfm" and b.mode == "max":
            po = b.dac
        gl.append(gk)
        pout.append(po)
        lim.append(l)
        p = po
        if b.en and b.type == "mixer":
            fc = abs(fc - lo_of(b, P))
        if b.en and b.type == "drfm":
            fc = f
    return Block(fin=fin, pin=pin, pout=pout, g=gl, lim=lim, extra=extra, end=p)


def gains_for(D, cb, P, frf):
    fc = frf
    out = []
    for b in cb:
        g = gain_at(D, b, fc)
        if b.en and b.type == "mixer":
            fc = abs(fc - lo_of(b, P))
        if b.en and b.type == "drfm":
            fc = frf
        out.append(g)
    return out


ERP_TO_EIRP = 2.15  # dB: ERP yarım dalga dipole'e göre, EIRP izotropik antene göre


def fspl_db(f_ghz, d_km):
    """Serbest uzay yolu kaybı: 32.44 + 20log(f_MHz) + 20log(d_km)."""
    return 32.44 + 20 * math.log10(f_ghz * 1e3) + 20 * math.log10(max(d_km, 1e-9))


def link_info(x):
    """Link modundaki sinyal için: EIRP, yol kaybı, antene (izotropik) ulaşan güç."""
    eirp = x["erp"] + ERP_TO_EIRP
    loss = fspl_db(x["f"], x["dist"])
    extra = x.get("loss", 0.0)
    return Block(eirp=eirp, fspl=loss, extra=extra, prx=eirp - loss - extra)


def sig_p(x):
    """Sinyalin antenden önceki gücü (dBm): doğrudan seviye ya da range denkleminden."""
    if x.get("mode") == "link" and x["f"] > 0:
        return link_info(x).prx
    return x["p"]


def sig_list(D):
    """Giriş sinyalleri antenden ÖNCE tanımlıdır; zincire RX anten kazancı eklenmiş (port) seviyeleriyle girer."""
    g = D.P.get("grx") or 0
    l = [Block(name=f"S{x['id']}", f=x["f"], p=sig_p(x) + g) for x in D.sigs if x["en"] and x["f"] > 0]
    return l or [Block(name="—", f=D.P["f0"], p=-150)]


def p_ref(D):
    return max(x.p for x in sig_list(D))


def prods(D, chain, P, Pi, att=None):
    cb = []
    for b in chain:
        if b.type == "atten" and att is not None:
            b = Block(b)
            b["on"] = att
        cb.append(b)
    n = len(cb)
    L = sig_list(D)
    sh = Pi - p_ref(D)
    T = [tone(D, cb, P, x.f, x.p + sh) for x in L]
    ri = 0
    for i, x in enumerate(L):
        if x.p > L[ri].p:
            ri = i
    t1 = T[ri]
    mix = next((i for i, b in enumerate(cb) if b.en and b.type == "mixer"), -1)
    pre = n if mix < 0 else mix
    lst = []

    def add(name, frf, kind, gen):
        if not frf > 0:
            return
        gs = gains_for(D, cb, P, frf)
        total = sum(gs)
        per = []
        s = 0.0
        for k in range(n):
            b = cb[k]
            v = -INF
            if b.en and b.type != "mixer":
                v = gen(k, b)
            if v > -INF:
                x = v + sum(gs[k + 1:])
                per.append(x)
                s += lin(x)
            else:
                per.append(-INF)
        tot = dbl(s) if s > 0 else -INF
        lst.append(Block(name=name, frf=frf, kind=kind, tot=tot, ref=tot - total, per=per, total=total,
                         inband=abs(frf - P["f0"]) <= P["bwi"] / 2))

    for i, x in enumerate(L):
        t = T[i]
        add(f"HD2 (2·{x.name})", 2 * x.f, "hd2",
            lambda k, b, t=t: 2 * t.pin[k] - (b.iip2 + 6) + t.g[k] if k < pre else -INF)
        add(f"HD3 (3·{x.name})", 3 * x.f, "hd3",
            lambda k, b, t=t: 3 * t.pin[k] - 2 * (b.iip3 + 4.77) + t.g[k] if k < pre else -INF)
    for i in range(len(L)):
        for j in range(i + 1, len(L)):
            A, B, ta, tb = L[i], L[j], T[i], T[j]
            add(f"IM3 (2·{A.name}−{B.name})", 2 * A.f - B.f, "im3",
                lambda k, b, ta=ta, tb=tb: 2 * ta.pin[k] + tb.pin[k] - 2 * b.iip3 + ta.g[k])
            add(f"IM3 (2·{B.name}−{A.name})", 2 * B.f - A.f, "im3",
                lambda k, b, ta=ta, tb=tb: 2 * tb.pin[k] + ta.pin[k] - 2 * b.iip3 + tb.g[k])
            add(f"IM2 ({A.name}+{B.name})", A.f + B.f, "im2",
                lambda k, b, ta=ta, tb=tb: ta.pin[k] + tb.pin[k] - b.iip2 + ta.g[k] if k < pre else -INF)
            add(f"IM2 (|{B.name}−{A.name}|)", abs(B.f - A.f), "im2d",
                lambda k, b, ta=ta, tb=tb: ta.pin[k] + tb.pin[k] - b.iip2 + ta.g[k] if k < pre else -INF)
    tot_pin = [dbl(sum(lin(t.pin[k]) for t in T)) for k in range(n)]
    heads = []
    for k, b in enumerate(cb):
        if not b.en or not has_p1(b):
            heads.append(None)
            continue
        ref = "pin" if b.type in ("drfm",) + PASS_P1 else "pout"
        pt = dbl(sum(lin(t[ref][k]) for t in T))
        heads.append((ip1(b) if b.type in PASS_P1 else op1(b)) - pt)
    return Block(t1=t1, T=T, L=L, totPin=tot_pin, list=lst, heads=heads, extra=max(t.extra for t in T), mix=mix)


def spur_info(D, chain, P, run, cas):
    mi = next((i for i, b in enumerate(chain) if b.en and b.type == "mixer"), -1)
    if mi < 0:
        return None
    b = chain[mi]
    LO = lo_of(b, P)
    IFc = abs(P["f0"] - LO)
    bw = P["bwi"]
    Sup = lambda m, nn: 0 if (m == 1 and nn == 1) else b["spur"][m - 1][nn]  # noqa: E731
    win = []
    for m in range(1, 6):
        for nn in range(0, 6):
            for s in (1, -1):
                fr = (nn * LO + s * IFc) / m
                if fr < D.blo - 0.5 or fr > D.bhi + 0.5:
                    continue
                des = m == 1 and nn == 1 and abs(fr - P["f0"]) < 0.01
                img = m == 1 and nn == 1 and not des
                win.append(Block(m=m, nn=nn, fr=fr, half=bw / (2 * m), sup=Sup(m, nn),
                                 tag="istenen" if des else ("görüntü (image)" if img else "")))
    win.sort(key=lambda w: w.fr)
    G0m = cas.rows[mi - 1].Gc if mi > 0 else 0
    hits = []
    for i, x in enumerate(run.L):
        t = run.T[i]
        Pm = t.pin[mi]
        for m in range(1, 6):
            for nn in range(0, 6):
                ifv = abs(m * x.f - nn * LO)
                if abs(ifv - IFc) > bw / 2:
                    continue
                if m == 1 and nn == 1 and abs(x.f - P["f0"]) <= bw / 2:
                    continue
                ref = Pm - G0m - Sup(m, nn) - (m - 1) * (Pm + 10)
                hits.append(Block(tone=x.name, f=x.f, m=m, nn=nn, ifv=ifv, Pm=Pm, sup=Sup(m, nn), ref=ref))
    return Block(mi=mi, b=b, LO=LO, IFc=IFc, win=win, hits=hits)


def tap_index(chain):
    """Detektöre bağlı kuplörün ve ondan sonraki ilk amplifikatörün (LNA) zincirdeki indeksleri."""
    ti = next((i for i, b in enumerate(chain) if b.en and b.type == "cplout" and b.get("tap")), -1)
    li = next((i for i in range(ti + 1, len(chain)) if chain[i].en and chain[i].type == "amp"), -1) if ti >= 0 else -1
    return ti, li


def auto_info(D, chain):
    """Komparatör LNA bypass'ını kendisi seçiyorsa: LNA'lı ve bypass'lı iki zincir + eşik."""
    ti, li = tap_index(chain)
    det, cmp_ = D.side
    if li < 0 or not (det.en and cmp_.en and cmp_.get("auto")):
        return None
    orig = next((x for x in D.common + D.dr if x.id == chain[li].id), None)
    if orig is None:
        return None
    out = []
    for v in (False, True):
        c = Block(orig)
        c["byp"] = v
        k = list(chain)
        k[li] = mix_eff(c)
        out.append(k)
    return Block(cn=out[0], cb=out[1], li=li, thr=cmp_.thr)


def detector_info(D, chain, run, au):
    """Kuplör (2. çıkış) → dedektör → komparatör: seviyeler, eşik, histerezis, marjlar ve bypass durumu."""
    ti, li = tap_index(chain)
    det, cmp_ = D.side
    if li < 0 or not (det.en and cmp_.en):
        return None
    l = chain[li]
    lna_in, tap_in = run.totPin[li], run.totPin[ti]
    loss2 = cpl_loss(D, 1, chain[ti])  # dedektör kuplörün 1. çıkışında
    off = tap_in - lna_in - loss2  # LNA girişi seviyesini dedektör girişine çevirir
    thr, hys = cmp_.thr, cmp_.hys
    p1 = l.get("p1n") if l.get("byp") else ip1(l)
    return Block(ti=ti, li=li, lna_in=lna_in, det=tap_in - loss2, thr=thr, thr_det=thr + off, rel=thr - hys,
                 rel_det=thr - hys + off, cpl=loss2, dlo=det.dlo, dhi=det.dhi, trip=lna_in > thr,
                 byp=bool(l.get("byp")), auto=au is not None, dmarg=(thr - hys + off) - det.dlo,
                 p1=p1, pmarg=p1 - thr, head=p1 - lna_in)


def analyse(D, view):
    D.sync_if()
    D.P["bwi"] = D.ibw()
    P = D.P
    chain = chain_of(D, view)
    au = auto_info(D, chain) if view == "dr" else None
    if au:  # komparatör anlık sinyal gücüne göre LNA bypass'ını kendisi seçer
        chain = au.cb if prods(D, au.cn, P, p_ref(D)).totPin[au.li] > au.thr else au.cn
    cas = cascade(D, chain, P)
    N = -174 + 10 * math.log10(P["B"] * 1e6) + cas.NF
    MDS = N + P["snr"]
    if au:
        kb = -174 + 10 * math.log10(P["B"] * 1e6) + P["snr"]
        mds_v = {False: kb + cascade(D, au.cn, P).NF, True: kb + cascade(D, au.cb, P).NF}
    run = prods(D, chain, P, p_ref(D))
    cand = sorted([x for x in sig_list(D) if abs(x.f - P["f0"]) <= P["bwi"] / 2], key=lambda x: -x.p)
    pas = cand[0] if cand else None
    if pas:
        t0 = tone(D, chain, P, pas.f, pas.p)
        pass_name = f"{pas.name} ({pas.f} GHz)"
    else:
        nan = float("nan")
        t0 = Block(pin=[nan] * len(chain), pout=[nan] * len(chain), end=nan)
        pass_name = None
    sfdr3 = (2 / 3) * (cas.IIP3 - N)
    sfdr2 = 0.5 * (cas.IIP2 - N)
    sweep = []
    pLim = pCmp = pGh = pByp = None
    gh_name = ""
    cmp_name = ""
    for x in range(-90, 21):
        ch, mds0 = chain, MDS
        if au:
            r = prods(D, au.cn, P, x)
            if r.totPin[au.li] > au.thr:
                ch, mds0 = au.cb, mds_v[True]
                r = prods(D, ch, P, x)
                if pByp is None:
                    pByp = x
            else:
                ch, mds0 = au.cn, mds_v[False]
        else:
            r = prods(D, chain, P, x)
        lim = any(any(t.lim) for t in r.T)
        cmp_ = any(h is not None and h < 0 for h in r.heads)
        m = mds0 + r.extra
        if lim and pLim is None:
            pLim = x
        if cmp_ and pCmp is None:
            pCmp = x
            cmp_name = ", ".join(ch[i].name for i, h in enumerate(r.heads) if h is not None and h < 0)
        bad = [q for q in r.list if q.inband and q.ref > m]
        if bad and pGh is None:
            pGh = x
            gh_name = ", ".join(q.name for q in bad)
        g = lambda k: next((q.ref for q in r.list if q.kind == k), -INF)  # noqa: E731
        im3 = max([z.ref for z in r.list if z.kind == "im3"], default=-INF)
        sweep.append(Block(x=x, hd2=g("hd2"), hd3=g("hd3"), im3=im3, im2=g("im2"), m=m))
    spur = spur_info(D, chain, P, run, cas)
    det = detector_info(D, chain, run, au) if view == "dr" else None
    adc = None
    ai = next((i for i, b in enumerate(chain) if b.en and b.type in ("adc", "drfm")), -1)
    if ai >= 0:
        b = chain[ai]
        row = cas.rows[ai]
        prev = cas.rows[ai - 1] if ai > 0 else Block(Gc=0, NFc=0)
        Bz = P["B"] * 1e6
        kTB = -174 + 10 * math.log10(Bz)
        an = adc_noise(b, row.f)
        sjit, stot = an.sj, an.stot
        nB = b.pfs + an.tot - 10 * math.log10(b.fs * 1e9 / 2 / Bz)
        nChain = kTB + prev.NFc + prev.Gc
        if row.fold is not None:
            nChain += 10 * math.log10(1 + row.fold.rel)  # katlanan gürültü de zincir gürültüsüne dahil
        adc = Block(idx=ai, b=b, fin=row.f, sjit=sjit, stot=stot, enob=an.enob, an=an, nB=nB, nChain=nChain,
                    margin=nChain - nB, dNF=cas.NF - prev.NFc, Gb=prev.Gc, fsRef=b.pfs - prev.Gc,
                    spurRef=b.pfs - b.fixed - prev.Gc, drAdc=(b.pfs - prev.Gc) - MDS,
                    nyq=int(row.f // (b.fs / 2)) + 1, level=run.totPin[ai], head=run.heads[ai], fold=row.fold)
    return Block(view=view, chain=chain, cas=cas, N=N, MDS=MDS, MDSeff=MDS + run.extra, run=run, t0=t0,
                 passName=pass_name, sfdr3=sfdr3, sfdr2=sfdr2, sweep=sweep, pLim=pLim, pCmp=pCmp, pGh=pGh,
                 ghName=gh_name, cmpName=cmp_name, spur=spur, det=det, pByp=pByp, adc=adc, DR=(pCmp - 1 - MDS) if pCmp is not None else None)


# ---------------------------------------------------------------- repeater döngüsü / DRFM / NO
def loop_analysis(D, n=240):
    chain = chain_of(D, "jam")
    P, I = D.P, D.iso
    pts = []
    ga = (P["gtx"] or 0) + (P["grx"] or 0)
    for k in range(n + 1):
        f = D.blo + k * (D.bhi - D.blo) / n
        D.tune_f = f
        G = sum(gains_for(D, chain, P, f))
        D.tune_f = None
        pts.append(Block(f=f, G=G, Gw=G + I["drift"] + I["ripple"] + ga, off=I["off"][D.arm_of(f)]))

    def margin(tx, rx):
        mn, fm = INF, D.blo
        for p in pts:
            m = I["m"][tx][rx] + p.off - p.Gw
            if m < mn:
                mn, fm = m, p.f
        return Block(mn=mn, fm=fm)

    mat = [[margin(tx, rx) for rx in range(3)] for tx in range(3)]
    return Block(pts=pts, mat=mat, act=mat[I["tx"]][I["rx"]])


def jam_extra(D, loop):
    P, I, src = D.P, D.iso, D.P["jsrc"]
    if src == "rep":
        return None
    chain = chain_of(D, "jam")
    t = tone(D, chain, P, P["f0"], I["pr"] if src == "drfm" else -60)
    if src == "no":
        return Block(ptx=t.end, t=t)
    ai = next((i for i, b in enumerate(chain) if b.en and b.type == "drfm"), -1)
    gb = sum(gains_for(D, chain, P, P["f0"])[:ai]) if ai >= 0 else 0
    b = chain[ai] if ai >= 0 else None
    mn, fm, iso_min = INF, D.blo, 0
    ga = (P["gtx"] or 0) + (P["grx"] or 0)
    for p in loop.pts:
        iso = I["m"][I["tx"]][I["rx"]] + p.off + I["gate"] - ga
        m = I["pr"] - (t.end - iso)
        if m < mn:
            mn, fm, iso_min = m, p.f, iso
    return Block(mn=mn, fm=fm, ptx=t.end, isoMin=iso_min, gb=gb, b=b, adcLvl=t.end - iso_min + gb,
                 head=(b.pfs - (t.end - iso_min + gb)) if b else None, rxPr=I["pr"] + gb)


def tx_output(D, A, jd):
    """Jammer kolu çıkış gücü, EIRP ve maksimum güç."""
    chain = A.chain
    mi = -1
    for i, b in enumerate(chain):
        if b.en and b.type == "amp":
            mi = i
    pmax = None
    if mi >= 0:
        pmax = op1(chain[mi])
        for i in range(mi + 1, len(chain)):
            if chain[i].en:
                pmax += gain_at(D, chain[i], D.P["f0"])
    po = jd.ptx if (D.P["jsrc"] == "no" and jd) else (A.t0.end if math.isfinite(A.t0.end) else None)
    g = D.P["gtx"]
    return Block(pout=po, eirp=None if po is None else po + g, pmax=pmax, eirp_max=None if pmax is None else pmax + g)


# ---------------------------------------------------------------- LO
def lo_range(D, b):
    L = b["lo"]
    sg = 1 if L["side"] == "high" else -1
    lo = D.blo + sg * L["ifc"] if L["rangeAuto"] else L["min"]
    hi = D.bhi + sg * L["ifc"] if L["rangeAuto"] else L["max"]
    cur = lo_of(b, D.P)
    return Block(lo=lo, hi=hi, cur=cur, img=2 * cur - D.P["f0"], ifa=abs(D.P["f0"] - cur),
                 ok=lo - 1e-9 <= cur <= hi + 1e-9)


def lo_leak(D, b):
    view = "dr" if any(x.id == b.id for x in D.dr) else "jam"
    chain = chain_of(D, view)
    mi = next((i for i, x in enumerate(chain) if x.id == b.id), -1)
    if mi < 0:
        return None
    R = lo_range(D, b)
    fl, pw = R.cur, b["lo"]["pw"]
    back = 0.0
    for x in chain[:mi]:
        if not x.en:
            continue
        back += -(x.get("riso") if x.get("riso") is not None else 20) if x.type == "amp" else min(0, gain_at(D, x, fl))
    lkRF = b.get("lkRF", 25)
    lkIF = b.get("lkIF", 20)
    to_ant = pw - lkRF + back
    fwd, adc = 0.0, None
    st = []
    lv = pw - lkIF
    for x in chain[mi + 1:]:
        if not x.en:
            continue
        if x.type in ("adc", "drfm"):
            adc = x
            st.append(Block(name=x.name, pin=lv, pout=lv, mg=x.pfs - lv, fs=True))
            break
        g = x.g if x.type in ("amp", "mixer") else gain_at(D, x, fl)
        po = lv + g
        st.append(Block(name=x.name, pin=lv, pout=po, mg=(op1(x) - po) if x.type in ("amp", "mixer") else None))
        lv = po
        fwd += g
    return Block(view=view, fl=fl, toAnt=to_ant, atIF=pw - lkIF + fwd, adc=adc,
                 inband=D.blo <= fl <= D.bhi, back=back, fwd=fwd, st=st)


# ---------------------------------------------------------------- gain-step testi
def gain_step(D, A):
    chain, P = A.chain, D.P
    att = next((b for b in chain if b.type == "atten" and b.en), None)
    if not att:
        return None
    off = prods(D, chain, P, p_ref(D), False)
    on = prods(D, chain, P, p_ref(D), True)
    d1 = off.t1.end - on.t1.end
    idx = chain.index(att)
    fa = next((i for i, b in enumerate(chain) if b.type == "amp" and b.en), -1)
    before = fa < 0 or idx < fa
    pairs = [(a, b) for a, b in zip(off.list, on.list) if math.isfinite(a.tot) and math.isfinite(b.tot)]
    hd2 = next((z for z in pairs if z[0].kind == "hd2"), None)
    hd3 = next((z for z in pairs if z[0].kind in ("hd3", "im3")), None)
    d2 = hd2[0].tot - hd2[1].tot if hd2 else float("nan")
    d3 = hd3[0].tot - hd3[1].tot if hd3 else float("nan")
    ok2 = math.isfinite(d2) and d2 > 1.6 * d1  # 2. derece ~2x
    ok3 = math.isfinite(d3) and d3 > 2.4 * d1  # 3. derece ~3x
    ok = ok2 or ok3
    return Block(att=att, before=before, d1=d1, rows=[(a.name, a.tot - b.tot) for a, b in pairs], ok=ok, ok2=ok2, ok3=ok3)
