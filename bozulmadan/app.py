# -*- coding: utf-8 -*-
"""Bozulmadan: evdeki cihazlar için günlük bakım ve arıza takip uygulaması.

Çalıştırmak için:  streamlit run app.py
Gerekli dosyalar:  app.py, bilgi.py, ai4i2020.csv, .streamlit/config.toml
"""
import json
import os
import secrets
import sqlite3
import time
import urllib.parse
import urllib.request
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from html import escape

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_score, recall_score)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from bilgi import CIHAZLAR, IKONLAR, ODALAR, SEHIRLER

st.set_page_config(page_title="Bozulmadan", page_icon=":material/home_repair_service:",
                   layout="wide")

if tuple(int(x) for x in st.__version__.split(".")[:2]) < (1, 55):
    st.error(f"Bilgisayarındaki Streamlit sürümü eski ({st.__version__}). En az 1.55 gerekiyor. "
             "Uygulamayı durdur, bu klasörde aşağıdaki komutları sırayla çalıştır.")
    st.code("python3 -m venv .venv\nsource .venv/bin/activate      # Windows: .venv\\Scripts\\activate\n"
            "pip install -r requirements.txt\npython -m streamlit run app.py", language="bash")
    st.stop()

NUM_COLS = ["Air temperature [K]", "Process temperature [K]",
            "Rotational speed [rpm]", "Torque [Nm]", "Tool wear [min]"]
CAT_COLS = ["Type"]
DROP_COLS = ["UDI", "Product ID", "Machine failure",
             "TWF", "HDF", "PWF", "OSF", "RNF"]
MODEL_NAMES = ["Logistic Regression", "Random Forest"]
PALETTE = {"Logistic Regression": "#1B66C9", "Random Forest": "#E0662A"}
SINIF_RENK = {"Arıza yok": "#1B66C9", "Arıza var": "#E0662A"}

TR_SAAT = timezone(timedelta(hours=3))
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz",
         "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
DB = os.environ.get("BOZULMADAN_DB", "evim.db")

# Durum seviyeleri: (etiket, renk, işaret). Renk hiçbir yerde tek başına kullanılmaz.
DURUM = [("Yolunda", "#1E7A4C", "✓"), ("Dikkat", "#9A5B00", "!"),
         ("İlgilen", "#C0341D", "‼"), ("Kullanma", "#8E0F1F", "✕")]
ESIK_DIKKAT, ESIK_ILGILEN = 15, 35


def simdi():
    return datetime.now(TR_SAAT)


def bugun():
    return simdi().date()


def tarih_yaz(d, gun=False):
    t = f"{d.day} {AYLAR[d.month - 1]}"
    if d.year != bugun().year:
        t += f" {d.year}"
    return f"{t} {GUNLER[d.weekday()]}" if gun else t


# =====================================================================
# 1) VERİ VE MODELLER (projenin ilk hâliyle aynı)
# =====================================================================
@st.cache_data
def load_data():
    return pd.read_csv("ai4i2020.csv")


def make_prep():
    return ColumnTransformer([("num", StandardScaler(), NUM_COLS),
                              ("cat", OneHotEncoder(), CAT_COLS)])


@st.cache_resource(show_spinner="Modeller hazırlanıyor, bu yalnızca ilk açılışta sürer")
def train_models():
    df = load_data()
    X = df.drop(columns=DROP_COLS)
    y = df["Machine failure"]
    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42)
    models = {
        "Logistic Regression": Pipeline([
            ("prep", make_prep()),
            ("model", LogisticRegression(class_weight="balanced", max_iter=1000))]),
        "Random Forest": Pipeline([
            ("prep", make_prep()),
            ("model", RandomForestClassifier(n_estimators=200, class_weight="balanced",
                                             random_state=42))]),
    }
    for m in models.values():
        m.fit(X_tr, y_tr)
    return models, X_te, y_te


def evaluate(model, X, y):
    p = model.predict(X)
    return {"Accuracy": accuracy_score(y, p),
            "Precision": precision_score(y, p, zero_division=0),
            "Recall": recall_score(y, p, zero_division=0),
            "F1": f1_score(y, p, zero_division=0)}


def perturb(X, cols, change):
    Xn = X.copy()
    for c in cols:
        Xn[c] = Xn[c] * (1 + change)
    return Xn


@st.cache_data
def sweep(cols, steps):
    models, X_te, y_te = train_models()
    return pd.DataFrame([
        {"Model": name, "Değişim (%)": s,
         **evaluate(m, perturb(X_te, list(cols), s / 100), y_te)}
        for name, m in models.items() for s in steps])


# =====================================================================
# 2) EV BİLGİSİNİ MODELİN GİRDİLERİNE ÇEVİRME
# =====================================================================
# Model bir freze makinesinin verisiyle eğitildi. Evde tork ya da takım aşınması
# ölçülmediği için günlük bilgiler aşağıdaki kurallarla model ölçeğine taşınır.
# Bu kurallar bizim varsayımımızdır, gerçek ev cihazı verisiyle doğrulanmamıştır.
SINIF = {"Ekonomik": "L", "Orta": "M", "Üst sınıf": "H"}
YUK_TORK = [None, 32.0, 40.0, 52.0]                   # kullanmadım, hafif, normal, ağır
KULLANIM = {"Az": 0.7, "Normal": 1.0, "Çok": 1.4}     # bakım aralığını etkiler
ETRAF = {"Etrafı açık": 10.0, "Biraz sıkışık": 9.0, "Dolap içinde, havasız": 8.2}
ASINMA_VADE = 200.0                                   # bakım günü geldiğinde aşınma (dk)


@st.cache_data
def tork_devir():
    """Veri setinde her tork aralığına düşen tipik devir (ortanca)."""
    df = load_data()
    orta = np.arange(7.5, 75, 5)
    dilim = pd.cut(df["Torque [Nm]"], np.arange(5, 80, 5), labels=orta[:14])
    g = df.groupby(dilim, observed=True)["Rotational speed [rpm]"].median()
    return g.index.astype(float).to_numpy(), g.to_numpy(dtype=float)


@st.cache_data(max_entries=5000, show_spinner=False)
def skorla(girdiler):
    """Her girdi (oda °C, fark K, tork, aşınma, tip) için 0-100 risk skoru.

    Kullanıcı cevapları yaklaşık olduğundan her girdinin çevresinde 48 küçük
    sapma denenir ve iki modelin verdiği değerlerin ortalaması alınır.
    """
    models, _, _ = train_models()
    x_t, y_d = tork_devir()
    z = np.random.default_rng(7).normal(size=(48, 5))
    parca = []
    for oda, fark, tork, asinma, tip in girdiler:
        t = np.clip(tork + z[:, 0] * 4, 5, 76)
        hava = np.clip(oda + 273.15 + z[:, 1] * 0.5, 295.3, 304.5)
        parca.append(pd.DataFrame({
            "Type": tip, "Air temperature [K]": hava,
            "Process temperature [K]": hava + fark + z[:, 2] * 0.3,
            "Rotational speed [rpm]": np.interp(t, x_t, y_d) + z[:, 3] * 30,
            "Torque [Nm]": t, "Tool wear [min]": np.clip(asinma + z[:, 4] * 10, 0, 253)}))
    X = pd.concat(parca, ignore_index=True)
    ayri = {n: m.predict_proba(X)[:, 1].reshape(len(girdiler), 48).mean(axis=1) * 100
            for n, m in models.items()}
    return [{"skor": float((ayri[MODEL_NAMES[0]][i] + ayri[MODEL_NAMES[1]][i]) / 2),
             "lr": float(ayri[MODEL_NAMES[0]][i]), "rf": float(ayri[MODEL_NAMES[1]][i])}
            for i in range(len(girdiler))]


def isler(c):
    return CIHAZLAR[c["tur"]]["isler"]


def aralik(c, gun):
    return max(1, round(gun / KULLANIM[c["kullanim"]]))


def son_bakim(c, anahtar):
    return date.fromisoformat(c["bakim"][anahtar])


def bakim_durumu(c, gun):
    """Her bakım işi için vade bilgisi. oran 1 olunca günü gelmiştir."""
    sonuc = []
    for anahtar, ad, gunluk, onem, nasil, kaynak in isler(c):
        ara = aralik(c, gunluk)
        son = son_bakim(c, anahtar)
        sonuc.append({"anahtar": anahtar, "ad": ad, "onem": onem, "nasil": nasil,
                      "kaynak": kaynak, "aralik": ara, "son": son,
                      "vade": son + timedelta(days=ara),
                      "oran": max(0, (gun - son).days) / ara})
    return sonuc


