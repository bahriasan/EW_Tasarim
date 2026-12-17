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
app.destroy()
