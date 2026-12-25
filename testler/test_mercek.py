import contextlib
import io
import tempfile
import unittest
import zipfile
from pathlib import Path

from mercek import apk, axml, kod, olcum, rapor
from mercek.__main__ import main
from mercek.iso import ISO_MADDELERI
from mercek.analiz import bulunan_sdkler, karsilastir, ozet
from mercek.kurallar import INGILIZCE_KALIPLAR, VERI_TURLERI
from mercek.metin import Beyan, beyan_bul, dil_bul, html_metni

ORNEK = Path(__file__).parent.parent / "ornek"
KALIP = {t.ad: t.kalip for t in VERI_TURLERI}


class MetinTesti(unittest.TestCase):
    def dogrula(self, cumle, tur, beklenen):
        with self.subTest(cumle=cumle):
            self.assertIs(beyan_bul(cumle, KALIP[tur])[0], beklenen)

    def test_olumlu(self):
        for c in ("Konum verinizi işlemekteyiz.", "KONUMUNUZU topluyoruz.",
                  "Konum bilginiz toplanmaktadır.", "Konumunuz işlenir.",
                  "Konum verisinin işlenmesi rızanıza bağlıdır."):
            self.dogrula(c, "Konum", Beyan.VAR)

    def test_inkar(self):
        for c in ("Konum verinizi işlememekteyiz.", "Konumunuzu toplamıyoruz.",
                  "Konum bilginiz toplanmaz.", "Konumunuza erişmeyiz.",
                  "Konum bilginiz toplanmamaktadır.", "Konum verisi talep edilmez.",
                  "Konum verinizi\nkesinlikle toplamıyoruz."):
            self.dogrula(c, "Konum", Beyan.INKAR)

    def test_kosullu_olumsuz_inkar_degil(self):
        for c in ("Rızanız olmadan konumunuzu toplamayız.",
                  "Konumunuzu reklam amacıyla kullanmayız.",
                  "Konum verinizi üçüncü kişilerle paylaşmayız."):
            self.dogrula(c, "Konum", Beyan.VAR)

    def test_yan_cumleler_karismaz(self):
        for c in ("Konumunuzu toplarız ancak rehberinize erişmeyiz.",
                  "Konumunuzu alıyoruz, rehberinize erişmiyoruz."):
            self.dogrula(c, "Konum", Beyan.VAR)
            self.dogrula(c, "Rehber", Beyan.INKAR)

    def test_benzer_kelimeler(self):
        self.dogrula("Şirket veri sorumlusu konumundadır.", "Konum", Beyan.YOK)
        self.dogrula("Kampanyalar SMS ile gönderilir.", "SMS içeriği", Beyan.YOK)
        self.dogrula("Mağazada güvenlik kamerası vardır.", "Kamera", Beyan.YOK)
        self.dogrula("YouTube arama geçmişinizi silebilirsiniz.", "Arama kaydı", Beyan.YOK)
        self.dogrula("Yüklediğiniz uygulamaları toplarız.", "Yüklü uygulamalar", Beyan.VAR)
        self.dogrula("Çağrı geçmişinizi okuruz.", "Arama kaydı", Beyan.VAR)
        self.dogrula("Takvim yılı sonunda silinir.", "Takvim", Beyan.YOK)

    def test_liste_basligindaki_inkar(self):
        liste = "Aşağıdaki verileri toplamıyoruz:\n\n- Konum\n- Kamera görüntüleri\n\nMikrofonu kullanırız."
        self.dogrula(liste, "Konum", Beyan.INKAR)
        self.dogrula(liste, "Kamera", Beyan.INKAR)
        self.dogrula(liste, "Mikrofon", Beyan.VAR)
        self.dogrula("Topladığımız veriler:\n1. Konum\n2. Kamera", "Konum", Beyan.VAR)
        self.dogrula("Toplamadığımız veriler: konum, kamera", "Konum", Beyan.INKAR)
        self.dogrula(html_metni("<p>Bunları işlemiyoruz:</p><ul><li>Konum</li></ul>"),
                     "Konum", Beyan.INKAR)

    def test_html(self):
        m = html_metni("<style>konum</style><p>Rehberinize <b>erişmiyoruz</b></p><p>Kamera</p>")
        self.assertIs(beyan_bul(m, KALIP["Konum"])[0], Beyan.YOK)
        self.assertIs(beyan_bul(m, KALIP["Rehber"])[0], Beyan.INKAR)
        self.assertIs(beyan_bul(m, KALIP["Kamera"])[0], Beyan.VAR)


