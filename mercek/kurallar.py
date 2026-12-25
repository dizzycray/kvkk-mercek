"""Bilgi tabanı. Yeni veri türü veya SDK eklemek için yalnızca bu dosyayı değiştir.

Kalıplar, metin.sadelestir() çıktısı üzerinde çalışır: küçük harf, kesme işareti yok.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class VeriTuru:
    ad: str
    izinler: tuple
    kalip: str
    ozel_nitelikli: bool = False  # KVKK md. 6


# Veriye erişmek için kullanılan Android sınıfları. Android'in kendi sınıf adları
# karıştırılamadığı için DEX içinde açıkça görünürler. Sağlık verisi listede yok:
# SensorManager ekran döndürme gibi sıradan işlerde de kullanılır, kanıt sayılmaz.
API_SINIFLARI = {
    "Konum": ("android/location/LocationManager", "com/google/android/gms/location",),
    "Rehber": ("android/provider/ContactsContract",),
    "Kamera": ("android/hardware/Camera", "android/hardware/camera2", "androidx/camera",),
    "Mikrofon": ("android/media/AudioRecord", "android/media/MediaRecorder",),
    "SMS içeriği": ("android/provider/Telephony", "android/telephony/SmsMessage",),
    "Arama kaydı": ("android/provider/CallLog",),
    "Takvim": ("android/provider/CalendarContract",),
    "Fotoğraf ve medya": ("android/provider/MediaStore",),
    "Cihaz ve reklam kimliği": ("com/google/android/gms/ads/identifier", "android/telephony/TelephonyManager",),
}


@dataclass(frozen=True)
class Sdk:
    ad: str
    on_ek: tuple    # DEX içindeki sınıf ön ekleri; biri yeterli
    kalip: str      # aydınlatma metninde nasıl anılır


VERI_TURLERI = (
    VeriTuru("Konum", ("ACCESS_FINE_LOCATION", "ACCESS_COARSE_LOCATION",
                       "ACCESS_BACKGROUND_LOCATION"),
             r"\bkonum\b|\bkonumunuz\w*|\bkonuma eriş|\bgps\b|\blokasyon"),
    VeriTuru("Rehber", ("READ_CONTACTS", "GET_ACCOUNTS"),
             r"\brehberiniz\w*|\btelefon rehber\w*|\brehber(?:e|deki)?\b(?= (?:kişi|bilgi|veri|eriş))"
             r"|\bkişi listeniz\w*|\bkişi listesi|(?<!üçüncü )\bkişileriniz\w*"),
    VeriTuru("Kamera", ("CAMERA",), r"(?<!güvenlik )\bkamera\w*"),
    VeriTuru("Mikrofon", ("RECORD_AUDIO",), r"\bmikrofon\w*|\bses kay[ıd]\w*"),
    VeriTuru("SMS içeriği", ("READ_SMS", "RECEIVE_SMS"),
             r"\bsmsleriniz\w*|\bsms (?:içeri|oku|mesajlarınız|kutu|eriş)\w*|\bkısa mesajlarınız\w*"),
    VeriTuru("Arama kaydı", ("READ_CALL_LOG", "PROCESS_OUTGOING_CALLS"),
             r"\b(?:arama|çağrı) kay[ıd]\w*|\b(?:çağrı|telefon arama) geçmiş\w*|\barayan tarafın numara"),
    VeriTuru("Takvim", ("READ_CALENDAR",), r"\btakvim(?! (?:yılı|günü))\w*"),
    VeriTuru("Fotoğraf ve medya", ("READ_MEDIA_IMAGES", "READ_MEDIA_VIDEO",
                                    "READ_EXTERNAL_STORAGE", "MANAGE_EXTERNAL_STORAGE"),
             r"\bfotoğraf\w*|\bgaleri\w*|\bmedya dosya\w*"),
    VeriTuru("Sağlık ve hareket", ("BODY_SENSORS", "ACTIVITY_RECOGNITION"),
             r"\bsağlık (?:veri|bilgi)\w*|\bnabız|\bkalp atış\w*|\badım sayı\w*|\bfiziksel aktivite",
             ozel_nitelikli=True),
    VeriTuru("Cihaz ve reklam kimliği", ("AD_ID", "READ_PHONE_STATE", "READ_PHONE_NUMBERS"),
             r"\breklam (?:kimli|tanımlayıcı)\w*|\bcihaz (?:kimli|bilgi|tanımlayıcı)\w*|\bimei\b"),
    VeriTuru("Yüklü uygulamalar", ("QUERY_ALL_PACKAGES",), r"\b(?:yüklü|kurulu|yüklediğiniz) uygulama\w*"),
)

# Veriyi doğrudan okumadan, başka bir uygulama üzerinden alma yolları.
INTENTLER = {"Kamera": "android.media.action.IMAGE_CAPTURE"}

# Ön ek SDK'nın kendisine özgü olmalı: com/facebook altında takip yapmayan arayüz
# kütüphaneleri (Litho, Yoga, Shimmer) de var.
SDKLER = (
    Sdk("Google Firebase Analytics", ("com/google/firebase/analytics",), r"\bfirebase|\bgoogle analytics"),
    Sdk("Firebase Crashlytics", ("com/google/firebase/crashlytics",), r"\bfirebase|\bcrashlytics"),
    Sdk("Google AdMob", ("com/google/android/gms/ads/MobileAds",), r"\badmob|\bgoogle ads"),
    Sdk("Meta (Facebook) SDK", ("com/facebook/FacebookSdk", "com/facebook/FacebookActivity"), r"\bfacebook|\bmeta platforms"),
    Sdk("AppsFlyer", ("com/appsflyer",), r"\bappsflyer"),
    Sdk("Adjust", ("com/adjust/sdk",), r"\badjust\b"),
    Sdk("OneSignal", ("com/onesignal",), r"\bonesignal"),
    Sdk("Mixpanel", ("com/mixpanel",), r"\bmixpanel"),
    Sdk("Amplitude", ("com/amplitude",), r"\bamplitude"),
    Sdk("AppLovin", ("com/applovin",), r"\bapplovin"),
    Sdk("Unity Ads", ("com/unity3d/ads",), r"\bunity ads"),
    Sdk("Huawei Analytics", ("com/huawei/hms/analytics",), r"\bhuawei"),
    Sdk("Yandex AppMetrica", ("io/appmetrica",), r"\bappmetrica|\byandex"),
    Sdk("Insider", ("com/useinsider",), r"\binsider\b"),
    Sdk("Braze", ("com/braze",), r"\bbraze"),
    Sdk("Sentry", ("io/sentry",), r"\bsentry"),
    Sdk("Incognia", ("com/incognia",), r"\bincognia"),
    Sdk("HUMAN (PerimeterX)", ("com/perimeterx",), r"\bperimeterx|\bhuman security"),
    Sdk("Shake", ("com/shakebugs/shake",), r"\bshake\b"),
    Sdk("Netmera", ("com/netmera",), r"\bnetmera"),
)

# KVKK md. 10 uyarınca aydınlatmada bulunması gereken unsurlar.
ZORUNLU_UNSURLAR = (
    ("Veri sorumlusunun kimliği", "md. 10/1-a", r"\bveri sorumlusu"),
    ("İşleme amacı", "md. 10/1-b", r"\bama[cç]"),
    ("Kimlere aktarıldığı", "md. 10/1-c", r"\baktar[ıim]|\bpaylaş"),
    ("Toplama yöntemi", "md. 10/1-ç", r"\byöntem|\belektronik ortam|\botomatik"),
    ("Hukuki sebep", "md. 10/1-ç",
     r"\bhukuki sebe[bp]|\baçık rıza|\bmeşru menfaat|\bsözleşmenin (?:kurulması|ifası)"),
    ("İlgili kişinin hakları", "md. 10/1-d",
     r"\b11 ?\.? ?(?:inci )?madde|\bmadde 11\b|\bhaklarınız|\bilgili kişi\w* hak"),
)