def yas_yil(c, gun):
    return max(0.0, (gun - date.fromisoformat(c["alis"])).days / 365.25)


def son_yuk(ev, c, gun):
    """Son 7 günde girilen kullanımın ortalama yükü. Kayıt yoksa normal kabul edilir."""
    deger = []
    for i in range(7):
        y = ev["gunluk"].get((gun - timedelta(days=i)).isoformat(), {}).get(c["id"])
        if y is not None:
            deger.append(YUK_TORK[y] if y else YUK_TORK[1])
    return sum(deger) / len(deger) if deger else YUK_TORK[2]


def girdi(ev, c, gun, hava=None, asinma=None, tork=None, fark=None):
    oda = float(ev["ev_sicaklik"])
    if c["oda"] == "Balkon" and hava:
        g = hava["gunler"].get(gun.isoformat())
        oda = (g["min"] + g["max"]) / 2 if g else hava["sicaklik"]
    if asinma is None:
        asinma = min(250.0, ASINMA_VADE * max(b["oran"] * b["onem"] for b in bakim_durumu(c, gun)))
    if tork is None:
        tork = son_yuk(ev, c, min(gun, bugun())) + min(8.0, yas_yil(c, gun) * 0.5)
    return (round(oda, 1), fark if fark is not None else ETRAF[c["etraf"]],
            round(tork, 1), round(asinma, 0), SINIF[c["sinif"]])


def acik_sorunlar(ev, cid=None):
    return [s for s in ev["sorunlar"] if s["durum"] == "açık" and cid in (None, s["cihaz"])]


def degerlendir(ev, c, hava):
    """Cihazın bugünkü durumu: model skoru + bakım takvimi + bildirilen sorunlar."""
    g = bugun()
    bugunku, dunku = skorla((girdi(ev, c, g, hava), girdi(ev, c, g - timedelta(days=1), hava)))
    bakim = bakim_durumu(c, g)
    gecikmis = [b for b in bakim if b["oran"] >= 1]
    sorun = acik_sorunlar(ev, c["id"])
    seviye, neden = 0, []
    if any(s["tehlike"] for s in sorun):
        seviye = 3
    elif sorun or bugunku["skor"] >= ESIK_ILGILEN or any(b["oran"] * b["onem"] >= 1.5 for b in bakim):
        seviye = 2
    elif bugunku["skor"] >= ESIK_DIKKAT or gecikmis:
        seviye = 1
    neden += [s["belirti"] for s in sorun]
    if gecikmis:
        en = max(gecikmis, key=lambda b: b["oran"])
        gec = (g - en["vade"]).days
        neden.append(f"{en['ad']}: " + ("bugün günü geldi" if gec == 0 else f"{gec} gün gecikti"))
    if not neden and seviye:
        neden.append("Yükü veya yaşı onu zorluyor")
    if not neden:
        en = min(bakim, key=lambda b: b["vade"])
        neden.append(f"Sıradaki iş {tarih_yaz(en['vade'])}: {en['ad'].lower()}")
    return {**bugunku, "dun": dunku["skor"], "seviye": seviye, "neden": neden, "bakim": bakim}


# =====================================================================
# 3) KAYIT: her evin kendi kodu ve kendi kaydı vardır
# =====================================================================
def baglan():
    con = sqlite3.connect(DB, timeout=10)
    con.execute("CREATE TABLE IF NOT EXISTS evler (kod TEXT PRIMARY KEY, veri TEXT, zaman TEXT)")
    return con


def bos_ev():
    return {"sehir": "İskenderun", "ev_sicaklik": 22, "cihazlar": [], "gunluk": {},
            "sorunlar": [], "kontrol": {}, "ornek": False}


def ev_yukle():
    kod = st.query_params.get("ev") or st.session_state.get("ev_kod")
    if not kod:
        kod = secrets.token_urlsafe(9)
    # Her yenilemede veritabanından okunur, böylece telefonda girilen kayıt tablette de görünür
    con = baglan()
    satir = con.execute("SELECT veri, zaman FROM evler WHERE kod=?", (kod,)).fetchone()
    con.close()
    st.session_state.ev_kod = kod
    st.session_state.ev = json.loads(satir[0]) if satir else bos_ev()
    st.session_state.surum = satir[1] if satir else None
    if st.query_params.get("ev") != kod:
        st.query_params["ev"] = kod
    return st.session_state.ev


def kaydet():
    st.session_state.surum = simdi().isoformat()
    con = baglan()
    with con:
        con.execute("INSERT OR REPLACE INTO evler VALUES (?,?,?)",
                    (st.session_state.ev_kod, json.dumps(st.session_state.ev, ensure_ascii=False),
                     st.session_state.surum))
    con.close()


def baska_yerde_degisti():
    """Aynı ev başka bir telefondan ya da bilgisayardan güncellendiyse True döner."""
    con = baglan()
    satir = con.execute("SELECT zaman FROM evler WHERE kod=?", (st.session_state.ev_kod,)).fetchone()
    con.close()
    return bool(satir) and satir[0] != st.session_state.surum


def yeni_cihaz(tur, ad, oda, marka, alis, sinif, kullanim, etraf, bakim, garanti=2):
    return {"id": secrets.token_hex(4), "tur": tur, "ad": ad, "oda": oda, "marka": marka,
            "alis": alis.isoformat(), "sinif": sinif, "kullanim": kullanim, "etraf": etraf,
            "garanti": garanti, "bakim": {k: v.isoformat() for k, v in bakim.items()}}


def ornek_ev():
    """Sunumda ve ilk denemede kullanılacak uydurma ev."""
    g = bugun()

    def once(n):
        return g - timedelta(days=n)
    ev = bos_ev()
    ev["ornek"] = True
    ev["cihazlar"] = [
        yeni_cihaz("camasir", "Çamaşır makinesi", "Banyo", "", once(2300), "Ekonomik", "Çok",
                   "Biraz sıkışık", {"filtre": once(75), "kirec": once(100), "lastik": once(12)}),
        yeni_cihaz("buzdolabi", "Buzdolabı", "Mutfak", "", once(1500), "Orta", "Normal",
                   "Etrafı açık", {"kondenser": once(60), "conta": once(20)}),
        yeni_cihaz("bulasik", "Bulaşık makinesi", "Mutfak", "", once(900), "Orta", "Normal",
                   "Etrafı açık", {"filtre": once(29), "temizleyici": once(20), "kirec": once(150)}),
        yeni_cihaz("kombi", "Kombi", "Balkon", "", once(2900), "Orta", "Normal",
                   "Etrafı açık", {"servis": once(372), "basinc": once(9)}),
        yeni_cihaz("klima", "Salon kliması", "Salon", "", once(500), "Üst sınıf", "Az",
                   "Etrafı açık", {"filtre": once(15), "ic_unite": once(70), "servis": once(190)}),
        yeni_cihaz("supurge", "Süpürge", "Yatak odası", "", once(420), "Orta", "Normal",
                   "Etrafı açık", {"filtre": once(11), "firca": once(6)}),
    ]
    cm = ev["cihazlar"][0]["id"]
    for i, y in [(1, 3), (2, 3), (3, 2), (5, 3)]:
        ev["gunluk"][once(i).isoformat()] = {cm: y}
    return ev


# =====================================================================
# 4) HAVA: canlı veri, iki kaynak (biri yanıt vermezse öteki)
# =====================================================================
WMO = [(0, "Açık"), (2, "Parçalı bulutlu"), (3, "Kapalı"), (48, "Sisli"), (57, "Çiseliyor"),
       (67, "Yağmurlu"), (77, "Karlı"), (82, "Sağanak"), (86, "Kar sağanağı"), (99, "Gök gürültülü")]
METNO = [("thunder", "Gök gürültülü"), ("snow", "Karlı"), ("sleet", "Karla karışık yağmur"),
         ("rain", "Yağmurlu"), ("fog", "Sisli"), ("partlycloudy", "Parçalı bulutlu"),
         ("cloudy", "Kapalı"), ("fair", "Az bulutlu"), ("clearsky", "Açık")]


def _json_al(url):
    istek = urllib.request.Request(url, headers={
        "User-Agent": "Bozulmadan/1.0 (ISTE bitirme projesi)"})
    with urllib.request.urlopen(istek, timeout=6) as r:
        return json.load(r)


