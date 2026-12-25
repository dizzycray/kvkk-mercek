"""Komut satırı: py -m mercek uygulama.apk aydinlatma.txt

Dosya verilmezse pencere açılır.
"""
import argparse
import sys
from pathlib import Path

from . import apk, rapor
from .analiz import Onem, karsilastir, ozet
from .metin import html_metni


def incele(apk_yolu, metin_yolu, yasa=None):
    """İki dosyayı okuyup (uygulama, bulgular, özet tablo) döndürür. Arayüz de bunu kullanır."""
    uygulama = apk.oku(apk_yolu)
    metin = Path(metin_yolu).read_text(encoding="utf-8-sig")
    if Path(metin_yolu).suffix.lower() in (".html", ".htm"):
        metin = html_metni(metin)
    return uygulama, karsilastir(uygulama, metin, yasa), ozet(uygulama, metin)


def main(argv=None):
    if not (sys.argv[1:] if argv is None else argv):
        from .pencere import ac
        ac()
        return 0
    for akis in (sys.stdout, sys.stderr):
        if hasattr(akis, "reconfigure"):
            akis.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="mercek", description="APK ile aydınlatma metnini karşılaştırır.")
    p.add_argument("apk", type=Path)
    p.add_argument("metin", type=Path, help="aydınlatma metni (.txt veya .html, UTF-8)")
    p.add_argument("--yasa", choices=["kvkk", "gdpr"],
                   help="belirtilmezse Türkçe metin KVKK, İngilizce metin GDPR ile incelenir")
    p.add_argument("--html", type=Path, help="HTML raporun yazılacağı dosya")
    p.add_argument("--json", action="store_true", help="çıktıyı JSON ver")
    p.add_argument("--esik", choices=["dusuk", "orta", "yuksek"],
                   help="bu önemde bulgu varsa 1 koduyla çık (CI için)")
    a = p.parse_args(argv)
    try:
        uygulama, bulgular, tablo = incele(a.apk, a.metin, a.yasa)
    except (OSError, UnicodeDecodeError, apk.ApkHatasi) as hata:
        print(f"Hata: {hata}", file=sys.stderr)
        return 2
    print((rapor.json_rapor if a.json else rapor.metin)(uygulama, bulgular, tablo))
    if a.html:
        a.html.write_text(rapor.html(uygulama, bulgular, tablo), encoding="utf-8")
    return int(bool(a.esik) and any(b.onem >= Onem[a.esik.upper()] for b in bulgular))


if __name__ == "__main__":
    sys.exit(main())
