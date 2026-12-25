"""DEX bayt kodunu tarayıp hassas bir Android sınıfını hangi sınıfın kullandığını bulur.

Bir sınıf adının tür tablosunda geçmesi, onu kimin kullandığını söylemez. Bunu
öğrenmek için metotların komutları okunur ve her komutun gösterdiği tür, alan
veya metot çözülür. Kod çalıştırılmaz.

Hız için önce ucuz bir eleme yapılır: metodun içinde aranan sıra numaralarından
hiçbiri geçmiyorsa komutları tek tek çözülmez.
"""
import struct
import sys
from array import array

# Dalvik komutlarının uzunluğu (16 bitlik birim). Sıra: işlem kodu 0x00-0xff.
_UZUNLUKLAR = (
    ((0x00, 0x01), 1), ((0x02, 0x02), 2), ((0x03, 0x03), 3), ((0x04, 0x04), 1),
    ((0x05, 0x05), 2), ((0x06, 0x06), 3), ((0x07, 0x07), 1), ((0x08, 0x08), 2),
    ((0x09, 0x09), 3), ((0x0A, 0x12), 1), ((0x13, 0x13), 2), ((0x14, 0x14), 3),
    ((0x15, 0x16), 2), ((0x17, 0x17), 3), ((0x18, 0x18), 5), ((0x19, 0x1A), 2),
    ((0x1B, 0x1B), 3), ((0x1C, 0x1C), 2), ((0x1D, 0x1E), 1), ((0x1F, 0x20), 2),
    ((0x21, 0x21), 1), ((0x22, 0x23), 2), ((0x24, 0x26), 3), ((0x27, 0x28), 1),
    ((0x29, 0x29), 2), ((0x2A, 0x2C), 3), ((0x2D, 0x3D), 2), ((0x3E, 0x43), 1),
    ((0x44, 0x6D), 2), ((0x6E, 0x72), 3), ((0x73, 0x73), 1), ((0x74, 0x78), 3),
    ((0x79, 0x8F), 1), ((0x90, 0xAF), 2), ((0xB0, 0xCF), 1), ((0xD0, 0xE2), 2),
    ((0xE3, 0xF9), 1), ((0xFA, 0xFB), 4), ((0xFC, 0xFD), 3), ((0xFE, 0xFF), 2),
)
UZUNLUK = [boy for (ilk, son), boy in _UZUNLUKLAR for _ in range(ilk, son + 1)]

TUR_KOMUTLARI = {0x1C, 0x1F, 0x20, 0x22, 0x23}
ALAN_KOMUTLARI = set(range(0x52, 0x6E))
METOT_KOMUTLARI = set(range(0x6E, 0x73)) | set(range(0x74, 0x79))


class DexHatasi(ValueError):
    """Dosya okunabilir bir DEX değil."""


