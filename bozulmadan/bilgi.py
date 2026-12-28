# -*- coding: utf-8 -*-
"""Cihaz bilgileri: bakım işleri, belirtiler, çözümler, şehirler.

Yeni bir cihaz eklemek için CIHAZLAR sözlüğüne aynı yapıda bir kayıt eklemek yeterlidir.
Bakım işi: (anahtar, ad, kaç günde bir, önem 0-1, nasıl yapılır, kaynak)
"""

HAIER_C = ("Haier", "https://www.haier-europe.com/tr_TR/blog/camasir-makinesi-filtresi-nasil-temizlenir/")
HAIER_B = ("Haier", "https://www.haier-europe.com/tr_TR/blog/bulasik-makinesi-kokusu-nasil-giderilir/")
SIEMENS_C = ("Siemens", "https://www.siemens-home.bsh-group.com/tr/musteri-hizmetleri/temizlik-bakim/camasir-makinesi-bakimi/camasir-makinesi/duzenli-bakim/kirec")
SIEMENS_B = ("Siemens", "https://www.siemens-home.bsh-group.com/tr/musteri-hizmetleri/temizlik-bakim/bulasik-makineleri/koruma-ve-bakim")
SIEMENS_K = ("Siemens", "https://www.siemens-home.bsh-group.com/tr/supportdetail/category/laundrycare/tumbledryers/")
ARCELIK_KM = ("Arçelik", "https://www.arcelik.com.tr/blog/kurutma-makinesi-nasil-temizlenir-sss")
ARCELIK_KL = ("Arçelik", "https://www.arcelik.com.tr/blog/klima-bakimi-ve-temizligi-nasil-yapilir")
ARCELIK_KO = ("Arçelik", "https://www.arcelik.com.tr/blog/ev-aletlerinizi-kisa-hazirlamanin-pratik-yollari")
MILLIYET_BD = ("Milliyet", "https://www.milliyet.com.tr/pembenar/galeri/yillarca-bakmadik-gormedik-buzdolabinin-arkasindaki-tel-faturanizi-dusuruyor-7468347")
GENEL = None  # Üretici kaynağı yok, genel öneri. Kılavuzdaki süre farklıysa o geçerlidir.

ODALAR = ["Yatak odası", "Banyo", "Salon", "Mutfak", "Balkon"]

# ---------- Her elektrikli cihazda ortak, tehlikeli belirtiler ----------
YANIK = {
    "ad": "Yanık kokusu, duman veya kıvılcım var", "tehlike": True,
    "neden": "Kablo, motor ya da elektronik kart aşırı ısınmış olabilir.",
    "adimlar": [
        "Cihaza dokunmadan evin sigortasından elektriği kes",
        "Duman ya da alev varsa evden çık ve 112'yi ara. Elektrikli cihaza su dökme",
        "Tehlike geçtiyse fişi çek ve servis görene kadar bir daha takma",
    ],
    "servis": "Her durumda yetkili servis çağır. Koku geçse bile cihazı deneme amaçlı çalıştırma.",
}
CARPMA = {
    "ad": "Elektrik çarpıyor veya sigorta attırıyor", "tehlike": True,
    "neden": "Cihazda elektrik kaçağı ya da kısa devre olabilir.",
    "adimlar": [
        "Cihazın metal yerlerine dokunma, önce sigortadan elektriği kes",
        "Elektrik kesikken fişi çek",
        "Kaçak akım rölesini devre dışı bırakma, sigortayı daha büyüğüyle değiştirme",
        "Çarpılan biri varsa 112'yi ara",
    ],
    "servis": "Yetkili servis çağır. Başka cihazlarda da oluyorsa elektrikçiye tesisatı ve topraklamayı kontrol ettir.",
}

