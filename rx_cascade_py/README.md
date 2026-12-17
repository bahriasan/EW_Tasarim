# RX Cascade Tasarım Aracı (Python / Tkinter)

6–40 GHz EW alıcı (DR) ve jammer (repeater / DRFM / NO) zincirleri için cascade, ürün (HD/IM), spur, ADC,
repeater döngü kararlılığı ve LO sızıntısı hesapları. `RX_Cascade_Tasarim_Araci.html` aracının Python karşılığı.

## Çalıştırma
```
py -m pip install -r requirements.txt     # yalnızca matplotlib
py main.py
```

## Yapı
- `rxcascade/model.py`  : ön ayarlar (PRESETS), bant verileri, `Design` (tüm durum), JSON kayıt/yükleme.
- `rxcascade/engine.py` : hesap motoru (arayüzden bağımsız): `analyse`, `cascade`, `prods`, `loop_analysis`,
  `jam_extra`, `tx_output`, `lo_leak`, `fft_info`.
- `rxcascade/gui.py`    : Tkinter arayüz (blok şema, blok editörü, sonuç sekmeleri).
- `tests/test_engine.py`: HTML aracındaki referans değerlerle karşılaştıran testler (`py tests/test_engine.py`).
- `tests/smoke_gui.py`  : arayüz duman testi.

## Kullanım
- Bloğa tıkla → sağda ayarları düzenle, **Uygula** (veya Enter). Aynı panelden blok ekle/sil/taşı.
- Antenlere (RX/TX) ve izolasyon yazısına tıklayarak değerleri değiştir.
- Dosya → Kaydet/Aç ile tasarımı JSON olarak sakla.
- Bant değişince repeater kanal amplifikatörü kazancı, en kötü durum kazancı = izolasyon − 10 dB olacak şekilde ayarlanır.

## HTML sürümüyle durum
HTML aracının tüm hesapları ve panelleri taşındı: cascade/ürünler/spur/ADC, repeater döngüsü (kanal matrisi dahil),
DRFM S/J ve ADC doyması, NO güç bütçesi, LO sızıntısı, FFT kanalizör, gain-step testi, izolasyon penceresi
(matris, bant sapmaları, sıcaklık/dalgalanma, istenen marj, radar gücü, zaman paylaşımı) ve kaydedilen marj karşılaştırması
(İzolasyon menüsü).
