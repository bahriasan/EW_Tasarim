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

## Öne çıkan özellikler (Python sürümü)
- **Jenerik elemanlar:** tek tip *Attenuator* (AGC/gain-step ayrı tür değil, bir parametre) ve *Coupler* (ortak kayıp + 1./2. çıkış
  bölme kaybı; biri yazılınca diğeri güç korunumuyla otomatik hesaplanır). Eleman adları İngilizce; eski JSON'lar açılırken taşınır.
- **ADC gürültü katlanması:** anti-alias filtre yetersizse görüntü frekanslarındaki gürültü ADC'nin etkin NF'ine eklenir.
  ΣNF, ADC marjı (zincir gürültüsü − ADC gürültüsü) ve MDS buna göre hesaplanır; ayrıntı ADC sekmesinde.
- **Sink (ölçücü):** bloğun çıkışına paralel bağlanır, zinciri etkilemez; Signal / Noise / SNR okur, kutudan açılıp kapanır ve silinir.
- **Tasarım sekmeleri:** *Save this design* mevcut tasarımı isimli bir sekmeye kopyalar; her sekme bağımsız düzenlenir (çift tıkla yeniden adlandır).
- **Blok kutuları ve şema:** kutuda bloğun kendi IIP3'ü; LO sürücüsü yetersizse cezalı etkin değerler ve ⚠LO işareti. Kutu altında
  ΣG, ΣNF, ΣIIP3, ΣIIP2 ile bloğun antenden önceye indirgenmiş (in) IIP3 / IP1dB değeri.
- **Key values tablosu (sağ alt):** ilk P1dB ve IIP3 limitleyen blok (in değerleriyle), MDS, toplam IIP3 / IIP2 / gain / NF.
  Başlığa tıklayınca kapanır.

## Okuma notu: IIP3 / P1dB
- *(in)* değer = bloğun kendi değeri − o bloğa kadarki kazanç (− anten kazancı): hangi blok darboğaz, onu gösterir.
  En küçük IP1dB (in) tek tonda ilk sıkışan, en küçük IIP3 (in) baskın IM3 kaynağı bloktur.
- ΣIIP3 / ΣIIP2 zincirin toplamıdır: IM3 = 3·P_in − 2·ΣIIP3, IM2 = 2·P_in − ΣIIP2 (2. harmonik IM2'nin 6 dB altında).
  Bu ürünler hiçbir blok sıkışmasa da oluşur.