class Dex:
    def __init__(self, veri: bytes):
        if not veri.startswith(b"dex\n"):
            raise DexHatasi("DEX imzası bulunamadı")
        self.veri = veri
        try:
            (metin_adet, metin_ofs, tur_adet, tur_ofs, _, _, self.alan_adet, self.alan_ofs,
             self.metot_adet, self.metot_ofs, self.sinif_adet, self.sinif_ofs) = \
                struct.unpack_from("<12I", veri, 0x38)
            ofsetler = struct.unpack_from(f"<{metin_adet}I", veri, metin_ofs)
            self.turler = [self._metin(ofsetler[i])
                           for i in struct.unpack_from(f"<{tur_adet}I", veri, tur_ofs)]
        except (struct.error, IndexError, ValueError) as hata:
            raise DexHatasi(f"Bozuk DEX: {hata}") from hata

    def _metin(self, k):
        _, k = self._uleb(k)
        return self.veri[k:self.veri.index(b"\0", k)].decode("utf-8", "replace")

    def _uleb(self, k):
        sonuc = kaydir = 0
        while True:
            bayt = self.veri[k]
            k += 1
            sonuc |= (bayt & 0x7F) << kaydir
            if bayt < 0x80:
                return sonuc, k
            kaydir += 7
            if kaydir > 28:
                raise DexHatasi("Bozuk DEX: sayı çok uzun")

    def siniflar(self) -> set:
        """Kodda adı geçen sınıflar (com/ornek/Sinif biçiminde)."""
        return {t[1:-1] for t in self.turler if t.startswith("L")}

    def tanimlananlar(self) -> set:
        """Kodu bu DEX'in içinde bulunan sınıflar.

        Bir SDK'nın adı, SDK pakette olmadan da geçebilir: izin yönetimi
        kütüphaneleri pek çok SDK'nın sınıfına isteğe bağlı olarak başvurur.
        """
        try:
            return {self.turler[struct.unpack_from("<I", self.veri, self.sinif_ofs + i * 32)[0]][1:-1]
                    for i in range(self.sinif_adet)}
        except (struct.error, IndexError) as hata:
            raise DexHatasi(f"Bozuk DEX: {hata}") from hata

    def kullananlar(self, on_ekler) -> dict:
        """{aranan sınıf ön eki: onu kullanan sınıfların kümesi}"""
        try:
            return self._kullananlar(on_ekler)
        except (struct.error, IndexError) as hata:
            raise DexHatasi(f"Bozuk DEX kodu: {hata}") from hata

    def _kullananlar(self, on_ekler):
        turler = {}
        for i, tur in enumerate(self.turler):
            for on_ek in on_ekler:
                if tur == f"L{on_ek};" or tur.startswith((f"L{on_ek}/", f"L{on_ek}$")):
                    turler[i] = on_ek
        if not turler:
            return {}

        # Alan ve metot kayıtları 8 bayttır; ilk 2 bayt ait oldukları türdür.
        def uyeler(ofs, adet):
            sahipler = struct.unpack_from("<" + "H6x" * adet, self.veri, ofs)
            return {i: turler[s] for i, s in enumerate(sahipler) if s in turler}

        alanlar = uyeler(self.alan_ofs, self.alan_adet)
        metotlar = uyeler(self.metot_ofs, self.metot_adet)
        hedefler = turler.keys() | alanlar.keys() | metotlar.keys()
        sonuc = {}
        for i in range(self.sinif_adet):
            kayit = struct.unpack_from("<8I", self.veri, self.sinif_ofs + i * 32)
            kullanan = self.turler[kayit[0]][1:-1]
            if not kayit[6] or kayit[0] in turler:
                continue  # kodu yok ya da aranan sınıfın kendisi
            for kod in self._metot_kodlari(kayit[6]):
                if hedefler.isdisjoint(kod):
                    continue
                for on_ek in _coz(kod, turler, alanlar, metotlar):
                    sonuc.setdefault(on_ek, set()).add(kullanan)
        return sonuc

    def _metot_kodlari(self, k):
        adetler = []
        for _ in range(4):
            adet, k = self._uleb(k)
            adetler.append(adet)
        for _ in range((adetler[0] + adetler[1]) * 2):
            _, k = self._uleb(k)
        for _ in range(adetler[2] + adetler[3]):
            _, k = self._uleb(k)
            _, k = self._uleb(k)
            kod_ofs, k = self._uleb(k)
            if kod_ofs:
                boy = struct.unpack_from("<I", self.veri, kod_ofs + 12)[0]
                birimler = array("H")
                birimler.frombytes(self.veri[kod_ofs + 16:kod_ofs + 16 + boy * 2])
                if sys.byteorder == "big":
                    birimler.byteswap()
                yield birimler


def _coz(kod, turler, alanlar, metotlar):
    bulunan, k = set(), 0
    while k < len(kod):
        birim = kod[k]
        islem = birim & 0xFF
        if islem == 0 and birim:  # komut değil, switch veya dizi verisi
            k += _veri_boyu(kod, k, birim)
            continue
        if islem in METOT_KOMUTLARI:
            tablo = metotlar
        elif islem in ALAN_KOMUTLARI:
            tablo = alanlar
        elif islem in TUR_KOMUTLARI:
            tablo = turler
        else:
            tablo = None
        if tablo and k + 1 < len(kod) and kod[k + 1] in tablo:
            bulunan.add(tablo[kod[k + 1]])
        k += UZUNLUK[islem]
    return bulunan


def _veri_boyu(kod, k, birim):
    if birim == 0x0100:
        return kod[k + 1] * 2 + 4
    if birim == 0x0200:
        return kod[k + 1] * 4 + 2
    if birim == 0x0300:
        adet = kod[k + 2] | (kod[k + 3] << 16)
        return (adet * kod[k + 1] + 1) // 2 + 4
    return 1