def _open_meteo(enlem, boylam):
    v = _json_al("https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode({
        "latitude": enlem, "longitude": boylam, "timezone": "Europe/Istanbul",
        "current": "temperature_2m,relative_humidity_2m,weather_code",
        "daily": "temperature_2m_max,temperature_2m_min,weather_code", "forecast_days": 7}))

    def ad(kod):
        return next(a for s, a in WMO if kod <= s)
    d = v["daily"]
    return {"kaynak": "Open-Meteo", "sicaklik": v["current"]["temperature_2m"],
            "nem": v["current"]["relative_humidity_2m"], "durum": ad(v["current"]["weather_code"]),
            "gunler": {t: {"max": a, "min": b, "durum": ad(k)} for t, a, b, k in zip(
                d["time"], d["temperature_2m_max"], d["temperature_2m_min"], d["weather_code"])}}


def _met_norway(enlem, boylam):
    v = _json_al("https://api.met.no/weatherapi/locationforecast/2.0/compact"
                 f"?lat={enlem}&lon={boylam}")
    seri = v["properties"]["timeseries"]

    def ad(veri):
        for k in ("next_1_hours", "next_6_hours", "next_12_hours"):
            if k in veri:
                kod = veri[k]["summary"]["symbol_code"]
                return next((a for s, a in METNO if s in kod), "")
        return ""
    gunler = {}
    for s in seri:
        z = datetime.fromisoformat(s["time"].replace("Z", "+00:00")).astimezone(TR_SAAT)
        t = s["data"]["instant"]["details"]["air_temperature"]
        g = gunler.setdefault(z.date().isoformat(), {"max": t, "min": t, "adlar": []})
        g["max"], g["min"] = max(g["max"], t), min(g["min"], t)
        g["adlar"].append(ad(s["data"]))
    for g in gunler.values():
        adlar = g.pop("adlar")
        g["durum"] = "Gök gürültülü" if "Gök gürültülü" in adlar else Counter(adlar).most_common(1)[0][0]
    ilk = seri[0]["data"]
    return {"kaynak": "MET Norway", "sicaklik": ilk["instant"]["details"]["air_temperature"],
            "nem": ilk["instant"]["details"]["relative_humidity"], "durum": ad(ilk), "gunler": gunler}


@st.cache_resource
def _hava_deposu():
    return {}


def hava_al(sehir):
    """30 dakikada bir yenilenir. Bağlantı yoksa son bilinen değer, o da yoksa None döner."""
    depo = _hava_deposu()
    kayit = depo.get(sehir, {"veri": None, "deneme": 0.0, "zaman": None})
    bekle = 1800 if kayit.get("tamam") else 300
    if time.time() - kayit["deneme"] < bekle:
        return kayit
    kayit = {**kayit, "deneme": time.time(), "tamam": False}
    for kaynak in (_open_meteo, _met_norway):
        try:
            kayit.update(veri=kaynak(*SEHIRLER[sehir]), zaman=simdi(), tamam=True)
            break
        except Exception:      # bağlantı, kota ya da biçim hatası: sıradaki kaynağı dene
            continue
    depo[sehir] = kayit
    return kayit


def hava_uyarilari(ev, hava):
    """Bugünün ve yarının havasına göre evdeki cihazlar için uyarılar."""
    if not hava:
        return []
    g = bugun()
    yakin = [hava["gunler"][d.isoformat()] for d in (g, g + timedelta(days=1))
             if d.isoformat() in hava["gunler"]]
    if not yakin:
        return []
    turler = {c["tur"] for c in ev["cihazlar"]}
    balkon = [c for c in ev["cihazlar"] if c["oda"] == "Balkon"]
    u = []
    en_dusuk, en_yuksek = min(x["min"] for x in yakin), max(x["max"] for x in yakin)
    if en_dusuk <= 2:
        if "kombi" in turler:
            u.append(("Don bekleniyor", f"En düşük {en_dusuk:.0f} °C. Kombinin fişini çekme, donma "
                      "koruması olan modellerde bu koruma elektrikle çalışır."))
        if any(c["tur"] in ("camasir", "bulasik") for c in balkon):
            u.append(("Balkondaki makineyi koru", "Hortumda kalan su donabilir. Musluğu kapat, "
                      "hortumdaki suyu boşalt."))
    if en_yuksek >= 32:
        if "klima" in turler:
            u.append(("Klima bugün çok çalışacak", f"En yüksek {en_yuksek:.0f} °C. Filtresine bak, "
                      "dış ünitenin önünü aç."))
        if "buzdolabi" in turler:
            u.append(("Buzdolabına hava bırak", "Sıcakta ısısını zor atar. Arkasındaki boşluğu "
                      "kapatma, sıcak yemek koyma."))
    if any(x["durum"] == "Gök gürültülü" for x in yakin):
        u.append(("Gök gürültülü hava bekleniyor", "Fırtına başlamadan kullanmadığın cihazların "
                  "fişini çek."))
    if hava["nem"] >= 80 and turler & {"camasir", "bulasik", "kurutma"}:
        u.append(("Hava çok nemli", f"Nem %{hava['nem']:.0f}. Makinelerin kapağını işin bitince "
                  "aralık bırak, küf kokusunu önler."))
    return u


# =====================================================================
# 5) GÖRÜNÜM
# =====================================================================
def ikon_css():
    """Cihaz çizimlerini CSS maskesine çevirir (st.html, güvenlik için <svg> etiketini siler)."""
    kural = []
    for tur, cizim in IKONLAR.items():
        svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" fill="none" stroke="#000" '
               f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{cizim}</svg>')
        u = f'url("data:image/svg+xml,{urllib.parse.quote(svg)}")'
        kural.append(f".ik-{tur} {{-webkit-mask-image: {u}; mask-image: {u};}}")
    return "<style>" + "\n".join(kural) + "</style>"


st.html(ikon_css())
st.html("""
<style>
[data-testid="stMainBlockContainer"] {max-width: 1180px; padding-top: 5rem; padding-bottom: 4rem;}
h1 {font-size: 2.6rem !important; line-height: 1.08 !important; letter-spacing: -0.01em;}
h2 {font-size: 1.5rem !important;} h3 {font-size: 1.15rem !important;}
.ozet {font-size: 1.15rem; line-height: 1.45; max-width: 46ch; color: #14303A; margin: 0;}
.soluk {color: #4C6570; font-size: .92rem; line-height: 1.45;}
.hava {display: grid; grid-template-columns: auto 1fr; column-gap: 14px; align-items: center;}
.hava b {font: 700 2.5rem/1 Gabarito, sans-serif;}
/* Ev kesiti */
.ev {margin: 0; color: #14303A;}
[class*="st-key-kart"] {background: #FFFFFF;}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {color: #4C6570 !important; opacity: 1;}
.cati {height: 54px; background: #14303A; clip-path: polygon(0 100%, 50% 0, 100% 100%);}
.katlar {display: grid; grid-template-columns: repeat(12, 1fr); gap: 4px; background: #14303A;
  border: 4px solid #14303A; border-bottom-width: 8px;}
.oda {background: #FFFFFF; padding: 10px 12px 12px; min-height: 148px; display: flex; flex-direction: column;}
.oda.dis {background: #DCEBF3;}
.oda .oda-ad {font-size: .84rem; font-weight: 500; line-height: 1.2; color: #4C6570;}
.esyalar {display: flex; flex-wrap: wrap; gap: 8px 14px; align-items: flex-end; margin-top: auto;}
.esya {width: 92px; text-align: center; font-size: .82rem; line-height: 1.2;}
.ikon {display: block; width: 54px; height: 54px; margin: 0 auto 2px; background: currentColor;
  -webkit-mask-size: contain; mask-size: contain; -webkit-mask-repeat: no-repeat; mask-repeat: no-repeat;}
.esya .ad {display: block; color: #14303A; overflow-wrap: anywhere;}
.dur {font-weight: 700; white-space: nowrap;}
.bos {color: #4C6570; font-size: .82rem;}
/* Durum satırı ve skor çizgisi */
.satir {display: grid; grid-template-columns: 1fr 8.5rem; gap: 12px; align-items: center;}
.baslik-dur {display: inline-block; color: #fff; border-radius: 4px; padding: 3px 10px; font-weight: 700;}
.olcek {position: relative; height: 12px; margin: 26px 0 26px; display: flex; gap: 2px;}
.olcek i {display: block; height: 100%;}
.olcek .igne {position: absolute; top: -8px; width: 4px; height: 28px; background: #14303A;
  transform: translateX(-2px); border-radius: 2px; box-shadow: 0 0 0 2px #fff;}
.olcek span {position: absolute; top: 18px; font-size: .8rem; color: #4C6570;}
.tehlike {background: #8E0F1F; color: #fff; border-radius: 6px; padding: 20px 24px;}
.tehlike h3 {color: #fff !important; padding: 0; margin: 0 0 10px;}
.tehlike ol {margin: 0; padding-left: 1.3em; font-size: 1.08rem; line-height: 1.55;}
.tehlike li {margin-bottom: 6px;} .tehlike p {margin: 12px 0 0;}
@media (max-width: 640px) {
  h1 {font-size: 2rem !important;}
  .oda {padding: 8px; min-height: 124px;} .esya {width: 74px;} .cati {height: 34px;}
  .ikon {width: 44px; height: 44px;}
}
</style>
""")


