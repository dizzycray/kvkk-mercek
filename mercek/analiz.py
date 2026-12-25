"""APK bulgularını aydınlatma metniyle karşılaştırır."""
from collections import Counter
from dataclasses import dataclass
from enum import IntEnum

from .apk import Uygulama
from .kurallar import API_SINIFLARI, INTENTLER, INGILIZCE_KALIPLAR, SDKLER, VERI_TURLERI, YASALAR
from .metin import Beyan, beyan_bul, dil_bul, geciyor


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


def yasa_sec(metin: str) -> str:
    """Yasa belirtilmemişse Türkçe metin KVKK'ya, İngilizce metin GDPR'ye göre incelenir."""
    return "gdpr" if dil_bul(metin) == "en" else "kvkk"


def karsilastir(uygulama: Uygulama, metin: str, yasa: str | None = None) -> list[Bulgu]:
    dil, kural = dil_bul(metin), YASALAR[yasa or yasa_sec(metin)]
    bulgular = (_veri_turleri(uygulama, metin, dil) + _sdkler(uygulama, metin, dil, kural)
                + _unsurlar(metin, dil, kural))
    return sorted(bulgular, key=lambda b: -b.onem)


@dataclass
class Satir:
    """Özet tabloda bir veri türü."""
    ad: str
    izin: bool
    kod: bool | None  # None: kodda aranmıyor
    beyan: Beyan
    sonuc: str


def ozet(uygulama: Uygulama, metin: str) -> list[Satir]:
    """İzni istenen veya metinde geçen her veri türü için üç kaynağı yan yana koyar."""
    dil = dil_bul(metin)
    kisa_izinler = {i.rsplit(".", 1)[-1] for i in uygulama.izinler}
    satirlar = []
    for tur in VERI_TURLERI:
        izin = not kisa_izinler.isdisjoint(tur.izinler)
        beyan = beyan_ver(metin, tur, dil)[0]
        if not izin and beyan is Beyan.YOK:
            continue
        siniflar = API_SINIFLARI.get(tur.ad)
        kod = None if not siniflar else (
            any(uygulama.kullananlar.get(s) for s in siniflar)
            or INTENTLER.get(tur.ad) in uygulama.intentler)
        if not izin:
            sonuc = "Uyumlu" if beyan is Beyan.INKAR else "İzin yok"
        else:
            sonuc = {Beyan.VAR: "Uyumlu", Beyan.YOK: "Metinde eksik", Beyan.INKAR: "Çelişki"}[beyan]
        if tur.ad == "Konum" and sonuc == "Uyumlu" and _arka_plan_eksik(kisa_izinler, metin, dil):
            sonuc = "Kısmen eksik"
        satirlar.append(Satir(tur.ad, izin, kod, beyan, sonuc))
    return satirlar


def _arka_plan_eksik(kisa_izinler, metin, dil):
    return "ACCESS_BACKGROUND_LOCATION" in kisa_izinler and not geciyor(
        metin, r"\bbackground\b|\bnot (?:in use|using)" if dil == "en" else r"\barka ?plan", dil)


def beyan_ver(metin, tur, dil):
    """Metnin bu veri türü için ne dediğini ve dayanak cümleyi döndürür."""
    beyan = beyan_bul(metin, INGILIZCE_KALIPLAR[tur.ad] if dil == "en" else tur.kalip, dil)
    if tur.ozel_nitelikli and beyan[0] is Beyan.YOK:
        # "Özel nitelikli verilerinizi işlemeyiz" sağlık verisini de kapsar (md. 6).
        genel = beyan_bul(metin, r"\bspecial categor|\bsensitive (?:personal )?(?:data|information)"
                          if dil == "en" else r"\bözel nitelikli", dil)
        if genel[0] is Beyan.INKAR:
            return genel
    return beyan


def bulunan_sdkler(uygulama):
    return [s for s in SDKLER if any(_sinif_var(uygulama.tanimlilar, o) for o in s.on_ek)]


def _sinif_var(siniflar, on_ek):
    return any(c == on_ek or c.startswith((on_ek + "/", on_ek + "$")) for c in siniflar)


