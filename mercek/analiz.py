"""APK bulgularını aydınlatma metniyle karşılaştırır."""
from dataclasses import dataclass
from enum import IntEnum

from .apk import Uygulama
from .kurallar import API_SINIFLARI, SDKLER, VERI_TURLERI, ZORUNLU_UNSURLAR
from .metin import Beyan, beyan_bul, geciyor


class Onem(IntEnum):
    BILGI = 0
    DUSUK = 1
    ORTA = 2
    YUKSEK = 3

    @property
    def etiket(self):
        return ("BİLGİ", "DÜŞÜK", "ORTA", "YÜKSEK")[self]


@dataclass
class Bulgu:
    kod: str
    onem: Onem
    baslik: str
    kanit: str
    oneri: str


def karsilastir(uygulama: Uygulama, metin: str) -> list[Bulgu]:
    bulgular = _veri_turleri(uygulama, metin) + _sdkler(uygulama, metin) + _unsurlar(metin)
    return sorted(bulgular, key=lambda b: -b.onem)


def bulunan_sdkler(uygulama):
    return [s for s in SDKLER if _sinif_var(uygulama, s.on_ek)]


def _sinif_var(uygulama, on_ek):
    return any(c == on_ek or c.startswith((on_ek + "/", on_ek + "$")) for c in uygulama.siniflar)


def _kod_izi(uygulama, tur):
    """İznin koruduğu veriye erişen sınıflar kodda geçiyor mu?"""
    siniflar = API_SINIFLARI.get(tur.ad)
    if not siniflar:
        return ""
    bulunan = [s.rsplit("/", 1)[-1] for s in siniflar if _sinif_var(uygulama, s)]
    if bulunan:
        return f" Kodda iz var: {', '.join(bulunan)}."
    return " Kodda ilgili sınıflara rastlanmadı; izin kullanılmıyor olabilir."


def _veri_turleri(uygulama, metin):
    bulgular = []
    kisa_izinler = {i.rsplit(".", 1)[-1] for i in uygulama.izinler}
    for tur in VERI_TURLERI:
        izinler = [i for i in tur.izinler if i in kisa_izinler]
        beyan, cumle = beyan_bul(metin, tur.kalip)
        if tur.ozel_nitelikli and beyan is Beyan.YOK:
            # "Özel nitelikli verilerinizi işlemeyiz" sağlık verisini de kapsar (md. 6).
            genel = beyan_bul(metin, r"\bözel nitelikli")
            if genel[0] is Beyan.INKAR:
                beyan, cumle = genel
        if izinler and beyan is Beyan.INKAR:
            bulgular.append(Bulgu(
                "CELISKI", Onem.YUKSEK, f"{tur.ad}: metin inkâr ediyor, uygulama izin istiyor",
                f"İzin: {', '.join(izinler)}. Metin: “{cumle}”." + _kod_izi(uygulama, tur),
                "İzni kaldırın ya da metni gerçeğe uygun hale getirin."))
        elif izinler and beyan is Beyan.YOK:
            bulgular.append(Bulgu(
                "BEYANSIZ", Onem.YUKSEK if tur.ozel_nitelikli else Onem.ORTA,
                f"{tur.ad}: izin var, metinde hiç geçmiyor",
                f"İzin: {', '.join(izinler)}." + _kod_izi(uygulama, tur),
                "Bu veri işleniyorsa metne ekleyin; işlenmiyorsa izni kaldırın."))
        elif not izinler and beyan is Beyan.VAR:
            bulgular.append(Bulgu(
                "FAZLA_BEYAN", Onem.BILGI, f"{tur.ad}: metinde var, uygulama izni istemiyor",
                f"Metin: “{cumle}”",
                "Metin başka bir ürünü kapsıyor veya güncel değil olabilir."))
    if ("ACCESS_BACKGROUND_LOCATION" in kisa_izinler
            and not geciyor(metin, r"\barka ?plan")):
        bulgular.append(Bulgu(
            "ARKA_PLAN", Onem.YUKSEK, "Arka planda konum erişimi açıklanmamış",
            "İzin: ACCESS_BACKGROUND_LOCATION",
            "Uygulama kapalıyken de konum alınabildiğini açıkça yazın."))
    return bulgular


def _sdkler(uygulama, metin):
    # Alıcı grubunu belirtmek yeterli olabildiği için isim eksikliği tek başına ağır değil.
    aktarim_var = geciyor(metin, r"\baktar[ıim]|\büçüncü (?:kişi|taraf)")
    return [Bulgu(
        "SDK", Onem.DUSUK if aktarim_var else Onem.ORTA, f"{sdk.ad} metinde anılmıyor",
        f"Uygulamada {sdk.on_ek.replace('/', '.')} sınıfları var",
        "Hangi verinin gittiğini ve yurt dışına aktarım olup olmadığını (md. 9) kontrol edin.")
        for sdk in bulunan_sdkler(uygulama) if not geciyor(metin, sdk.kalip)]


def _unsurlar(metin):
    return [Bulgu("MD10", Onem.ORTA, f"Zorunlu unsur bulunamadı: {ad}", f"KVKK {madde}",
                  "Aydınlatma metnine bu bölümü ekleyin.")
            for ad, madde, kalip in ZORUNLU_UNSURLAR if not geciyor(metin, kalip)]