CIHAZLAR = {
    "camasir": {
        "ad": "Çamaşır makinesi", "oda": "Banyo",
        "yukler": ["Hiç", "Yarım yük", "Normal", "Ağzına kadar"],
        "isler": [
            ("filtre", "Alt filtreyi temizle", 60, 1.0,
             "Fişi çek, musluğu kapat, suyun soğumasını bekle. Alt kapağı aç, önüne kap ve bez koy, "
             "filtreyi yavaşça çevirip suyu boşalt. Filtreyi yıka ve sıkıca geri tak.", HAIER_C),
            ("kirec", "Kirecini çöz", 120, 1.0,
             "Makine boşken kireç çözücüyü ambalajındaki ölçüyle kullan ve programı çalıştır. "
             "Suyun sertse süreyi kısalt.", SIEMENS_C),
            ("lastik", "Kapak lastiğini ve deterjan gözünü sil", 30, 0.5,
             "Lastiğin kıvrımlarını nemli bezle sil, deterjan gözünü çıkarıp yıka. Sonra kapağı aralık bırak.", GENEL),
        ],
        "kontroller": ["Kapak lastiğinin kıvrımında su ya da tüy birikmiş mi?",
                       "Sıkma sırasında makine yerinden oynuyor mu?",
                       "Su hortumunun bağlantısında nem var mı?"],
        "belirtiler": [
            {"ad": "Suyu boşaltmıyor", "tehlike": False,
             "neden": "En sık neden tıkalı filtre ya da bükülmüş tahliye hortumudur.",
             "adimlar": ["Fişi çek, musluğu kapat, su sıcaksa soğumasını bekle",
                         "Arkadaki tahliye hortumu bükülmüş mü bak",
                         "Alt kapağı aç, suyu kaba boşalt, filtreyi çıkarıp temizle",
                         "Filtre yuvasında para, toka gibi bir şey var mı bak",
                         "Filtreyi sıkıca tak ve yalnızca boşaltma programını çalıştır"],
             "servis": "Filtre temizken hâlâ boşaltmıyorsa ya da pompadan hiç ses gelmiyorsa."},
            {"ad": "Çok titriyor veya yürüyor", "tehlike": False,
             "neden": "Yük dengesizdir ya da ayaklar düz basmıyordur.",
             "adimlar": ["Makineyi durdur, çamaşırları elle dağıt",
                         "Tek parça ağır eşya (battaniye, halı) varsa çıkar",
                         "Makineyi köşelerinden bastır, sallanan ayağı çevirip dengele",
                         "Makine yeniyse arkadaki taşıma cıvatalarının söküldüğünden emin ol"],
             "servis": "Boşken bile sallanıyor ya da tamburdan metal sesi geliyorsa."},
            {"ad": "Kötü kokuyor", "tehlike": False,
             "neden": "Lastikte, deterjan gözünde ve filtrede biriken kir koku yapar.",
             "adimlar": ["Kapak lastiğinin kıvrımlarını sil", "Deterjan gözünü çıkarıp yıka",
                         "Alt filtreyi temizle", "Makine boşken 90 °C tambur temizleme programını çalıştır",
                         "Yıkamadan sonra kapağı aralık bırak"],
             "servis": "Koku yanık kokusuna benziyorsa bekleme, fişi çek ve servisi ara."},
            {"ad": "Altından su geliyor", "tehlike": False,
             "neden": "Filtre kapağı gevşek, hortum bağlantısı ya da kapak lastiği hasarlı olabilir.",
             "adimlar": ["Su prize yakınsa önce sigortadan elektriği kes, sonra musluğu kapat",
                         "Filtre kapağı tam sıkılmış mı bak",
                         "Musluk ve hortum bağlantılarını kuru peçeteyle kontrol et",
                         "Kapak lastiğinde yırtık var mı bak",
                         "Deterjanı azalt, fazla köpük taşma yapabilir"],
             "servis": "Suyun nereden geldiğini bulamadıysan ya da lastik yırtıksa."},
            YANIK, CARPMA],
    },
    "kurutma": {
        "ad": "Kurutma makinesi", "oda": "Banyo",
        "yukler": ["Hiç", "Yarım yük", "Normal", "Ağzına kadar"],
        "isler": [
            ("kondenser", "Kondenseri veya ısı eşanjörünü temizle", 30, 1.0,
             "Fişi çek ve makinenin soğumasını bekle. Kondenser çıkıyorsa suyla yıkayıp tamamen kurut. "
             "Çıkmayan ısı pompalı modellerde suyla yıkama, kılavuzundaki yöntemi uygula.", ARCELIK_KM),
            ("sensor", "Nem sensörünü sil", 30, 0.5,
             "Tamburun içindeki iki metal şeridi beyaz sirkeli bezle sil. Program süresini bu parça belirler.", SIEMENS_K),
        ],
        "kontroller": ["Tüy filtresi son kullanımdan sonra temizlendi mi?", "Su haznesi boş mu?",
                       "Makinenin arkasında tüy birikmiş mi?"],
        "belirtiler": [
            {"ad": "Çamaşırlar nemli kalıyor", "tehlike": False,
             "neden": "Tüy filtresi ya da kondenser hava akışını kesiyor olabilir.",
             "adimlar": ["Tüy filtresini temizle", "Su haznesini boşalt", "Kondenseri temizle",
                         "Nem sensörünü sil", "Yükü azalt, kalın ve ince kumaşları ayır"],
             "servis": "Hepsi temizken makine hiç ısınmıyorsa."},
            {"ad": "Program ortasında duruyor", "tehlike": False,
             "neden": "Su haznesi dolmuş ya da makine aşırı ısınıp kendini korumaya almış olabilir.",
             "adimlar": ["Fişi çek, bir saat soğumasını bekle", "Su haznesini boşalt",
                         "Tüy filtresi ve kondenseri temizle", "Makinenin arkasında hava boşluğu bırak"],
             "servis": "Soğuduktan sonra yine duruyorsa çalıştırmayı bırak ve servisi ara."},
            YANIK, CARPMA],
    },
    "bulasik": {
        "ad": "Bulaşık makinesi", "oda": "Mutfak",
        "yukler": ["Hiç", "Yarım yük", "Normal", "Ağzına kadar"],
        "isler": [
            ("filtre", "Filtresini yıka", 30, 1.0,
             "Fişi çek. Alt sepeti çıkar, filtreyi çevirip al, ılık suda yumuşak fırçayla yıka ve yerine kilitle.", HAIER_B),
            ("temizleyici", "Makine temizleyiciyle boş çalıştır", 45, 0.7,
             "Makine boşken temizleyiciyi koy, ambalajında yazan sıcak programı çalıştır.", SIEMENS_B),
            ("kirec", "Kirecini çöz", 365, 0.8,
             "Bulaşık makinesine uygun kireç giderici kullan. Suyun çok sertse daha sık yap.", SIEMENS_B),
        ],
        "kontroller": ["Tuz haznesi dolu mu?", "Pervaneler elle rahat dönüyor mu?", "Parlatıcı bitmiş mi?"],
        "belirtiler": [
            {"ad": "Temiz yıkamıyor", "tehlike": False,
             "neden": "Filtre kirli, pervane delikleri tıkalı ya da makine yanlış dizilmiş olabilir.",
             "adimlar": ["Filtreyi yıka", "Pervaneleri çıkar, deliklerini kürdanla aç",
                         "Pervanenin önünü kapatan tencereyi çek", "Tuz ve parlatıcıyı tamamla",
                         "Daha sıcak bir program dene"],
             "servis": "Su hiç fışkırmıyor ya da deterjan gözü açılmıyorsa."},
            {"ad": "Dibinde su kalıyor", "tehlike": False,
             "neden": "Filtre ya da tahliye hortumu tıkalıdır.",
             "adimlar": ["Fişi çek, suyu süngerle al", "Filtreyi çıkarıp yıka",
                         "Filtre yuvasında cam kırığı var mı, eldivenle bak",
                         "Tahliye hortumu bükülmüş mü bak", "Lavabo giderinin tıkalı olmadığını kontrol et"],
             "servis": "Hepsi açıkken su hâlâ gitmiyorsa."},
            {"ad": "Bardaklarda beyaz leke var", "tehlike": False,
             "neden": "Tuz bitmiştir, parlatıcı azdır ya da su sertlik ayarı yanlıştır.",
             "adimlar": ["Tuz haznesini doldur", "Parlatıcıyı tamamla",
                         "Su sertlik ayarını bölgene göre değiştir", "Kireç gidericiyle boş çalıştır"],
             "servis": "Lekeler sirkeyle silince çıkmıyorsa cam aşınmıştır, makine arızalı değildir."},
            YANIK, CARPMA],
    },
    "buzdolabi": {
        "ad": "Buzdolabı", "oda": "Mutfak",
        "yukler": ["Kapalı", "Yarı boş", "Normal", "Tıka basa"],
        "isler": [
            ("kondenser", "Arkasındaki ızgaranın tozunu al", 180, 1.0,
             "Fişi çek, dolabı öne al. Izgarayı yumuşak fırça ve süpürgeyle temizle, telleri bükme. "
             "Duvarla arasında boşluk bırak.", MILLIYET_BD),
            ("conta", "Kapı lastiğini sil ve dene", 60, 0.6,
             "Lastiği ılık sabunlu bezle sil. Kapıya kâğıt sıkıştır, kolayca çıkıyorsa lastik hava kaçırıyordur.", GENEL),
        ],
        "kontroller": ["Kapı lastiği kâğıdı sıkıca tutuyor mu?", "Dolabın arkasında bir karış boşluk var mı?",
                       "Dondurucuda buz birikmiş mi?"],
        "belirtiler": [
            {"ad": "Yeterince soğutmuyor", "tehlike": False,
             "neden": "Kapı hava kaçırıyor, arkadaki ızgara tozlu ya da dolap fazla dolu olabilir.",
             "adimlar": ["Sıcaklık ayarını kontrol et (soğutucu için 4 °C uygundur)",
                         "Kâğıt testiyle kapı lastiğini dene", "Arkadaki ızgaranın tozunu al",
                         "Hava deliklerinin önünü boşalt", "24 saat bekleyip yeniden ölç"],
             "servis": "24 saat sonra hâlâ soğumuyorsa. Bozulabilecek yiyecekleri bu sırada başka dolaba taşı."},
            {"ad": "Hiç susmadan çalışıyor", "tehlike": False,
             "neden": "Dolap ısıyı atamıyor ya da içeri sürekli sıcak hava giriyordur.",
             "adimlar": ["Dolabı fırın, petek ve güneşten uzaklaştır", "Arkadaki ızgarayı temizle",
                         "Kapı lastiğini dene", "Sıcak yemeği soğumadan koyma", "Kalın buz varsa çöz"],
             "servis": "Sürekli çalışmasına rağmen soğutmuyorsa."},
            {"ad": "İçinde veya altında su birikiyor", "tehlike": False,
             "neden": "Arka duvardaki küçük su tahliye deliği tıkanmış olabilir.",
             "adimlar": ["İç arka duvarın altındaki deliği bul", "Pipet ya da pamuklu çubukla nazikçe aç",
                         "Biraz ılık su dök, akıyor mu bak", "Yiyeceklerin arka duvara değmediğinden emin ol"],
             "servis": "Delik açıkken su birikmeye devam ediyorsa."},
            YANIK, CARPMA],
    },
    "klima": {
        "ad": "Klima", "oda": "Salon",
        "yukler": ["Hiç", "1-2 saat", "Normal", "Bütün gün"],
        "isler": [
            ("filtre", "Filtresini yıka", 30, 1.0,
             "Klimayı kapat ve elektriğini kes. Ön kapağı kaldır, filtreleri çıkar, ılık suyla yıka, "
             "gölgede tamamen kurutup tak.", ARCELIK_KL),
            ("ic_unite", "İç üniteyi temizlet", 120, 0.6,
             "Dış yüzeyi sen silebilirsin. İçteki eşanjör için yetkili servise başvur.", ARCELIK_KL),
            ("servis", "Yıllık servis bakımını yaptır", 365, 1.0,
             "Yaz ya da kış yoğunluğu başlamadan randevu al. Gaz kontrolünü yalnızca servis yapar.", ARCELIK_KL),
        ],
        "kontroller": ["Filtrede gözle görülür toz var mı?", "Dış ünitenin önü açık mı?",
                       "İç üniteden su damlıyor mu?"],
        "belirtiler": [
            {"ad": "Soğutmuyor veya ısıtmıyor", "tehlike": False,
             "neden": "En sık neden kirli filtre ya da yanlış çalışma modudur.",
             "adimlar": ["Kumandada doğru mod seçili mi bak", "Filtreleri yıkayıp kurut",
                         "Dış ünitenin önünü aç", "Kapı ve pencereleri kapat",
                         "15 dakika çalıştırıp üflenen havayı elinle kontrol et"],
             "servis": "Filtre temizken üflediği hava değişmiyorsa. Gaz eksilmiş olabilir, bunu servis ölçer."},
            {"ad": "İçeri su damlatıyor", "tehlike": False,
             "neden": "Su tahliye hortumu tıkalı ya da filtre çok kirlidir.",
             "adimlar": ["Klimayı kapat, altına kap koy", "Filtreleri yıka",
                         "Dışarıdaki tahliye hortumunun ucu açık mı bak"],
             "servis": "Hortumun ucu açıkken damlatmaya devam ediyorsa."},
            {"ad": "Kötü kokuyor", "tehlike": False,
             "neden": "İç ünitede nem ve kir birikmiştir.",
             "adimlar": ["Filtreleri yıka", "Yarım saat yalnızca fan modunda çalıştır",
                         "Kapatmadan önce birkaç dakika fanda bırak"],
             "servis": "Koku sürüyorsa iç ünite temizliği iste."},
            YANIK, CARPMA],
    },
    "kombi": {
        "ad": "Kombi", "oda": "Mutfak",
        "yukler": ["Kapalı", "Az", "Normal", "Bütün gün"],
        "isler": [
            ("servis", "Yıllık servis bakımını yaptır", 365, 1.0,
             "Yetkili servisten randevu al, baca kontrolünü de iste. Kombinin içini kendin açma.", ARCELIK_KO),
            ("basinc", "Su basıncına bak", 30, 0.5,
             "Kombi soğukken gösterge çoğu modelde 1 ile 1,5 bar arasında olmalı. Kendi kılavuzundaki değer geçerlidir.", GENEL),
        ],
        "kontroller": ["Basınç göstergesi normal aralıkta mı?", "Havalandırma menfezinin önü açık mı?",
                       "Karbonmonoksit alarmı var mı, pili dolu mu?"],
        "belirtiler": [
            {"ad": "Gaz kokusu alıyorum", "tehlike": True,
             "neden": "Doğal gaz kaçağı olabilir. Çürük sarımsak ya da çürük yumurta gibi kokar.",
             "adimlar": ["Elektrik düğmesine, fişe ve zile dokunma. Çakmak yakma",
                         "Pencereleri aç, ulaşabiliyorsan gaz vanasını kapat",
                         "Evden çık. Telefonu içeride kullanma",
                         "Dışarıdan 187 Doğal Gaz Acil hattını ara"],
             "servis": "Ekip kontrol edip izin verene kadar eve dönme, gazı açma."},
            {"ad": "Kombi açıkken başımız ağrıyor, midemiz bulanıyor", "tehlike": True,
             "neden": "Karbonmonoksit zehirlenmesi olabilir. Bu gazın kokusu ve rengi yoktur.",
             "adimlar": ["Herkesi hemen açık havaya çıkar", "Dışarıdan 112'yi ara, belirtileri anlat",
                         "Eve geri girme"],
             "servis": "İtfaiye ya da gaz ekibi izin verene kadar kombiyi çalıştırma. Sonra bacayı ve kombiyi kontrol ettir."},
            {"ad": "Su basıncı düşük", "tehlike": False,
             "neden": "Tesisattaki su zamanla azalır, petek havası almak da basıncı düşürür.",
             "adimlar": ["Kombiyi kapat, soğumasını bekle", "Alttaki doldurma musluğunu yavaşça aç",
                         "Gösterge kılavuzundaki değere gelince musluğu sıkıca kapat",
                         "Birkaç gün göstergeyi izle"],
             "servis": "Basınç birkaç günde yeniden düşüyorsa. Tesisatta kaçak olabilir."},
            {"ad": "Petekler ısınmıyor", "tehlike": False,
             "neden": "Petekte hava kalmış, vana kapalı ya da basınç düşük olabilir.",
             "adimlar": ["Petek vanaları açık mı bak", "Kombi kış modunda mı bak",
                         "Peteğin üstü soğuk, altı sıcaksa hava tahliye vidasından havasını al. Su sıcak olabilir, bez kullan",
                         "Sonra su basıncını yeniden kontrol et"],
             "servis": "Havası alındığı hâlde birden çok petek soğuksa."},
            {"ad": "Sıcak su gelmiyor", "tehlike": False,
             "neden": "Gaz ya da su vanası kapalı, basınç düşük ya da ekranda hata kodu olabilir.",
             "adimlar": ["Başka bir gazlı cihaz çalışıyor mu bak", "Su basıncına bak",
                         "Ekrandaki hata kodunu not al", "Kılavuzda yazıyorsa bir kez yeniden başlat"],
             "servis": "Aynı hata kodu yeniden çıkıyorsa. Kodu servise söyle, art arda yeniden başlatma."},
            YANIK, CARPMA],
    },
    "supurge": {
        "ad": "Elektrikli süpürge", "oda": "Yatak odası",
        "yukler": ["Hiç", "Bir oda", "Normal", "Bütün ev"],
        "isler": [
            ("filtre", "Filtresini temizle", 30, 1.0,
             "Fişi çek ya da kapat. Yıkanabilen filtreyi suyla yıka ve tamamen kurut. "
             "Yıkanmayan filtreyi değiştir, hangisi olduğu kılavuzda yazar.", GENEL),
            ("firca", "Fırçaya dolanan saçları al", 30, 0.6,
             "Fırçayı çıkar, saç ve ipleri makasla kesip temizle.", GENEL),
        ],
        "kontroller": ["Toz haznesi ya da torbası dolmuş mu?", "Fırça elle rahat dönüyor mu?",
                       "Kabloda ezik ya da soyulma var mı?"],
        "belirtiler": [
            {"ad": "Çekişi düştü", "tehlike": False,
             "neden": "Hazne dolu, filtre kirli ya da hortum tıkalıdır.",
             "adimlar": ["Hazneyi boşalt ya da torbayı değiştir", "Filtreyi temizle, kurumadan takma",
                         "Hortumu çıkarıp içine ışık tut, tıkanıklık var mı bak", "Fırçaya dolananları temizle"],
             "servis": "Hepsi temizken çekiş gelmiyorsa."},
            {"ad": "Isınıp kendiliğinden kapanıyor", "tehlike": False,
             "neden": "Hava akışı kesilince motor kendini korumaya alır.",
             "adimlar": ["Fişi çek, bir saat soğumasını bekle", "Hazneyi, filtreyi ve hortumu temizle",
                         "Yeniden dene, uzun süre aralıksız çalıştırma"],
             "servis": "Temizledikten sonra yine kapanıyorsa. Şarjlı modelde pil zayıflamış olabilir."},
            YANIK, CARPMA],
    },
}