class IngilizceTesti(unittest.TestCase):
    def dogrula(self, cumle, tur, beklenen):
        with self.subTest(cumle=cumle):
            self.assertIs(beyan_bul(cumle, INGILIZCE_KALIPLAR[tur], "en")[0], beklenen)

    def test_kaliplar_eksiksiz(self):
        self.assertEqual(set(INGILIZCE_KALIPLAR), set(KALIP))

    def test_dil(self):
        self.assertEqual(dil_bul("We collect your location and share it with the store."), "en")
        self.assertEqual(dil_bul("Konumunuzu siparişiniz için işliyoruz ve saklıyoruz."), "tr")

    def test_beyan(self):
        for c in ("We collect your location.", "IF YOU ALLOW IT, WE USE LOCATION.",
                  "We do not collect your location without your permission.",
                  "We do not use your location for advertising.", "We never sell your location."):
            self.dogrula(c, "Konum", Beyan.VAR)

    def test_inkar(self):
        for c in ("We do not collect your location.", "We don’t ever access your precise location.",
                  "Your location is never collected.", "No location data is stored.",
                  "We do not collect:\n- Location\n- Contacts"):
            self.dogrula(c, "Konum", Beyan.INKAR)

    def test_yan_cumle(self):
        c = "We collect your location, but we do not access your contacts."
        self.dogrula(c, "Konum", Beyan.VAR)
        self.dogrula(c, "Rehber", Beyan.INKAR)

    def test_benzer_kelimeler(self):
        self.dogrula("Your device contacts our servers.", "Rehber", Beyan.YOK)
        self.dogrula("Here is the big picture.", "Fotoğraf ve medya", Beyan.YOK)
        self.dogrula("The location of our servers is Germany.", "Konum", Beyan.YOK)
        self.dogrula("At the end of each calendar year we report.", "Takvim", Beyan.YOK)
        self.dogrula("The service supports sending text messages.", "SMS içeriği", Beyan.YOK)

    def test_yasa(self):
        bos = apk.Uygulama("a.b")
        en = "We use your data to provide the service and we share it with third parties."
        self.assertIn("GDPR Art. 13(2)(a)", [b.kanit for b in karsilastir(bos, en)])
        self.assertIn("KVKK md. 10/1-d", [b.kanit for b in karsilastir(bos, en, "kvkk")])
        self.assertIn("GDPR Art. 13(2)(d)", [b.kanit for b in karsilastir(bos, "Veri ve amaç.", "gdpr")])

    def test_marka_adi_turkce_metinde(self):
        uygulama = apk.Uygulama("a.b", tanimlilar={"com/useinsider/insider/Insider"})
        self.assertNotIn("SDK", [b.kod for b in karsilastir(uygulama, "Insider ile ve bir hizmet için")])


class OlcumTesti(unittest.TestCase):
    def test_hazirla_ve_olc(self):
        with tempfile.TemporaryDirectory() as g:
            tablo = Path(g) / "etiketler.csv"
            (Path(g) / "a.txt").write_text(
                "Konumunuzu ve kameranızı bir hizmet için kullanırız. Rehberinize erişmiyoruz.",
                encoding="utf-8")
            olcum.hazirla(g, tablo)
            with self.assertRaises(FileExistsError):
                olcum.hazirla(g, tablo)
            metin = tablo.read_text(encoding="utf-8-sig")
            for tur, etiket in (("Konum", "var"), ("Rehber", "VAR"), ("Kamera", "yok"), ("Takvim", "inkâr")):
                metin = metin.replace(f";{tur};", f";{tur};{etiket}")
            tablo.write_text(metin, encoding="utf-8-sig")
            sayilar, hatalar = olcum.olc(g, tablo)
        self.assertEqual({h[0]: h[2] for h in hatalar},
                         {"yon_hatasi": "Rehber", "yanlis_eslesme": "Kamera", "kacirma": "Takvim"})
        self.assertEqual((sayilar["dogru"], sayilar["bos"]), (1, 7))


