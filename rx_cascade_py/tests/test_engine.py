"""HTML aracındaki (referans) değerlerle karşılaştırma."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from rxcascade.model import Design  # noqa: E402
from rxcascade import engine as E  # noqa: E402


def approx(a, b, tol=0.06):
    assert abs(a - b) <= tol, f"{a} != {b}"


def test_adc_noise_sources():
    """Elle hesaplanan örnek: 14 bit, 3 GSPS, NSD -152 dBFS/Hz, 75 fs, fin 2,25 GHz, tam ölçek sinyal."""
    from rxcascade.model import Block
    b = Block(fs=3, n=14, nsd=-152, jit=75)
    a = E.adc_noise(b, 2.25)
    approx(a.th, -60.24)
    approx(a.qu, -86.04)
    approx(a.jt, -59.49)
    approx(a.tot, -56.84)
    approx(a.tot - 10 * math.log10(1.5e9 / 8.789e6), -79.16)  # 8,789 MHz bantta


def test_switched_attenuator_paths():
    """Anahtarlı attenuator: bypass kaybı il, pad yolu kaybı il+att; IIP3/IIP2/IP1dB (anahtarlar) ortak."""
    D = Design()
    at = next(b for b in D.dr if b.type == "atten")
    at.update(il=1.0, att=2, on=False)
    off = E.analyse(D, "dr")
    at["on"] = True
    on = E.analyse(D, "dr")
    approx(on.cas.G - off.cas.G, -2.0)
    assert on.cas.NF > off.cas.NF  # pad yolu NF'i yükseltir
    g = E.gain_step(D, off)
    assert g is not None and g.d1 > 0


def test_lna_detector_and_bypass():
    D = Design()
    cp = next(b for b in D.dr[1:] if b.type == "cplout")
    lna = next(b for b in D.dr if b.name == "LNA")
    assert cp.get("tap") and lna.get("bypath")
    approx(E.cpl_loss(D, 1, cp), 10.7)  # 1. çıkış: dedektör
    approx(E.cpl_loss(D, 2, cp), 1.16)  # 2. çıkış: LNA'ya devam eden ana yol
    approx(E.cpl_loss(D, 1), D.cpl["s1"] + D.cpl["exc"])  # genel kuplör ayrı kalır
    A = E.analyse(D, "dr")
    d = A.det
    assert d is not None and d.thr == -6 and d.dlo == -50 and d.auto
    approx(d.thr_det, -6 + 1.16 - 10.7)
    approx(d.rel, -8.0)
    approx(d.p1, -4.0)
    approx(d.pmarg, 2.0)
    assert not d.trip and not d.byp and A.pByp is not None
    nf0 = A.cas.NF
    D.sigs[0]["p"] = -3.0  # LNA girişi eşiğin üstüne çıkar -> komparatör bypass'ı kendisi seçer
    A2 = E.analyse(D, "dr")
    assert A2.det.trip and A2.det.byp and A2.cas.NF > nf0 + 10
    assert A2.pByp is not None and -6 <= A2.pByp - D.P["grx"] <= -3
    D.side[1]["auto"] = False  # otomatik kapalı: elle bypass
    D.sigs[0]["p"] = -70.0
    lna["byp"] = True
    A3 = E.analyse(D, "dr")
    assert A3.det.byp and not A3.det.auto
    approx(E.mix_eff(lna).g, -1.0)
    approx(E.mix_eff(lna).nf, 1.0)
    D2 = Design.from_json(D.to_json())  # kayıt: yan kol ve kuplör oranları korunur
    assert D2.side[1]["thr"] == -6 and next(b for b in D2.dr if b.get("tap")).own["s1"] == 10.0


def test_dsa():
    """Dijital step attenuator: kayıp = 0 dB durumu kaybı + ayar (adıma yuvarlanır, aralıkla sınırlanır)."""
    import json
    D = Design()
    d = next(b for b in D.dr if b.type == "dsa")
    approx(E.gain_at(D, d, 15), -1.0)  # ayar 0
    d["set"] = 10.2
    approx(E.gain_at(D, d, 15), -(1.0 + 10.0))  # 0,5 dB adıma yuvarlanır
    d["set"] = 40
    approx(E.gain_at(D, d, 15), -(1.0 + 31.5))  # aralık dışı sınırlanır
    d["set"] = 0
    # eski kayıt: AGC adım attenuator'ı (att=24, açık) -> DSA, ayar 24
    o = json.loads(D.to_json())
    for b in o["dr"]:
        if b["type"] == "dsa":
            b.update(type="atten", att=24, on=True, name="Attenuator", pk="Attenuator")
            for k in ("set", "rng", "step"):
                b.pop(k)
    n = Design.from_json(json.dumps(o))
    x = next(b for b in n.dr if b.type == "dsa")
    approx(x.set, 24, 0.001)
    assert x.name == "DSA" and x.pk == "Digital step attenuator (DSA)"


def test_dr_defaults():
    D = Design()
    A = E.analyse(D, "dr")
    approx(A.cas.NF, 12.38)  # AGC attenuator (kapalı, 1 dB ekleme kaybı) dahil; IF merkezi 2,25 GHz (jitter 2 GHz'e göre biraz yüksek)
    approx(A.cas.G, 25.58)
    approx(D.P["B"], 8.789, 0.001)
    approx(A.MDS, -82.18)
    approx(A.cas.IIP3, 2.5, 0.1)
    approx(A.t0.end, -38.42)  # -70 dBm antenden önce + 6 dBi RX anten
    approx(A.MDS + A.cas.G, -56.59)


def test_repeater_loop_every_band():
    D = Design()
    for i in (0, 1, 2, 0):
        D.set_band(i)
        L = E.loop_analysis(D)
        approx(L.act.mn, 10.0, 0.06)
        approx(E.analyse(D, "jam").cas.G, 53.0, 0.06)
        approx(max(p.Gw for p in L.pts), 70.0, 0.06)


def test_jammer_outputs():
    D = Design()
    A = E.analyse(D, "jam")
    t = E.tx_output(D, A, None)
    approx(t.pout, -11.0)
    approx(t.pmax, 47.0)
    D.set_jam_source("drfm")
    jd = E.jam_extra(D, E.loop_analysis(D))
    assert jd.ptx > 40
    D.set_jam_source("no")
    jd = E.jam_extra(D, E.loop_analysis(D))
    approx(jd.ptx, 40.5, 0.5)


def test_lo_leak_values():
    D = Design()
    mx = next(b for b in D.dr if b.type == "mixer")
    lk = E.lo_leak(D, mx)
    approx(lk.atIF - 0, lk.atIF)
    stages = {s.name: s for s in lk.st}
    approx(stages["IF amplifier"].mg, 50.5, 0.1)
    approx(lk.st[-1].pin, -75.5, 0.1)


def test_range_equation():
    D = Design()
    D.sigs[0].update(mode="link", erp=60.0, dist=10.0, f=15.0)
    approx(E.fspl_db(15, 10), 135.96, 0.02)
    approx(E.sig_p(D.sigs[0]), 60 + 2.15 - 135.96, 0.02)
    A = E.analyse(D, "dr")
    approx(A.t0.pin[0], E.sig_p(D.sigs[0]) + 6, 0.05)
    D.sigs[0]["dist"] = 20.0  # mesafe 2 kat -> 6 dB
    approx(E.sig_p(D.sigs[0]), 60 + 2.15 - 135.96 - 6.02, 0.02)


def test_fft_bw():
    D = Design()
    f = D.fft_block()
    f["N"] = 4096
    D.sync_b()
    approx(D.P["B"], 1.099, 0.001)


def test_json_roundtrip():
    D = Design()
    D2 = Design.from_json(D.to_json())
    approx(E.analyse(D2, "dr").MDS, E.analyse(D, "dr").MDS, 1e-6)


def _fold(aaf=True, bw=6.0, fold=True, rej=None):
    D = Design()
    adc = next(b for b in D.dr if b.type == "adc")
    adc["bw"], adc["fold"] = bw, fold
    a = next(b for b in D.dr if b.name.startswith("Anti-alias"))
    a["en"] = aaf
    if rej is not None:
        a["rej"] = rej
    A = E.analyse(D, "dr")
    return A.cas.NF, A.adc.fold


def test_noise_folding():
    # alias görüntüleri: fs=3, IF 2 GHz -> 1 GHz; BW 6 GHz içinde 1, 4, 5 GHz
    assert E.alias_images(3, 1, 6, 2) == [1.0, 4.0, 5.0]
    assert E.alias_images(3, 0.75, 6, 2.25) == [0.75, 3.75, 5.25]  # varsayılan IF merkezi 2,25 GHz
    # anti-alias filtre varken (50 dB) katlanma ihmal edilebilir; kapalıyken ve katlanma kapalıyken kıyas
    nf_aaf, fo = _fold()
    approx(fo.pen, 0.0, 0.01)
    nf_off, fo_off = _fold(aaf=False)
    assert fo_off.pen > 3 and nf_off > nf_aaf + 0.3  # IF filtresi (40 dB) tek başına büyük kısmını tutar
    nf_nofold, _ = _fold(aaf=False, fold=False)
    approx(nf_nofold, 12.19)
    # analog BW <= fs/2 ise katlanma yok
    assert _fold(aaf=False, bw=1.5)[1].pen == 0
    # daha zayıf anti-alias filtre daha fazla katlanma verir
    assert _fold(rej=20, bw=20)[1].pen > _fold(rej=50, bw=20)[1].pen


def test_ibw_from_if_filter():
    D = Design()
    approx(D.ibw(), 1.0)
    iff = next(b for b in D.dr if b.name == "IF filter")
    approx(iff.f1, 1.75)
    approx(iff.f2, 2.75)
    iff.f1, iff.f2 = 1.0, 3.0  # IF filtresi genişleyince anlık bant ve mikser IF merkezi birlikte değişir
    A = E.analyse(D, "dr")
    approx(D.ibw(), 2.0)
    approx(D.P["bwi"], 2.0)
    approx(next(b for b in D.dr if b.type == "mixer").lo["ifc"], 2.0)
    assert A.cas.NF > 0


def test_probe():
    D = Design()
    A = E.analyse(D, "dr")
    pr = [i for i, b in enumerate(A.chain) if b.get("probe")]
    assert len(pr) == 1 and A.chain[pr[0]].name == "ADC"
    v = E.probe_at(D, A, pr[0])
    r = A.cas.rows[pr[0]]
    approx(v.noise, -174 + 10 * math.log10(D.P["B"] * 1e6) + r.NFc + r.Gc)
    approx(v.snr, v.sig - v.noise)
    # ölçücü zinciri değiştirmez
    for b in D.dr:
        b.pop("probe", None)
    B = E.analyse(D, "dr")
    approx(B.cas.NF, A.cas.NF)
    approx(B.cas.G, A.cas.G)


def test_generic_blocks():
    import json
    D = Design()
    assert [b.name for b in D.dr[:6]] == ["Coupler", "Switched pad", "Filter bank", "Coupler", "LNA", "DSA"]
    assert [b.name for b in D.jam[:4]] == ["Coupler", "Filter bank", "LNA", "Switched pad"]
    approx(D.cpl["s1"], 1.26, 0.01)
    approx(D.cpl["s2"], 6.0)
    approx(D.cpl["exc"], 0.7)
    approx(E.cpl_other(1.2588), 6.0, 0.01)  # güç korunumu: 1. çıkış 1.26 dB ise 2. çıkış 6 dB
    approx(E.cpl_other(6.0), 1.26, 0.01)
    approx(E.gain_at(D, D.dr[0], 15), -1.96)  # 1. çıkış
    approx(E.gain_at(D, D.jam[0], 15), -6.70)  # 2. çıkış
    att = D.jam[3]
    assert att.type == "atten"
    approx(E.gain_at(D, att, 15), -0.5)
    att.on, att.att = True, 5
    approx(E.gain_at(D, att, 15), -5.5)
    # eski kayıt biçimi (bandatt, thru/cpl, C/exc/swap) yüklenir
    d = json.loads(D.to_json())
    d["cpl"] = dict(c=6.0, exc=0.7, swap=False)
    for b in d["jam"]:
        if b["type"] == "atten":
            b.update(type="bandatt", att=[0] * len(D.arms))
    for b in d["dr"] + d["jam"]:
        if b["type"] == "cplout":
            b["port"] = "thru" if b["port"] == 1 else "cpl"
    o = Design.from_json(json.dumps(d))
    approx(E.cpl_loss(o, 1), 1.96, 0.01)
    assert o.jam[3].type == "atten" and "perarm" not in o.jam[3]
    assert o.dr[0].port == 1 and o.jam[0].port == 2


if __name__ == "__main__":
    fails = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            try:
                fn()
                print("OK  ", name)
            except Exception as e:  # noqa: BLE001
                fails += 1
                import traceback
                traceback.print_exc()
                print("FAIL", name, e)
    sys.exit(1 if fails else 0)