def _sahip(uygulama, sinif):
    """Sınıfı uygulamanın kendi kodu, bilinen SDK veya kütüphane olarak adlandırır."""
    for sdk in SDKLER:
        if sinif.startswith(tuple(o + "/" for o in sdk.on_ek)):
            return sdk.ad
    parcalar = sinif.split("/")[:-1]
    if parcalar[:2] == uygulama.paket.split(".")[:2]:
        return "uygulamanın kendi kodu"
    if len(parcalar) < 2 or any(len(p) < 3 for p in parcalar[1:3]):
        return "adı karıştırılmış kod"
    return ".".join(parcalar[:3])


def _kod_izi(uygulama, tur):
    """İznin koruduğu veriye erişen sınıfları kim kullanıyor?"""
    siniflar = API_SINIFLARI.get(tur.ad)
    if not siniflar:
        return ""
    kullananlar = set().union(*(uygulama.kullananlar.get(s, ()) for s in siniflar))
    if kullananlar:
        sahipler = Counter(_sahip(uygulama, k) for k in kullananlar)
        ilkler = [ad for ad, _ in sorted(
            sahipler.items(), key=lambda x: (x[0] != "uygulamanın kendi kodu", -x[1], x[0]))]
        fazla = f" ve {len(ilkler) - 3} kaynak daha" if len(ilkler) > 3 else ""
        return f" Kodda kullanan: {', '.join(ilkler[:3])}{fazla}."
    if INTENTLER.get(tur.ad) in uygulama.intentler:
        return " Veriyi doğrudan değil, telefonun kendi uygulamasını açarak alıyor görünüyor."
    if any(_sinif_var(uygulama.siniflar, s) for s in siniflar):
        return " İlgili sınıfın adı geçiyor ama kullanan kod bulunamadı."
    return " Kodda ilgili sınıflara rastlanmadı; izin kullanılmıyor olabilir."


def _veri_turleri(uygulama, metin, dil):
    bulgular = []
    kisa_izinler = {i.rsplit(".", 1)[-1] for i in uygulama.izinler}
    sinirlar = {i.rsplit(".", 1)[-1]: f" (yalnızca API {n} ve altı)"
                for i, n in uygulama.ust_surumler.items()}
    for tur in VERI_TURLERI:
        izinler = [i + sinirlar.get(i, "") for i in tur.izinler if i in kisa_izinler]
        beyan, cumle = beyan_ver(metin, tur, dil)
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
    if _arka_plan_eksik(kisa_izinler, metin, dil):
        bulgular.append(Bulgu(
            "ARKA_PLAN", Onem.YUKSEK, "Arka planda konum erişimi açıklanmamış",
            "İzin: ACCESS_BACKGROUND_LOCATION",
            "Uygulama kapalıyken de konum alınabildiğini açıkça yazın."))
    return bulgular


def _sdkler(uygulama, metin, dil, yasa):
    # Alıcı grubunu belirtmek yeterli olabildiği için isim eksikliği tek başına ağır değil.
    aktarim_var = geciyor(metin, r"\bthird part|\bservice provider|\brecipient" if dil == "en"
                          else r"\baktar[ıim]|\büçüncü (?:kişi|taraf)", dil)
    return [Bulgu(
        "SDK", Onem.DUSUK if aktarim_var else Onem.ORTA, f"{sdk.ad} metinde anılmıyor",
        f"Uygulamada {next(o for o in sdk.on_ek if _sinif_var(uygulama.tanimlilar, o)).replace('/', '.')} sınıfları var",
        f"Hangi verinin gittiğini ve yurt dışına aktarım olup olmadığını ({yasa.aktarim}) kontrol edin.")
        for sdk in bulunan_sdkler(uygulama) if not geciyor(metin, sdk.kalip, "en")]  # marka adları: "Insider" -> "insider"


def _unsurlar(metin, dil, yasa):
    return [Bulgu(yasa.kod, Onem.ORTA, f"Zorunlu unsur bulunamadı: {u.ad}", f"{yasa.ad} {u.madde}",
                  f"Aydınlatma metnine bu bölümü ekleyin. Dayanak: {yasa.kaynak}")
            for u in yasa.unsurlar if not geciyor(metin, u.en if dil == "en" else u.tr, dil)]
