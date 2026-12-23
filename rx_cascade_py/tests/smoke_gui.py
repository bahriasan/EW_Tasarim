"""Arayüz duman testi: pencereyi açar, birkaç etkileşim yapar, kapatır."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from rxcascade.gui import App  # noqa: E402

app = App()
app.update()
steps = []
for i in range(len(app.D.dr) + len(app.D.common)):
    app.select(("com", i) if i < len(app.D.common) else ("dr", i - len(app.D.common)))
    app.update()
steps.append("tüm DR blokları seçildi")
app.band_cb.current(1)
app.on_band()
app.band_cb.current(0)
app.on_band()
for m in ("drfm", "no", "rep"):
    app.jv.set(m)
    app.on_jsrc()
    app.update()
    for i in range(len(app.D.jam)):
        app.select(("jam", i))
steps.append("bant ve jammer kaynakları değişti")
app.add_sig()
app.D.sigs[-1]["f"] = 15.4
app.refresh_all()
app.del_sig(1)
app.view.set("jam")
app.refresh_results()
app.update()
steps.append("sinyal ekle/sil, jammer görünümü")
app.select(("dr", 3))
b = app.block_of(app.sel)
app.apply_block()
app.save_path = None
app.update()
for m in ("rep", "drfm", "no"):
    app.jv.set(m)
    app.on_jsrc()
    app.update()
    assert len(app.t_jam.get("1.0", "end")) > 200, m
app.jv.set("rep")
app.on_jsrc()
app.snap_save()
app.refresh_all()
app.snap_clear()
app.view.set("dr")
app.refresh_results()
assert "Gain-step" in app.t_gs.get("1.0", "end")
app.iso_dialog()
app.update()
for w in app.winfo_children():
    if w.winfo_class() == "Toplevel":
        w.destroy()
app.D.sigs[0].update(mode="link", erp=60.0, dist=10.0)
app.refresh_all()
app.update()
app.D.sigs[0]["mode"] = "level"
app.refresh_all()
print("GUI OK:", "; ".join(steps))

# --- tasarım sekmeleri: Save this design -> bağımsız kopya, ad, geçiş, kapatma
import rxcascade.gui as G  # noqa: E402

G.simpledialog.askstring = lambda *a, **k: "Variant A"
G.messagebox.askyesno = lambda *a, **k: True
d0 = app.D
lna0 = next(b for b in d0.dr if b.name == "LNA").g
app.save_design()
assert [d["name"] for d in app.designs] == ["Design 1", "Variant A"] and app.cur == 1
assert app.D is not d0 and next(b for b in app.D.dr if b.name == "LNA").g == lna0
next(b for b in app.D.dr if b.name == "LNA").g = lna0 - 5  # kopyada değiştir
app.refresh_all()
app.switch_design(0)
assert app.D is d0 and next(b for b in app.D.dr if b.name == "LNA").g == lna0  # asıl tasarım etkilenmedi
G.simpledialog.askstring = lambda *a, **k: "Final"
app.rename_design(1)
assert app.designs[1]["name"] == "Final"
app.close_design(1)
assert len(app.designs) == 1 and app.D is d0
print("TABS OK")

# --- kutu içi değerler, tablo/şemadaki (LO cezalı) değerlerle aynı olmalı
mx = next(b for b in app.D.dr if b.type == "mixer")
mx["lo"]["pw"] = 10  # LO sürücü yetersiz -> ceza 3 dB
app.refresh_all()
ln = G.block_lines(app.D, mx)
assert ln[0].endswith("⚠LO") and "IIP3: 12.0" in ln[-1] and "IP1dB: 16.5" in ln[2], ln
mx["lo"]["pw"] = 13
app.refresh_all()
assert "⚠LO" not in G.block_lines(app.D, mx)[0] and "IIP3: 15.0" in G.block_lines(app.D, mx)[-1]
print("BOX OK")
# IF filtresi: merkez + BW alanları f1/f2'ye çevrilir, anlık bant filtreden gelir
iff = next(i for i, b in enumerate(app.D.dr) if b.name == "IF filter")
app.select(("dr", iff))
app.update()
for (k, kind), v in app.vars.items():
    if k == "fc":
        v.set("2.0")
    if k == "fbw":
        v.set("1.5")
app.apply_block()
b = app.D.dr[iff]
assert abs(b.f1 - 1.25) < 1e-6 and abs(b.f2 - 2.75) < 1e-6, (b.f1, b.f2)
assert abs(app.D.ibw() - 1.5) < 1e-6
print("IF OK")
app.destroy()