def grafik(fig, height=360, lejant=True):
    fig.update_layout(template="plotly_white", height=height, showlegend=lejant,
                      margin=dict(l=8, r=8, t=36, b=8), paper_bgcolor="#FFFFFF",
                      plot_bgcolor="#FFFFFF", separators=",.",
                      font=dict(family="Figtree, sans-serif", size=13, color="#14303A"),
                      legend=dict(orientation="h", y=1.12, x=0, title_text=""))
    fig.update_xaxes(gridcolor="#E6EDF0", zeroline=False)
    fig.update_yaxes(gridcolor="#E6EDF0", zeroline=False)
    st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False})


def ev_kesiti(ev, durumlar):
    """Evi odalarıyla çizer, her cihazı durumuyla birlikte odasına yerleştirir."""
    genis = {"Yatak odası": 6, "Banyo": 6, "Salon": 4, "Mutfak": 5, "Balkon": 3}
    html = ['<div class="ev"><div class="cati"></div><div class="katlar">']
    for oda in ODALAR:
        esya = []
        for c in ev["cihazlar"]:
            if c["oda"] != oda:
                continue
            etiket, renk, isaret = DURUM[durumlar[c["id"]]["seviye"]]
            esya.append(f'<div class="esya" style="color:{renk}"><span class="ikon ik-{c["tur"]}"></span>'
                        f'<span class="ad">{escape(c["ad"])}</span>'
                        f'<span class="dur">{isaret} {etiket}</span></div>')
        ic = "".join(esya) or '<span class="bos">Cihaz yok</span>'
        html.append(f'<div class="oda{" dis" if oda == "Balkon" else ""}" '
                    f'style="grid-column: span {genis[oda]}"><div class="oda-ad">{oda}</div>'
                    f'<div class="esyalar">{ic}</div></div>')
    st.html("".join(html) + "</div></div>")


def olcek(skor):
    a, b = ESIK_DIKKAT, ESIK_ILGILEN
    st.html(f'<div class="olcek" role="img" aria-label="Risk skoru 100 üzerinden {skor:.0f}">'
            f'<i style="width:{a}%;background:#8CC7A6"></i><i style="width:{b - a}%;background:#E9B95C"></i>'
            f'<i style="width:{100 - b}%;background:#E08A78"></i>'
            f'<div class="igne" style="left:{min(99.5, max(.5, skor)):.1f}%"></div>'
            f'<span style="left:0">Düşük</span><span style="left:{a}%">Orta</span>'
            f'<span style="left:{b}%">Yüksek</span></div>')


def bakim_yapildi(c, anahtar):
    c["bakim"][anahtar] = bugun().isoformat()
    kaydet()
    st.session_state.mesaj = "Kaydedildi. Skor ve takvim yenilendi."


def soruna_git(cid):
    st.session_state.sorun_cihaz = cid
    st.session_state.git = "sorun"


def cihaz_ac(cid):
    st.session_state.secili = cid
    st.session_state.git = "cihaz"


# =====================================================================
# 6) SAYFA: BUGÜN
# =====================================================================
@st.fragment(run_every="1m")
def hava_kutusu(sehir, cizilen_gun, cizilen_hava):
    """Açık kalan ekranda dakikada bir bakar. Gün, hava ya da kayıtlar değişince sayfayı yeniler."""
    k = hava_al(sehir)
    if (bugun().isoformat() != cizilen_gun or k["zaman"] != cizilen_hava or baska_yerde_degisti()):
        st.rerun()
    if not k["veri"]:
        st.html('<p class="soluk">Hava bilgisine şu an ulaşılamıyor. Skorlar evin sıcaklığıyla '
                'hesaplandı, 5 dakika sonra yeniden denenecek.</p>')
        return
    h = k["veri"]
    g = h["gunler"].get(cizilen_gun)
    aralik_yazi = f"Gün içinde {g['min']:.0f} ile {g['max']:.0f} °C arası. " if g else ""
    st.html(f'<div class="hava"><b>{h["sicaklik"]:.0f}°</b><div><strong>{sehir}</strong><br>'
            f'{h["durum"]}, nem %{h["nem"]:.0f}</div></div>'
            f'<p class="soluk">{aralik_yazi}Kaynak {h["kaynak"]}, '
            f'saat {k["zaman"]:%H.%M} itibarıyla.</p>')


def karsilama(ev):
    st.title("Evdeki makineler bozulmadan haberin olsun")
    st.html('<p class="ozet">Cihazlarını ekle. Bozulmadan her gün hangisinin ilgi istediğini, '
            'ne yapman gerektiğini ve servise ne söyleyeceğini göstersin.</p>')
    a, b, _ = st.columns([1.2, 1.2, 2])
    if a.button("İlk cihazını ekle", type="primary", width="stretch"):
        cihaz_ekle_pencere(ev)
    if b.button("Örnek evle dene", width="stretch"):
        st.session_state.ev = ornek_ev()
        kaydet()
        st.rerun()
    st.space("medium")
    bos = {**bos_ev(), "cihazlar": [
        {"id": t, "tur": t, "ad": CIHAZLAR[t]["ad"], "oda": CIHAZLAR[t]["oda"]} for t in CIHAZLAR]}
    ev_kesiti(bos, {t: {"seviye": 0} for t in CIHAZLAR})


def yapilacaklar(ev, durumlar, hava):
    st.header("Bugün yapılacaklar")
    is_var = False
    for s in acik_sorunlar(ev):
        c = next((x for x in ev["cihazlar"] if x["id"] == s["cihaz"]), None)
        if not c:
            continue
        is_var = True
        with st.container(border=True, key=f"kart{s['id']}"):
            st.markdown(f"**{c['ad']}:** {s['belirti']}")
            st.caption(f"{tarih_yaz(date.fromisoformat(s['tarih']))} tarihinde bildirdin, hâlâ açık.")
            if st.button("Çözüme devam et", key=f"dev{s['id']}", type="primary"):
                soruna_git(c["id"])
                st.session_state.sorun_belirti = s["belirti"]
                st.rerun()
    isl = [(b, c) for c in ev["cihazlar"] for b in durumlar[c["id"]]["bakim"] if b["oran"] >= 0.95]
    isl.sort(key=lambda x: -x[0]["oran"] * x[0]["onem"])
    for b, c in isl:
        is_var = True
        gec = (bugun() - b["vade"]).days
        vade = "Bugün" if gec == 0 else (f"{gec} gün gecikti" if gec > 0 else f"{-gec} gün sonra")
        with st.container(border=True, key=f"kart{c['id']}{b['anahtar']}"):
            st.markdown(f"**{c['ad']}:** {b['ad'].lower()}")
            with st.container(horizontal=True, vertical_alignment="center"):
                st.button("Yapıldı", key=f"y{c['id']}{b['anahtar']}", type="primary",
                          on_click=bakim_yapildi, args=(c, b["anahtar"]))
                with st.popover("Nasıl yapılır"):
                    st.write(b["nasil"])
                st.caption(vade)
    for i, (baslik, metin) in enumerate(hava_uyarilari(ev, hava)):
        is_var = True
        with st.container(border=True, key=f"kart_hava{i}"):
            st.markdown(f"**{baslik}**")
            st.caption(metin)
    if not is_var:
        st.write("Bugün için bekleyen iş yok.")
        gelecek = sorted(((b["vade"], c["ad"], b["ad"]) for c in ev["cihazlar"]
                          for b in durumlar[c["id"]]["bakim"]))[:3]
        for v, cad, bad in gelecek:
            st.caption(f"{tarih_yaz(v)}: {cad}, {bad.lower()}")