# Şehir merkezlerinin yaklaşık koordinatları (hava durumu için)
SEHIRLER = {
    "Adana": (37.00, 35.32), "Adıyaman": (37.76, 38.28), "Afyonkarahisar": (38.76, 30.54), "Ağrı": (39.72, 43.05),
    "Aksaray": (38.37, 34.03), "Amasya": (40.65, 35.83), "Ankara": (39.93, 32.86), "Antalya": (36.89, 30.70),
    "Ardahan": (41.11, 42.70), "Artvin": (41.18, 41.82), "Aydın": (37.85, 27.85), "Balıkesir": (39.65, 27.88),
    "Bartın": (41.64, 32.34), "Batman": (37.88, 41.13), "Bayburt": (40.26, 40.23), "Bilecik": (40.14, 29.98),
    "Bingöl": (38.88, 40.50), "Bitlis": (38.40, 42.11), "Bolu": (40.74, 31.61), "Burdur": (37.72, 30.29),
    "Bursa": (40.18, 29.06), "Çanakkale": (40.15, 26.41), "Çankırı": (40.60, 33.61), "Çorum": (40.55, 34.95),
    "Denizli": (37.78, 29.09), "Diyarbakır": (37.91, 40.23), "Düzce": (40.84, 31.16), "Edirne": (41.68, 26.56),
    "Elazığ": (38.67, 39.22), "Erzincan": (39.75, 39.49), "Erzurum": (39.90, 41.27), "Eskişehir": (39.78, 30.52),
    "Gaziantep": (37.07, 37.38), "Giresun": (40.91, 38.39), "Gümüşhane": (40.46, 39.48), "Hakkâri": (37.57, 43.74),
    "Hatay (Antakya)": (36.20, 36.16), "Iğdır": (39.92, 44.05), "Isparta": (37.76, 30.55),
    "İskenderun": (36.59, 36.17), "İstanbul": (41.01, 28.98), "İzmir": (38.42, 27.14),
    "Kahramanmaraş": (37.58, 36.93), "Karabük": (41.20, 32.63), "Karaman": (37.18, 33.22), "Kars": (40.60, 43.10),
    "Kastamonu": (41.38, 33.78), "Kayseri": (38.73, 35.48), "Kırıkkale": (39.85, 33.51), "Kırklareli": (41.73, 27.22),
    "Kırşehir": (39.15, 34.17), "Kilis": (36.72, 37.12), "Kocaeli": (40.77, 29.94), "Konya": (37.87, 32.48),
    "Kütahya": (39.42, 29.98), "Malatya": (38.35, 38.31), "Manisa": (38.62, 27.43), "Mardin": (37.31, 40.74),
    "Mersin": (36.81, 34.64), "Muğla": (37.21, 28.36), "Muş": (38.73, 41.49), "Nevşehir": (38.62, 34.71),
    "Niğde": (37.97, 34.68), "Ordu": (40.98, 37.88), "Osmaniye": (37.07, 36.25), "Rize": (41.02, 40.52),
    "Sakarya": (40.77, 30.40), "Samsun": (41.29, 36.33), "Siirt": (37.93, 41.94), "Sinop": (42.03, 35.15),
    "Sivas": (39.75, 37.02), "Şanlıurfa": (37.16, 38.79), "Şırnak": (37.52, 42.46), "Tekirdağ": (40.98, 27.51),
    "Tokat": (40.31, 36.55), "Trabzon": (41.00, 39.72), "Tunceli": (39.11, 39.55), "Uşak": (38.68, 29.41),
    "Van": (38.49, 43.38), "Yalova": (40.65, 29.27), "Yozgat": (39.82, 34.80), "Zonguldak": (41.45, 31.79),
}

