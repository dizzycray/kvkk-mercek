"""Android ikili XML (AXML) çözücü.

APK içindeki AndroidManifest.xml düz metin değildir; "chunk" denen bloklardan
oluşur. Her blok şu başlıkla başlar: tür (2 bayt), başlık boyu (2), toplam boy (4).
Bize gereken bloklar: metin havuzu, kaynak haritası ve etiket başlangıçları.
"""
import struct
from dataclasses import dataclass

METIN_HAVUZU = 0x0001
XML_DOSYASI = 0x0003
ETIKET_BASI = 0x0102
KAYNAK_HARITASI = 0x0180
UTF8_BAYRAGI = 0x100
TUR_METIN = 0x03
BOS = 0xFFFFFFFF

# Bazı karıştırıcılar öznitelik adlarını siler; kaynak kimliği yine de kalır.
BILINEN_KIMLIKLER = {0x01010003: "name", 0x01010271: "maxSdkVersion"}


class AxmlHatasi(ValueError):
    """Dosya geçerli bir ikili XML değil."""


@dataclass
class Etiket:
    ad: str
    oznitelikler: dict


def coz(veri: bytes) -> list[Etiket]:
    """İkili XML'deki etiketleri belge sırasıyla döndürür."""
    try:
        return _coz(veri)
    except (struct.error, IndexError) as hata:
        raise AxmlHatasi(f"Bozuk ikili XML: {hata}") from hata


def _coz(veri):
    tur, baslik_boyu, _ = struct.unpack_from("<HHI", veri, 0)
    if tur != XML_DOSYASI:
        raise AxmlHatasi("İkili XML imzası bulunamadı")
    metinler, kaynaklar, etiketler = [], [], []
    konum = baslik_boyu
    while konum + 8 <= len(veri):
        tur, baslik, boy = struct.unpack_from("<HHI", veri, konum)
        if boy < 8 or konum + boy > len(veri):
            raise AxmlHatasi("Blok boyu dosya sınırını aşıyor")
        if tur == METIN_HAVUZU:
            metinler = _metin_havuzu(veri, konum, baslik)
        elif tur == KAYNAK_HARITASI:
            adet = (boy - baslik) // 4
            kaynaklar = struct.unpack_from(f"<{adet}I", veri, konum + baslik)
        elif tur == ETIKET_BASI:
            etiketler.append(_etiket(veri, konum + baslik, metinler, kaynaklar))
        konum += boy
    return etiketler


def _metin_havuzu(veri, konum, baslik):
    adet, _, bayraklar, metin_basi = struct.unpack_from("<4I", veri, konum + 8)
    if adet * 4 > len(veri):
        raise AxmlHatasi("Metin havuzu adedi gerçekçi değil")
    ofsetler = struct.unpack_from(f"<{adet}I", veri, konum + baslik)
    oku = _utf8_metin if bayraklar & UTF8_BAYRAGI else _utf16_metin
    return [oku(veri, konum + metin_basi + ofset) for ofset in ofsetler]


def _utf8_metin(veri, k):
    def uzunluk(k):
        ilk = veri[k]
        return (((ilk & 0x7F) << 8) | veri[k + 1], k + 2) if ilk & 0x80 else (ilk, k + 1)

    _, k = uzunluk(k)  # karakter sayısı; bize bayt sayısı lazım
    n, k = uzunluk(k)
    return veri[k:k + n].decode("utf-8", "replace")


def _utf16_metin(veri, k):
    n = struct.unpack_from("<H", veri, k)[0]
    k += 2
    if n & 0x8000:
        n = ((n & 0x7FFF) << 16) | struct.unpack_from("<H", veri, k)[0]
        k += 2
    return veri[k:k + n * 2].decode("utf-16-le", "replace")


def _etiket(veri, k, metinler, kaynaklar):
    _, ad, oz_basi, oz_boyu, oz_adet = struct.unpack_from("<IIHHH", veri, k)
    oznitelikler = {}
    for i in range(oz_adet):
        _, oz_ad, ham, _, _, tur, deger = struct.unpack_from(
            "<IIIHBBI", veri, k + oz_basi + i * oz_boyu)
        isim = metinler[oz_ad]
        if oz_ad < len(kaynaklar):
            isim = BILINEN_KIMLIKLER.get(kaynaklar[oz_ad], isim)
        if tur == TUR_METIN:
            deger = metinler[deger]
        elif ham != BOS:
            deger = metinler[ham]
        oznitelikler[isim] = deger
    return Etiket(metinler[ad], oznitelikler)