def gunluk_kayit(ev):
    st.header("Bugün ne kadar kullandın?")
    st.caption("Seçtiğin anda kaydedilir ve skor yenilenir. Boş bıraktığın gün hesaba katılmaz.")
    gun = bugun().isoformat()

    def yaz(c, anahtar):
        d = ev["gunluk"].setdefault(gun, {})
        v = st.session_state[anahtar]
        if v is None:
            d.pop(c["id"], None)
        else:
            d[c["id"]] = v
        kaydet()
    for c in ev["cihazlar"]:
        etiket = CIHAZLAR[c["tur"]]["yukler"]
        anahtar = f"yuk_{gun}_{c['id']}"
        st.segmented_control(c["ad"], range(4), format_func=lambda i, e=etiket: e[i],
                             default=ev["gunluk"].get(gun, {}).get(c["id"]), key=anahtar,
                             on_change=yaz, args=(c, anahtar))


def gunun_kontrolu(ev):
    st.header("Günün bir dakikalık kontrolü")
    havuz = [(c, k) for c in ev["cihazlar"] for k in CIHAZLAR[c["tur"]]["kontroller"]]
    c, soru = havuz[(bugun().toordinal() * 5) % len(havuz)]
    gun = bugun().isoformat()
    with st.container(border=True, key="kart_kontrol"):
        st.markdown(f"**{c['ad']}:** {soru}")
        if ev["kontrol"].get(gun):
            st.caption("Bugün baktın. Yarın başka bir kontrol gelecek.")
        else:
            with st.container(horizontal=True):
                if st.button("Baktım, sorun yok"):
                    ev["kontrol"][gun] = True
                    kaydet()
                    st.rerun()
                if st.button("Bir sorun var"):
                    soruna_git(c["id"])
                    st.rerun()


def sayfa_bugun():
    ev = st.session_state.ev
    if not ev["cihazlar"]:
        karsilama(ev)
        return
    kayit = hava_al(ev["sehir"])
    hava = kayit["veri"]
    durumlar = {c["id"]: degerlendir(ev, c, hava) for c in ev["cihazlar"]}
    bekleyen = [c for c in ev["cihazlar"] if durumlar[c["id"]]["seviye"]]

    sol, sag = st.columns([2.2, 1], gap="large", vertical_alignment="bottom")
    with sol:
        st.title(tarih_yaz(bugun(), gun=True))
        n, k = len(ev["cihazlar"]), len(bekleyen)
        if any(durumlar[c["id"]]["seviye"] == 3 for c in bekleyen):
            ozet = "Kullanmaman gereken bir cihaz var. Önce onunla ilgilen."
        elif k:
            en = max(bekleyen, key=lambda c: (durumlar[c["id"]]["seviye"], durumlar[c["id"]]["skor"]))
            ozet = f"{n} cihazından {k} tanesi ilgi istiyor. Önce şuna bak: {escape(en['ad'])}."
        else:
            ozet = f"{n} cihazının hepsi yolunda."
        st.html(f'<p class="ozet">{ozet}</p>')
    with sag:
        hava_kutusu(ev["sehir"], bugun().isoformat(), kayit["zaman"])
    if ev["ornek"]:
        st.info("Bu örnek bir ev, cihazlar uydurma. Kendi evine başlamak için "
                "Cihazlarım sayfasından örneği temizle.")

    sol, sag = st.columns([1, 1.55], gap="large")
    with sol:
        yapilacaklar(ev, durumlar, hava)
        st.space("small")
        gunun_kontrolu(ev)
    with sag:
        ev_kesiti(ev, durumlar)
        st.space("small")
        for c in sorted(ev["cihazlar"], key=lambda c: (-durumlar[c["id"]]["seviye"], -durumlar[c["id"]]["skor"])):
            d = durumlar[c["id"]]
            etiket, renk, isaret = DURUM[d["seviye"]]
            fark = round(d["skor"]) - round(d["dun"])
            yon = "dünle aynı" if fark == 0 else (f"dünden {abs(fark)} {'yüksek' if fark > 0 else 'düşük'}")
            a, b = st.columns([4.6, 1], vertical_alignment="center")
            a.html(f'<div class="satir"><div><strong>{escape(c["ad"])}</strong> '
                   f'<span class="dur" style="color:{renk}">{isaret} {etiket}</span>'
                   f'<div class="soluk">{escape(". ".join(d["neden"]))}</div></div>'
                   f'<div><strong>Risk {d["skor"]:.0f}</strong><div class="soluk">{yon}</div></div></div>')
            if b.button("İncele", key=f"ac{c['id']}", width="stretch"):
                cihaz_ac(c["id"])
                st.rerun()
        st.space("medium")
        gunluk_kayit(ev)


# =====================================================================
# 7) SAYFA: CİHAZLARIM
# =====================================================================
NE_ZAMAN = {"Bu ay içinde": 10, "1-3 ay önce": 60, "3-6 ay önce": 135,
            "6-12 ay önce": 270, "Bir yıldan eski": 450, "Hatırlamıyorum": None}


@st.dialog("Cihaz ekle", width="large")
def cihaz_ekle_pencere(ev):
    tur = st.selectbox("Hangi cihaz?", list(CIHAZLAR), format_func=lambda t: CIHAZLAR[t]["ad"])
    bilgi = CIHAZLAR[tur]
    a, b = st.columns(2)
    ad = a.text_input("Ona ne diyelim?", bilgi["ad"], key=f"ad_{tur}", max_chars=30)
    oda = b.selectbox("Nerede duruyor?", ODALAR, index=ODALAR.index(bilgi["oda"]), key=f"oda_{tur}")
    marka = a.text_input("Marka ve model (isteğe bağlı)", key=f"marka_{tur}", max_chars=60)
    yas = b.number_input("Kaç yıllık?", 0, 40, 3)
    sinif = a.selectbox("Alırken hangi sınıftaydı?", list(SINIF), index=1)
    kullanim = b.selectbox("Ne kadar kullanıyorsun?", list(KULLANIM), index=1)
    etraf = st.selectbox("Çevresinde hava boşluğu var mı?", list(ETRAF))
    st.markdown("**Bu işler en son ne zaman yapıldı?**")
    cevap = {i[0]: st.selectbox(i[1], list(NE_ZAMAN), index=5, key=f"nz_{tur}_{i[0]}")
             for i in bilgi["isler"]}
    st.caption("Hatırlamadığın işin günü gelmiş sayılır.")
    if st.button("Cihazı ekle", type="primary"):
        alis = bugun() - timedelta(days=int(yas * 365.25))
        bakim = {}
        for anahtar, _, gun, *_ in bilgi["isler"]:
            once = NE_ZAMAN[cevap[anahtar]]
            once = round(gun / KULLANIM[kullanim]) if once is None else once
            bakim[anahtar] = max(alis, bugun() - timedelta(days=once))
        c = yeni_cihaz(tur, ad.strip() or bilgi["ad"], oda, marka.strip(), alis, sinif,
                       kullanim, etraf, bakim)
        ev["cihazlar"].append(c)
        kaydet()
        st.session_state.secili = c["id"]
        st.session_state.mesaj = f"{c['ad']} eklendi."
        st.rerun()


def ileri_grafik(ev, c, hava):
    """Önümüzdeki 60 gün: hiçbir şey yapılmazsa / bakımlar bugün yapılırsa."""
    g = bugun()
    gunler = [g + timedelta(days=i) for i in range(0, 61, 3)]
    yeni = {**c, "bakim": {k: g.isoformat() for k in c["bakim"]}}
    r1 = [r["skor"] for r in skorla(tuple(girdi(ev, c, d, hava) for d in gunler))]
    r2 = [r["skor"] for r in skorla(tuple(girdi(ev, yeni, d, hava) for d in gunler))]
    fig = go.Figure()
    etiket = [f"{d.day} {AYLAR[d.month - 1]}" for d in gunler]
    for ad, y, renk in [("Bakım yapılmazsa", r1, "#E0662A"), ("Bütün işler bugün yapılırsa", r2, "#1B66C9")]:
        fig.add_trace(go.Scatter(x=gunler, y=y, name=ad, mode="lines", line=dict(width=2.5, color=renk),
                                 customdata=etiket, hovertemplate="%{customdata}: %{y:.0f}"))
    for e, ad in [(ESIK_DIKKAT, "Orta"), (ESIK_ILGILEN, "Yüksek")]:
        fig.add_hline(y=e, line_dash="dot", line_color="#7D929B", line_width=1,
                      annotation_text=ad, annotation_position="top right",
                      annotation_font=dict(size=12, color="#4C6570"))
    fig.update_layout(hovermode="x unified")
    fig.update_yaxes(range=[0, max(60, max(r1) + 10)], title="Risk skoru")
    fig.update_xaxes(tickvals=gunler[::5], ticktext=etiket[::5], ticklabelstandoff=8)
    grafik(fig, 320)