# Cihaz çizimleri (48x48, tek renk çizgi)
IKONLAR = {
    "camasir": '<rect x="8" y="5" width="32" height="38" rx="3"/><path d="M8 14h32M13 9.5h7"/><circle cx="24" cy="28" r="10"/><path d="M15 29c4-4 7 3 10 0s5-2 8-1"/><circle cx="34" cy="9.5" r="1.6"/>',
    "kurutma": '<rect x="8" y="5" width="32" height="38" rx="3"/><path d="M8 14h32M13 9.5h7"/><circle cx="24" cy="28" r="10"/><path d="M20 33c-3-4 3-6 0-10M27 33c-3-4 3-6 0-10"/>',
    "bulasik": '<rect x="8" y="5" width="32" height="38" rx="3"/><path d="M8 13h32M17 9h14"/><circle cx="19" cy="27" r="6"/><path d="M30 20v14M34 20v14M12 37h24"/>',
    "buzdolabi": '<rect x="12" y="3" width="24" height="40" rx="3"/><path d="M12 17h24M17 8v5M17 22v8M15 43v2M33 43v2"/>',
    "klima": '<rect x="4" y="10" width="40" height="15" rx="3"/><path d="M9 20h30M35 14.500h3M14 30c0 4-3 4-3 8M24 30c0 4-3 4-3 8M34 30c0 4-3 4-3 8"/>',
    "kombi": '<rect x="11" y="4" width="26" height="33" rx="3"/><path d="M17 37v7M24 37v7M31 37v7M24 13c5 5 6 8 6 10a6 6 0 0 1-12 0c0-3 3-4 6-10z"/>',
    "supurge": '<circle cx="15" cy="32" r="10"/><circle cx="15" cy="32" r="3"/><path d="M20 23C22 8 34 4 36 14l4 24M34 43h12l-3-5h-6z"/>',
}
