"""APK'dan paket adını, izinleri ve sınıf adlarını çıkarır. Uygulamayı çalıştırmaz."""
import io
import re
import struct
import zipfile
import zlib
from dataclasses import dataclass, field

from . import axml

# Kötü niyetli bir APK açılınca belleği doldurmasın (zip bombası).
EN_BUYUK_DOSYA = 64 * 1024 * 1024
EN_BUYUK_PARCA = 512 * 1024 * 1024
EN_COK_PARCA = 100
DEX_ADI = re.compile(r"classes\d*\.dex")


class ApkHatasi(ValueError):
    """Dosya okunabilir bir APK değil."""


@dataclass
class Uygulama:
    paket: str
    izinler: set = field(default_factory=set)
    siniflar: set = field(default_factory=set)  # com/ornek/Sinif biçiminde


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
    except (zipfile.BadZipFile, zlib.error, RuntimeError, UnicodeDecodeError, axml.AxmlHatasi) as hata:
        raise ApkHatasi(f"APK okunamadı: {hata}") from hata


def _tek_apk(arsiv):
    uygulama = _manifest(axml.coz(_dosya(arsiv, "AndroidManifest.xml")))
    for ad in arsiv.namelist():
        if DEX_ADI.fullmatch(ad):
            uygulama.siniflar |= dex_siniflari(_dosya(arsiv, ad))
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
        elif etiket.ad in ("activity", "service", "receiver", "provider"):
            uygulama.siniflar.add(str(ad).replace(".", "/"))
    return uygulama


def dex_siniflari(veri: bytes) -> set:
    """DEX tür tablosundaki sınıf adlarını döndürür."""
    if not veri.startswith(b"dex\n"):
        raise ApkHatasi("DEX imzası bulunamadı")
    try:
        metin_adet, metin_ofs, tur_adet, tur_ofs = struct.unpack_from("<4I", veri, 0x38)
        metin_ofsetleri = struct.unpack_from(f"<{metin_adet}I", veri, metin_ofs)
        siniflar = set()
        for sira in struct.unpack_from(f"<{tur_adet}I", veri, tur_ofs):
            k = metin_ofsetleri[sira]
            while veri[k] & 0x80:  # ULEB128 uzunluğunu atla
                k += 1
            k += 1
            ad = veri[k:veri.index(b"\0", k)].decode("utf-8", "replace")
            if ad.startswith("L"):
                siniflar.add(ad[1:-1])
        return siniflar
    except (struct.error, IndexError, ValueError) as hata:
        raise ApkHatasi(f"Bozuk DEX: {hata}") from hata