def cihaz_ayrinti(ev, c, hava):
    d = degerlendir(ev, c, hava)
    g = bugun()
    etiket, renk, isaret = DURUM[d["seviye"]]
    st.header(c["ad"])
    st.html(f'<span class="baslik-dur" style="background:{renk}">{isaret} {etiket}</span> '
            f'&nbsp;{escape(". ".join(d["neden"]))}')

    sol, sag = st.columns([1.25, 1], gap="large")
    with sol:
        st.subheader(f"Bugünkü risk skoru: 100 üzerinden {d['skor']:.0f}")
        olcek(d["skor"])
        secenek = []
        gec = [b["anahtar"] for b in d["bakim"] if b["oran"] >= 1]
        yapilan = {**c, "bakim": {k: g.isoformat() if k in gec or not gec else v
                                  for k, v in c["bakim"].items()}}
        for ad, deg in [("Geciken işleri yaparsan" if gec else "Bakım işlerini bugün yaparsan",
                         {"asinma": girdi(ev, yapilan, g, hava)[3]}),
                        ("Bir hafta hafif kullanırsan", {"tork": YUK_TORK[1] + min(8, yas_yil(c, g) * .5)}),
                        ("Çevresini açarsan", {"fark": 10.0})]:
            y = skorla((girdi(ev, c, g, hava, **deg),))[0]["skor"]
            if round(d["skor"]) - round(y) >= 2:
                secenek.append((y, ad))
        if secenek:
            st.markdown("**Neyi değiştirirsen ne olur**")
            for y, ad in sorted(secenek):
                st.markdown(f"{ad}, skor **{d['skor']:.0f}** yerine **{y:.0f}** olur.")
        st.subheader("Önümüzdeki 60 gün")
        ileri_grafik(ev, c, hava)
        with st.expander("Bu skor nasıl çıktı?"):
            oda, fark, tork, asinma, tip = girdi(ev, c, g, hava)
            st.dataframe(pd.DataFrame([
                ["Bulunduğu yerin sıcaklığı", f"{oda:.0f} °C", "Air temperature"],
                ["Çevresindeki hava boşluğu", c["etraf"], f"Process temperature (fark {fark:g} K)"],
                ["Son 7 günün yükü ve cihazın yaşı", f"{yas_yil(c, g):.0f} yaşında", f"Torque ({tork:.0f} Nm)"],
                ["En çok bekleyen bakım", f"%{asinma / 2:.0f} doldu", f"Tool wear ({asinma:.0f} dk)"],
                ["Cihaz sınıfı", c["sinif"], f"Type ({tip})"]],
                columns=["Evdeki bilgi", "Değer", "Modeldeki karşılığı"]), hide_index=True)
            st.write(f"Logistic Regression {d['lr']:.0f}, Random Forest {d['rf']:.0f} verdi. "
                     "Skor ikisinin ortalamasıdır.")
            st.caption("Skor bir arıza olasılığı değildir. Modeller sentetik bir freze makinesi "
                       "verisiyle eğitildi, ev cihazlarıyla doğrulanmadı. Cihazlarını birbiriyle "
                       "ve dünle karşılaştırmak için kullan.")
    with sag:
        st.subheader("Bakım işleri")
        for b in d["bakim"]:
            with st.container(border=True, key=f"kart_is_{b['anahtar']}"):
                st.markdown(f"**{b['ad']}**")
                gec = (g - b["vade"]).days
                st.caption(f"Son: {tarih_yaz(b['son'])}. " + (
                    f"{gec} gün gecikti." if gec > 0 else "Günü bugün." if gec == 0
                    else f"Sıradaki: {tarih_yaz(b['vade'])}."))
                with st.container(horizontal=True, vertical_alignment="center"):
                    st.button("Bugün yaptım", key=f"d{c['id']}{b['anahtar']}",
                              on_click=bakim_yapildi, args=(c, b["anahtar"]))
                    with st.popover("Nasıl yapılır"):
                        st.write(b["nasil"])
                        if b["kaynak"]:
                            st.caption(f"Aralık kaynağı: [{b['kaynak'][0]}]({b['kaynak'][1]})")
                        else:
                            st.caption("Aralık genel bir öneridir. Kılavuzunda farklı yazıyorsa o geçerlidir.")
        bitis = date.fromisoformat(c["alis"]) + timedelta(days=round(365.25 * c["garanti"]))
        st.markdown(f"**Garanti:** {tarih_yaz(bitis)} tarihine kadar sürüyor. Cihazı kendin açma, "
                    "önce yetkili servisi ara." if bitis >= g else
                    f"**Garanti:** {tarih_yaz(bitis)} tarihinde bitti.")
        if st.button("Bu cihazda bir sorun var"):
            soruna_git(c["id"])
            st.rerun()

    with st.expander("Cihaz bilgilerini düzenle"):
        with st.form(f"duzen_{c['id']}"):
            a, b = st.columns(2)
            ad = a.text_input("Ad", c["ad"], max_chars=30)
            marka = b.text_input("Marka ve model", c["marka"], max_chars=60)
            oda = a.selectbox("Yeri", ODALAR, index=ODALAR.index(c["oda"]))
            alis = b.date_input("Satın alma tarihi", date.fromisoformat(c["alis"]), max_value=g,
                                min_value=date(1985, 1, 1), format="DD.MM.YYYY")
            sinif = a.selectbox("Sınıfı", list(SINIF), index=list(SINIF).index(c["sinif"]))
            kullanim = b.selectbox("Kullanım", list(KULLANIM), index=list(KULLANIM).index(c["kullanim"]))
            etraf = a.selectbox("Çevresi", list(ETRAF), index=list(ETRAF).index(c["etraf"]))
            garanti = b.number_input("Garanti süresi (yıl)", 0, 15, int(c["garanti"]))
            tarihler = {i[0]: st.date_input(f"Son: {i[1].lower()}", son_bakim(c, i[0]), max_value=g,
                                            min_value=date(1985, 1, 1), format="DD.MM.YYYY")
                        for i in isler(c)}
            if st.form_submit_button("Değişiklikleri kaydet", type="primary"):
                c.update(ad=ad.strip() or c["ad"], marka=marka.strip(), oda=oda, alis=alis.isoformat(),
                         sinif=sinif, kullanim=kullanim, etraf=etraf, garanti=garanti,
                         bakim={k: v.isoformat() for k, v in tarihler.items()})
                kaydet()
                st.session_state.mesaj = "Değişiklikler kaydedildi."
                st.rerun()
        with st.popover("Cihazı sil"):
            st.write(f"{c['ad']} ve bütün kayıtları silinecek. Bu geri alınamaz.")
            if st.button("Evet, sil", key=f"sil{c['id']}"):
                ev["cihazlar"].remove(c)
                ev["sorunlar"] = [s for s in ev["sorunlar"] if s["cihaz"] != c["id"]]
                kaydet()
                st.rerun()


def ev_ayarlari(ev):
    st.header("Ev ayarları")
    a, b = st.columns(2)
    liste = list(SEHIRLER)
    sehir = a.selectbox("Şehir", liste, index=liste.index(ev["sehir"]))
    isi = b.number_input("Evin içi genelde kaç derece?", 10, 40, int(ev["ev_sicaklik"]))
    if (sehir, isi) != (ev["sehir"], ev["ev_sicaklik"]):
        ev["sehir"], ev["ev_sicaklik"] = sehir, isi
        kaydet()
        st.rerun()
    st.caption("Kayıtların bu sayfanın adresindeki koda bağlıdır. Adresi sık kullanılanlara ekle, "
               "adresi bilen herkes bu evi görebilir. Yedek dosyası, uygulama başka bir adreste "
               "açıldığında evini geri getirir.")
    with st.container(horizontal=True, vertical_alignment="center"):
        st.download_button("Yedeği indir", json.dumps(ev, ensure_ascii=False, indent=1),
                           "bozulmadan-yedek.json", "application/json")
        with st.popover("Yedekten geri yükle"):
            f = st.file_uploader("Yedek dosyası", type="json")
            if f and st.button("Bu yedeği yükle"):
                try:
                    yeni = {**bos_ev(), **json.load(f)}
                    assert yeni["sehir"] in SEHIRLER
                    for c in yeni["cihazlar"]:
                        bakim_durumu(c, bugun())
                        girdi(yeni, c, bugun())
                        assert c["oda"] in ODALAR and c["id"] and c["ad"]
                except Exception:
                    st.error("Bu dosya bir Bozulmadan yedeği değil ya da bozulmuş. Başka bir dosya seç.")
                else:
                    st.session_state.ev = yeni
                    kaydet()
                    st.rerun()
        with st.popover("Örneği temizle" if ev["ornek"] else "Evi sıfırla"):
            st.write("Bütün cihazlar ve kayıtlar silinecek. Bu geri alınamaz.")
            if st.button("Evet, temizle"):
                st.session_state.ev = bos_ev()
                kaydet()
                st.rerun()