class ApkTesti(unittest.TestCase):
    """aapt2 ve d8 ile üretilmiş gerçek biçimli APK üzerinde uçtan uca."""

    @classmethod
    def setUpClass(cls):
        cls.uygulama = apk.oku(ORNEK / "ornek.apk")
        cls.metin = (ORNEK / "aydinlatma.txt").read_text(encoding="utf-8")

    def test_manifest_ve_dex(self):
        self.assertEqual(self.uygulama.paket, "com.ornek.kampusyemek")
        self.assertEqual(len(self.uygulama.izinler), 6)
        self.assertIn("com/facebook/FacebookSdk", self.uygulama.siniflar)

    def test_bulgular(self):
        bulgular = karsilastir(self.uygulama, self.metin)
        self.assertEqual(sorted((b.kod, b.onem.name) for b in bulgular), [
            ("ARKA_PLAN", "YUKSEK"), ("BEYANSIZ", "ORTA"), ("CELISKI", "YUKSEK"),
            ("FAZLA_BEYAN", "BILGI"), ("MD10", "ORTA"), ("SDK", "DUSUK"), ("SDK", "DUSUK")])
        baslik = {b.kod: b.baslik for b in bulgular}
        self.assertIn("Rehber", baslik["CELISKI"])
        self.assertIn("Mikrofon", baslik["BEYANSIZ"])
        self.assertIn("Takvim", baslik["FAZLA_BEYAN"])
        self.assertIn("hakları", baslik["MD10"])

    def test_ingilizce_ornek(self):
        metin = (ORNEK / "privacy_en.txt").read_text(encoding="utf-8")
        bulgular = {(b.kod, b.kanit if b.kod == "GDPR13" else b.baslik.split(":")[0])
                    for b in karsilastir(self.uygulama, metin) if b.kod != "SDK"}
        self.assertEqual(bulgular, {
            ("CELISKI", "Rehber"), ("BEYANSIZ", "Mikrofon"),
            ("ARKA_PLAN", "Arka planda konum erişimi açıklanmamış"),
            ("GDPR13", "GDPR Art. 13(2)(a)"), ("GDPR13", "GDPR Art. 13(2)(d)")})

    def test_kod_izi(self):
        kanit = {b.kod: b.kanit for b in karsilastir(self.uygulama, self.metin)}
        self.assertIn("Kodda kullanan: uygulamanın kendi kodu", kanit["CELISKI"])
        self.assertIn("rastlanmadı", kanit["BEYANSIZ"])

    def test_arayuz_kutuphanesi_sdk_sayilmaz(self):
        uygulama = apk.Uygulama("a.b", tanimlilar={
            "com/facebook/litho/LithoView", "com/google/android/gms/ads/identifier/AdvertisingIdClient"})
        self.assertNotIn("SDK", [b.kod for b in karsilastir(uygulama, "")])

    def test_yalnizca_adi_gecen_sdk_sayilmaz(self):
        self.assertEqual(bulunan_sdkler(apk.Uygulama("a.b", siniflar={"com/appsflyer/AppsFlyerLib"})), [])
        self.assertEqual(len(bulunan_sdkler(self.uygulama)), 2)

    def test_eski_surumle_sinirli_izin_ve_intent(self):
        uygulama = apk.Uygulama("a.b", {"x.READ_EXTERNAL_STORAGE", "x.CAMERA"},
                                ust_surumler={"x.READ_EXTERNAL_STORAGE": 32},
                                intentler={"android.media.action.IMAGE_CAPTURE"})
        kanit = " ".join(b.kanit for b in karsilastir(uygulama, ""))
        self.assertIn("API 32 ve altı", kanit)
        self.assertIn("kendi uygulamasını açarak", kanit)

    def test_ozet_tablo(self):
        tablo = {s.ad: (s.kod, s.sonuc) for s in ozet(self.uygulama, self.metin)}
        self.assertEqual(tablo, {
            "Konum": (False, "Kısmen eksik"), "Rehber": (True, "Çelişki"), "Kamera": (False, "Uyumlu"),
            "Mikrofon": (False, "Metinde eksik"), "Takvim": (False, "İzin yok")})

    def test_ozet_dogru_inkar_uyumludur(self):
        self.assertEqual(ozet(apk.Uygulama("a.b"), "Konumunuzu toplamıyoruz.")[0].sonuc, "Uyumlu")

    def test_kullanan_sinif(self):
        self.assertEqual(self.uygulama.kullananlar,
                         {"android/provider/ContactsContract": {"com/ornek/kampusyemek/Rehber"}})
        self.assertEqual(len(kod.UZUNLUK), 256)

    def test_parcali_paket(self):
        with tempfile.TemporaryDirectory() as g:
            yol = Path(g) / "ornek.xapk"
            with zipfile.ZipFile(yol, "w") as z:
                z.write(ORNEK / "ornek.apk", "base.apk")
                z.write(ORNEK / "ornek.apk", "split.apk")
            self.assertEqual(apk.oku(yol), self.uygulama)

    def test_ozel_nitelikli_genel_inkar(self):
        uygulama = apk.Uygulama("a.b", {"android.permission.BODY_SENSORS"})
        kodlar = [b.kod for b in karsilastir(
            uygulama, "Özel nitelikli kişisel verilerinizi toplamaz ve işlemez.")]
        self.assertIn("CELISKI", kodlar)

    def test_iso_maddeleri(self):
        kodlar = {"CELISKI", "BEYANSIZ", "ARKA_PLAN", "SDK", "MD10", "GDPR13", "FAZLA_BEYAN"}
        self.assertLessEqual(set(ISO_MADDELERI), kodlar, "Bulgu kodu yanlış yazılmış")
        bulgular = karsilastir(self.uygulama, self.metin)
        self.assertIn(ISO_MADDELERI["CELISKI"], rapor.metin(self.uygulama, bulgular))
        self.assertIn(ISO_MADDELERI["CELISKI"], rapor.html(self.uygulama, bulgular))

    def test_html_kacislama(self):
        kotu = apk.Uygulama(paket="<script>alert(1)</script>")
        self.assertNotIn("<script>", rapor.html(kotu, []))

    def test_cikis_kodlari(self):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            yollar = [str(ORNEK / "ornek.apk"), str(ORNEK / "aydinlatma.txt")]
            self.assertEqual(main(yollar), 0)
            self.assertEqual(main(yollar + ["--esik", "yuksek"]), 1)
            self.assertEqual(main([yollar[1], yollar[1]]), 2)

    def test_bozuk_girdiler_duzgun_hata_verir(self):
        with zipfile.ZipFile(ORNEK / "ornek.apk") as z:
            manifest, dex = z.read("AndroidManifest.xml"), z.read("classes.dex")
        for n in range(0, len(manifest), 7):
            with contextlib.suppress(axml.AxmlHatasi):
                axml.coz(manifest[:n])
        for n in range(0, len(dex), 7):
            with contextlib.suppress(kod.DexHatasi):
                kod.Dex(dex[:n]).kullananlar(apk.ARANANLAR)
        with tempfile.TemporaryDirectory() as g:
            yol = Path(g) / "bos.apk"
            with zipfile.ZipFile(yol, "w") as z:
                z.writestr("a", "b")
            with self.assertRaises(apk.ApkHatasi):
                apk.oku(yol)


if __name__ == "__main__":
    unittest.main()
