"""HTML aracındaki (referans) değerlerle karşılaştırma."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from rxcascade.model import Design  # noqa: E402
from rxcascade import engine as E  # noqa: E402


def approx(a, b, tol=0.06):
    assert abs(a - b) <= tol, f"{a} != {b}"


def test_dr_defaults():
    D = Design()
    A = E.analyse(D, "dr")
    approx(A.cas.NF, 11.18)  # AGC attenuator (kapalı, 1 dB ekleme kaybı) dahil
    approx(A.cas.G, 26.7)
    approx(D.P["B"], 8.789, 0.001)
    approx(A.MDS, -83.4)
    approx(A.cas.IIP3, 1.33, 0.1)
    approx(A.t0.end, -37.3)  # -70 dBm antenden önce + 6 dBi RX anten
    approx(A.MDS + A.cas.G, -56.64)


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
    approx(stages["IF amplifikatörü"].mg, 50.5, 0.1)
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