def sayfa_cihazlar():
    ev = st.session_state.ev
    a, b = st.columns([3, 1], vertical_alignment="bottom")
    a.title("Cihazlarım")
    if b.button("Cihaz ekle", type="primary", width="stretch"):
        cihaz_ekle_pencere(ev)
    if ev["cihazlar"]:
        adlar = {c["id"]: c["ad"] for c in ev["cihazlar"]}
        if st.session_state.get("secili") not in adlar:
            st.session_state.secili = ev["cihazlar"][0]["id"]
        sec = st.pills("Cihaz seç", list(adlar), format_func=adlar.get, label_visibility="collapsed",
                       default=st.session_state.secili,
                       key=f"pills_{st.session_state.secili}_{len(adlar)}")
        if sec and sec != st.session_state.secili:
            st.session_state.secili = sec
            st.rerun()
        c = next(c for c in ev["cihazlar"] if c["id"] == st.session_state.secili)
        cihaz_ayrinti(ev, c, hava_al(ev["sehir"])["veri"])
    else:
        st.write("Henüz cihaz yok. Çamaşır makinen ya da buzdolabınla başlayabilirsin.")
    st.divider()
    ev_ayarlari(ev)


# =====================================================================
# 8) SAYFA: SORUN ÇÖZ
# =====================================================================
def servis_notu(c, b, denenen):
    g = bugun()
    bitis = date.fromisoformat(c["alis"]) + timedelta(days=round(365.25 * c["garanti"]))
    satir = ["Merhaba, bir cihazım için servis istiyorum.", "",
             f"Cihaz: {CIHAZLAR[c['tur']]['ad']}" + (f", {c['marka']}" if c["marka"] else ""),
             f"Yaşı: yaklaşık {yas_yil(c, g):.0f} yıl",
             f"Garanti: {'sürüyor, bitiş ' if bitis >= g else 'bitti, '}{bitis:%d.%m.%Y}",
             f"Sorun: {b['ad']}"]
    if denenen:
        satir += ["Denediğim adımlar:"] + [f"- {x}" for x in denenen]
    satir += ["Bakımların son tarihleri:"] + [f"- {i[1]}: {son_bakim(c, i[0]):%d.%m.%Y}" for i in isler(c)]
    satir += ["", "Ne zaman gelebilirsiniz ve servis ücreti ne kadar?"]
    return "\n".join(satir)


def sayfa_sorun():
    ev = st.session_state.ev
    st.title("Sorun çöz")
    if not ev["cihazlar"]:
        st.write("Çözüm adımları cihazına göre değişiyor. Önce cihazını ekle.")
        if st.button("Cihaz ekle", type="primary"):
            cihaz_ekle_pencere(ev)
        return
    adlar = {c["id"]: c["ad"] for c in ev["cihazlar"]}
    ids = list(adlar)
    if st.session_state.get("sorun_cihaz") not in adlar:
        st.session_state.sorun_cihaz = ids[0]
    a, b = st.columns([1, 1.7], gap="large")
    with a:
        cid = st.selectbox("Hangi cihaz?", ids, format_func=adlar.get,
                           index=ids.index(st.session_state.sorun_cihaz))
        st.session_state.sorun_cihaz = cid
        c = next(x for x in ev["cihazlar"] if x["id"] == cid)
        belirtiler = {x["ad"]: x for x in CIHAZLAR[c["tur"]]["belirtiler"]}
        secili = st.session_state.pop("sorun_belirti", None)   # Bugün ekranından gelindiyse
        if secili in belirtiler:
            st.session_state[f"bel_{cid}"] = secili
        ad = st.radio("Ne oluyor?", list(belirtiler), index=None, key=f"bel_{cid}")
    with b:
        if not ad:
            st.write("Listeden gördüğün belirtiyi seç. Neyi hangi sırayla deneyeceğini gösterelim.")
            return
        coz(ev, c, belirtiler[ad])


def coz(ev, c, b):
    acik = next((s for s in acik_sorunlar(ev, c["id"]) if s["belirti"] == b["ad"]), None)

    def ac(denenen):
        nonlocal acik
        if not acik:
            acik = {"id": secrets.token_hex(4), "cihaz": c["id"], "belirti": b["ad"],
                    "tehlike": b["tehlike"], "tarih": bugun().isoformat(), "durum": "açık"}
            ev["sorunlar"].append(acik)
        acik["denenen"] = denenen
        kaydet()

    def kapat():
        if acik:
            acik["durum"] = "çözüldü"
            acik["kapanis"] = bugun().isoformat()
        else:
            ev["sorunlar"].append({"id": secrets.token_hex(4), "cihaz": c["id"], "belirti": b["ad"],
                                   "tehlike": b["tehlike"], "tarih": bugun().isoformat(),
                                   "kapanis": bugun().isoformat(), "durum": "çözüldü"})
        kaydet()

    if b["tehlike"]:
        maddeler = "".join(f"<li>{escape(x)}</li>" for x in b["adimlar"])
        st.html(f'<div class="tehlike" role="alert"><h3>Önce güvenlik</h3><ol>{maddeler}</ol>'
                f'<p>{escape(b["neden"])} {escape(b["servis"])}</p></div>')
        denenen = []
    else:
        st.subheader(b["ad"])
        st.write(b["neden"])
        st.markdown("**Sırayla dene, yaptığını işaretle**")
        eski = (acik or {}).get("denenen", [])
        denenen = [x for i, x in enumerate(b["adimlar"])
                   if st.checkbox(x, value=x in eski, key=f"ad_{c['id']}_{b['ad']}_{i}")]
        st.markdown(f"**Servis ne zaman gerekir?** {b['servis']}")

    with st.container(horizontal=True):
        if (acik or not b["tehlike"]) and st.button(
                "Servis kontrol etti, sorun bitti" if b["tehlike"] else "Çözüldü",
                type="secondary" if b["tehlike"] else "primary"):
            kapat()
            st.session_state.mesaj = "Çözüldü olarak kaydedildi."
            st.session_state.pop(f"not_{c['id']}", None)
            st.rerun()
        if not (acik and b["tehlike"]) and st.button(
                "Cihazı “kullanma” olarak işaretle" if b["tehlike"] else "Çözülmedi, servise not hazırla",
                type="primary" if b["tehlike"] else "secondary"):
            ac(denenen)
            st.session_state[f"not_{c['id']}"] = b["ad"]
            st.rerun()
    if st.session_state.get(f"not_{c['id']}") == b["ad"] or acik:
        metin = servis_notu(c, b, denenen)
        st.markdown("**Servise gönderebileceğin not**")
        st.code(metin, language=None, wrap_lines=True)
        st.link_button("WhatsApp'ta aç", "https://wa.me/?text=" + urllib.parse.quote(metin))
        st.caption("Alıcıyı WhatsApp'ta sen seçersin. Bu sorun çözülene kadar Bugün ekranında kalır.")
    gecmis = [s for s in ev["sorunlar"] if s["cihaz"] == c["id"] and s["durum"] == "çözüldü"]
    if gecmis:
        with st.expander("Bu cihazın geçmiş sorunları"):
            for s in reversed(gecmis):
                st.write(f"{tarih_yaz(date.fromisoformat(s['kapanis']))}: {s['belirti']}")


# =====================================================================
# 9) SAYFA: PROJE (modelin arka planı ve manipülasyon deneyi)
# =====================================================================
def cm_figure(y, pred, title):
    cm = confusion_matrix(y, pred)
    fig = px.imshow(cm, text_auto=True, color_continuous_scale=["#EAF1FA", "#1B66C9"],
                    x=["Arıza yok", "Arıza var"], y=["Arıza yok", "Arıza var"],
                    labels=dict(x="Tahmin", y="Gerçek"))
    fig.update_layout(title=title, coloraxis_showscale=False)
    grafik(fig, 320)


