# Bozulmadan

Evdeki cihazların bakımını takip eden ve bir arıza belirtisinde ne yapılacağını adım adım gösteren web uygulaması.

![Bugün ekranı](ekran/bugun.png)

## Ne yapar?

- **Bugün:** Yapılacak bakımları, cihazların durumunu, hava uyarılarını ve günün kısa kontrolünü gösterir.
- **Cihazlarım:** Her cihazın risk skorunu, önümüzdeki 60 günü ve bakım tarihlerini gösterir.
- **Sorun çöz:** Belirtiye göre denenecek adımları sıralar, çözülmezse servise gönderilecek notu hazırlar.
- **Proje:** Veri inceleme, model karşılaştırma ve girdi değişikliği deneyini içerir.

Desteklenen cihazlar: çamaşır makinesi, kurutma makinesi, bulaşık makinesi, buzdolabı, klima, kombi ve elektrikli süpürge.

| Cihaz ayrıntısı | Sorun çözme |
|---|---|
| ![Cihaz ayrıntısı](ekran/cihaz.png) | ![Sorun çözme](ekran/sorun.png) |

Görüntülerdeki cihazlar örnek veridir.

## Çalıştırma

### Google Colab

1. `Bozulmadan.ipynb` dosyasını Colab'da aç (Dosya > Not defterini aç > GitHub).
2. **Tümünü çalıştır**'ı seç, istendiğinde `ai4i2020.csv` dosyasını yükle.
3. Son hücrelerin yazdığı bağlantıyı aç.

### Kendi bilgisayarın

Python 3.11 veya üstü ve Streamlit 1.55 veya üstü gerekir. Bilgisayardaki başka projeler etkilenmesin diye ayrı bir ortam kurulur. Repo klasöründe:

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m streamlit run app.py
```

Sonraki açılışlarda yalnızca ikinci ve dördüncü satır yeterlidir.

İlk açılışta **Örnek evle dene** düğmesi hazır bir ev oluşturur.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `app.py` | Arayüz, modeller, skor hesabı, hava durumu ve kayıt |
| `bilgi.py` | Cihazların bakım işleri, belirtileri ve çözüm adımları |
| `ai4i2020.csv` | Modellerin eğitildiği veri seti |
| `Bozulmadan.ipynb` | Veri inceleme, model eğitimi ve uygulamayı Colab'da çalıştırma |
| `requirements.txt` | Gerekli kütüphaneler |
| `ilk_surum/` | Projenin sınıfta sunulan ilk hâlinin Colab çıktısı |

Yeni bir cihaz eklemek için `bilgi.py` içindeki `CIHAZLAR` ve `IKONLAR` sözlüklerine kayıt eklemek yeterlidir.

## Nasıl çalışır?

Kullanıcının girdiği yaş, yük, yer ve bakım tarihi, modelin beklediği sıcaklık, tork, devir ve aşınma değerlerine çevrilir. Logistic Regression ile Random Forest'ın verdiği değerlerin ortalaması 0-100 arası risk skoru olur. Kullanıcının bildirdiği belirtiler skordan önce gelir.

| Model | Accuracy | Precision | Recall | F1 |
|---|---|---|---|---|
| Logistic Regression | 0,825 | 0,142 | 0,824 | 0,242 |
| Random Forest | 0,980 | 0,721 | 0,647 | 0,682 |

## Sınırlılıklar

- Veri seti sentetiktir ve bir freze makinesini anlatır. Modeller ev cihazı verisiyle doğrulanmadı.
- Ev bilgisini model girdilerine çeviren kurallar bizim varsayımımızdır.
- Skor bir arıza olasılığı değildir, cihazları karşılaştırmaya yarar.
- Uygulama servis ya da acil yardım yerine geçmez. Acil durumda 112, gaz kokusunda 187 aranır.
- Kayıtlar `evim.db` dosyasında tutulur. Evin bağlantısını bilen herkes o evin kaydını görebilir.

## Kaynaklar ve araçlar

- **Veri seti:** AI4I 2020 Predictive Maintenance Dataset, [UCI Machine Learning Repository](https://doi.org/10.24432/C5HS5C), CC BY 4.0. S. Matzka, "Explainable Artificial Intelligence for Predictive Maintenance Applications", AI4I 2020.
- **Hava durumu:** [Open-Meteo](https://open-meteo.com/) ve [MET Norway](https://api.met.no/)
- **Bakım aralıkları:** Kaynak bağlantıları `bilgi.py` içindedir. Kaynağı olmayanlar genel öneridir.
- **Yapay zekâ kodlama aracı:** Günlük kullanım sürümünün kodu ve içeriği Claude (Anthropic) ile hazırlandı.

## Ekip

Sıla Orak ve Sudenur Gaspik, İskenderun Teknik Üniversitesi, Bilgisayar Mühendisliği. Mühendislikte Bilgisayar Uygulamaları I dersi projesi, 2026-2027.
