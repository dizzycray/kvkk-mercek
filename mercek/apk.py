"""APK'dan paket adını, izinleri ve sınıf adlarını çıkarır. Uygulamayı çalıştırmaz."""
import io
import re
import zipfile
import zlib
from dataclasses import dataclass, field

from . import axml
from .kod import Dex, DexHatasi
from .kurallar import API_SINIFLARI, INTENTLER

# Kötü niyetli bir APK açılınca belleği doldurmasın (zip bombası).
EN_BUYUK_DOSYA = 64 * 1024 * 1024
EN_BUYUK_PARCA = 512 * 1024 * 1024
EN_COK_PARCA = 100
ARANANLAR = [s for siniflar in API_SINIFLARI.values() for s in siniflar]
DEX_ADI = re.compile(r"classes\d*\.dex")


class ApkHatasi(ValueError):
    """Dosya okunabilir bir APK değil."""


@dataclass
class Uygulama:
    paket: str
    izinler: set = field(default_factory=set)
    siniflar: set = field(default_factory=set)  # com/ornek/Sinif biçiminde
    tanimlilar: set = field(default_factory=set)  # kodu pakette bulunan sınıflar
    ust_surumler: dict = field(default_factory=dict)  # izin -> istendiği son Android API düzeyi
    intentler: set = field(default_factory=set)
    kullananlar: dict = field(default_factory=dict)  # hassas sınıf -> onu kullanan sınıflar

    def ekle(self, kullananlar):
        for hedef, siniflar in kullananlar.items():
            self.kullananlar.setdefault(hedef, set()).update(siniflar)


def oku(yol) -> Uygulama:
    try:
        with zipfile.ZipFile(yol) as arsiv:
            adlar = arsiv.namelist()
            parcalar = [ad for ad in adlar if ad.lower().endswith(".apk")]
            if "AndroidManifest.xml" in adlar or not parcalar:
                return _tek_apk(arsiv)
            return _parcali(arsiv, parcalar)
    except KeyError as hata:
        raise ApkHatasi("AndroidManifest.xml yok; bu bir APK değil") from hata
    except (zipfile.BadZipFile, zlib.error, RuntimeError, UnicodeDecodeError,
            axml.AxmlHatasi, DexHatasi) as hata:
        raise ApkHatasi(f"APK okunamadı: {hata}") from hata


def _tek_apk(arsiv):
    uygulama = _manifest(axml.coz(_dosya(arsiv, "AndroidManifest.xml")))
    for ad in arsiv.namelist():
        if DEX_ADI.fullmatch(ad):
            veri = _dosya(arsiv, ad)
            dex = Dex(veri)
            uygulama.tanimlilar |= dex.tanimlananlar()
            uygulama.intentler |= {i for i in INTENTLER.values() if i.encode() in veri}
            uygulama.siniflar |= dex.siniflar()
            uygulama.ekle(dex.kullananlar(ARANANLAR))
    return uygulama


def _parcali(arsiv, adlar):
    """XAPK, APKS ve APKM: içinde birden çok APK bulunan zip dosyaları."""
    if len(adlar) > EN_COK_PARCA:
        raise ApkHatasi("Pakette çok fazla APK var")
    toplam = Uygulama(paket="?")
    for ad in adlar:
        with zipfile.ZipFile(io.BytesIO(_dosya(arsiv, ad, EN_BUYUK_PARCA))) as ic:
            parca = _tek_apk(ic)
        if toplam.paket == "?":
            toplam.paket = parca.paket
        elif parca.paket != toplam.paket:
            raise ApkHatasi("Pakette birden fazla farklı uygulama var")
        toplam.izinler |= parca.izinler
        toplam.siniflar |= parca.siniflar
        toplam.tanimlilar |= parca.tanimlilar
        toplam.intentler |= parca.intentler
        toplam.ust_surumler.update(parca.ust_surumler)
        toplam.ekle(parca.kullananlar)
    return toplam


def _dosya(arsiv, ad, sinir=EN_BUYUK_DOSYA):
    with arsiv.open(ad) as akis:
        veri = akis.read(sinir + 1)
    if len(veri) > sinir:
        raise ApkHatasi(f"{ad} izin verilen boyuttan büyük")
    return veri


def _manifest(etiketler):
    uygulama = Uygulama(paket="?")
    for etiket in etiketler:
        ad = etiket.oznitelikler.get("name")
        if etiket.ad == "manifest":
            uygulama.paket = str(etiket.oznitelikler.get("package", "?"))
        elif etiket.ad in ("uses-permission", "uses-permission-sdk-23"):
            uygulama.izinler.add(str(ad))
            if "maxSdkVersion" in etiket.oznitelikler:
                uygulama.ust_surumler[str(ad)] = etiket.oznitelikler["maxSdkVersion"]
        elif etiket.ad in ("activity", "service", "receiver", "provider"):
            uygulama.siniflar.add(str(ad).replace(".", "/"))
    return uygulama