def sayfa_proje():
    df = load_data()
    models, X_test, y_test = train_models()
    st.title("Projenin arkasında ne var?")
    t0, t1, t2, t3 = st.tabs(["Nasıl çalışıyor", "Veri", "Modeller", "Ya bilgi yanlışsa?"])

    with t0:
        a, b = st.columns(2, gap="large")
        a.markdown("""
### Günlük ekran üç bilgiyi birleştirir
- **Model skoru:** Logistic Regression ve Random Forest'ın ortalaması
- **Bakım takvimi:** Üretici önerileri ve senin girdiğin tarihler
- **Senin gördüğün:** Bildirdiğin belirtiler skordan önce gelir

Skor her gün değişir, çünkü bakımdan bu yana geçen süre, son 7 günün yükü ve balkondaki
cihazlar için hava sıcaklığı değişir.
""")
        b.markdown("""
### Sınırlılıklar
- Veri sentetiktir ve bir freze makinesini anlatır, ev cihazını değil
- Ev bilgisini model girdilerine çeviren kurallar bizim varsayımımızdır
- Skor bir arıza olasılığı değildir, karşılaştırma için kullanılır
- Sonraki adım, gerçek ev cihazlarından veri toplayıp modeli onunla eğitmektir
""")
        st.markdown("### Evdeki bilgi modelde neye karşılık geliyor?")
        st.dataframe(pd.DataFrame([
            ["Evin ya da balkonun sıcaklığı", "Air temperature", "Kelvin'e çevrilir, veri setinin aralığında tutulur"],
            ["Cihazın çevresindeki boşluk", "Process temperature", "Havasız yerde ısı atılamaz, sıcaklık farkı 10 K'den 8,2 K'e iner"],
            ["Son 7 günün yükü ve yaş", "Torque", "Hafif 32, normal 40, ağır 52 Nm. Her yaş 0,5 Nm ekler, en çok 8"],
            ["Yük", "Rotational speed", "Veri setinde o torkta görülen tipik devir"],
            ["Bakımdan beri geçen süre", "Tool wear", "Bakım günü geldiğinde 200 dakika sayılır"],
            ["Cihaz sınıfı", "Type", "Ekonomik L, orta M, üst sınıf H"]],
            columns=["Evdeki bilgi", "Modeldeki sütun", "Kural"]), hide_index=True)

    with t1:
        oran = f"{df['Machine failure'].mean() * 100:.2f}".replace(".", ",")
        st.write(f"AI4I 2020 Predictive Maintenance Dataset, {len(df)} kayıt. Arıza oranı %{oran}.")
        col = st.selectbox("Değişken", NUM_COLS)
        d = df.assign(Durum=df["Machine failure"].map({0: "Arıza yok", 1: "Arıza var"}))
        a, b = st.columns(2)
        with a:
            fig = px.histogram(d, x=col, color="Durum", nbins=40, barmode="overlay", opacity=.75,
                               color_discrete_map=SINIF_RENK)
            fig.update_yaxes(title="Kayıt sayısı")
            grafik(fig)
        with b:
            fig = px.box(d, x="Durum", y=col, color="Durum", color_discrete_map=SINIF_RENK)
            grafik(fig, lejant=False)
        st.markdown("### Değişkenler arasındaki ilişki")
        corr = df[NUM_COLS + ["Machine failure"]].corr().round(2)
        fig = px.imshow(corr, text_auto=True, zmin=-1, zmax=1, aspect="auto",
                        color_continuous_scale=["#1B66C9", "#F2F4F5", "#E0662A"])
        fig.update_layout(coloraxis_showscale=False)
        grafik(fig, 420)
        with st.expander("Veri örneği"):
            st.dataframe(df.head(50), height=380)

    with t2:
        res = pd.DataFrame({n: evaluate(m, X_test, y_test) for n, m in models.items()}).T
        st.dataframe(res.style.format("{:.3f}"))
        uzun = res.reset_index().melt(id_vars="index", var_name="Ölçüt", value_name="Değer") \
                  .rename(columns={"index": "Model"})
        fig = px.bar(uzun, x="Ölçüt", y="Değer", color="Model", barmode="group",
                     color_discrete_map=PALETTE, text_auto=".2f")
        fig.update_yaxes(range=[0, 1.08])
        fig.update_layout(bargap=.35, bargroupgap=.05)
        grafik(fig)
        for kol, name in zip(st.columns(2), MODEL_NAMES):
            with kol:
                cm_figure(y_test, models[name].predict(X_test), name)
        st.write("Recall gerçek arızaların ne kadarının yakalandığını gösterir. Logistic Regression daha "
                 "çok arıza yakalar ama çok yanlış alarm verir. Random Forest daha az alarm verir, "
                 "bazı arızaları kaçırır. Günlük skorda ikisini bu yüzden birlikte kullandık.")

    with t3:
        st.write("Bir sensör bozulursa ya da kullanıcı yanlış bilgi girerse tahmin ne kadar kayar? "
                 "Test verisindeki değerleri değiştirip aynı modellerle yeniden ölçüyoruz.")
        a, b, c = st.columns([2, 1.3, 1.7])
        cols = a.multiselect("Değiştirilecek değişkenler", NUM_COLS, default=["Torque [Nm]"])
        ad = b.selectbox("Model", MODEL_NAMES)
        pct = c.slider("Değişim oranı (%)", -30, 30, 10, step=5)
        if not cols:
            st.warning("En az bir değişken seç.")
            return
        model = models[ad]
        X_mod = perturb(X_test, cols, pct / 100)
        base, mod = evaluate(model, X_test, y_test), evaluate(model, X_mod, y_test)
        p0, p1 = model.predict(X_test), model.predict(X_mod)
        degisen = int((p0 != p1).sum())
        m = st.columns(5)
        for i, k in enumerate(["Accuracy", "Precision", "Recall", "F1"]):
            m[i].metric(k, f"{mod[k]:.3f}", f"{mod[k] - base[k]:+.3f}")
        m[4].metric("Değişen tahmin", degisen, f"%{degisen / len(X_test) * 100:.1f}", delta_color="off",
                    delta_arrow="off")
        a, b = st.columns(2)
        with a:
            cm_figure(y_test, p0, "Değişiklikten önce")
        with b:
            cm_figure(y_test, p1, f"%{pct:+d} değişimden sonra")
        olcut = st.radio("Ölçüt", ["Recall", "F1", "Precision", "Accuracy"], horizontal=True)
        sw = sweep(tuple(cols), tuple(range(-30, 35, 5)))
        fig = px.line(sw, x="Değişim (%)", y=olcut, color="Model", markers=True,
                      color_discrete_map=PALETTE)
        fig.add_vline(x=0, line_dash="dot", line_color="#7D929B")
        fig.update_layout(hovermode="x unified")
        grafik(fig)
        with st.expander("Ayrıntılı tablo"):
            st.dataframe(sw.round(3), hide_index=True)
        st.caption("Bu bölüm bir saldırı tespit sistemi değildir, kontrollü bir girdi değişikliği deneyidir.")


# =====================================================================
# 10) AKIŞ
# =====================================================================
if not os.path.exists("ai4i2020.csv"):
    st.error("ai4i2020.csv bulunamadı. Dosyayı app.py ile aynı klasöre koyup sayfayı yenile.")
    st.stop()

P_BUGUN = st.Page(sayfa_bugun, title="Bugün", icon=":material/today:", default=True)
P_CIHAZ = st.Page(sayfa_cihazlar, title="Cihazlarım", icon=":material/local_laundry_service:", url_path="cihazlar")
P_SORUN = st.Page(sayfa_sorun, title="Sorun çöz", icon=":material/build:", url_path="sorun")
P_PROJE = st.Page(sayfa_proje, title="Proje", icon=":material/science:", url_path="proje")
sayfa = st.navigation([P_BUGUN, P_CIHAZ, P_SORUN, P_PROJE], position="top")

ev_yukle()
hedef = st.session_state.pop("git", None)
if hedef:
    st.switch_page({"cihaz": P_CIHAZ, "sorun": P_SORUN}[hedef])
if "mesaj" in st.session_state:
    st.toast(st.session_state.pop("mesaj"))
sayfa.run()

st.divider()
st.caption("Bozulmadan. Sıla Orak ve Sudenur Gaspik, İskenderun Teknik Üniversitesi Bilgisayar "
           "Mühendisliği, 2026-2027 bitirme projesi. Acil durumda 112, gaz kokusunda 187.")
