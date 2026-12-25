"""Metin analizinin doğruluğunu, elle etiketlenmiş metinlere karşı ölçer.

    py -m mercek.olcum hazirla metinler etiketler.csv
    py -m mercek.olcum olc metinler etiketler.csv

Ölçümün bağımsız olması için iki kural:
  1. Metinler, kalıplar geliştirilirken hiç kullanılmamış olmalı.
  2. Etiketler, programın cevabına bakmadan verilmeli. Bu yüzden "hazirla"
     programın tahminini dosyaya yazmaz.
"""
import csv
import sys
from collections import Counter
from pathlib import Path

from .analiz import beyan_ver
from .kurallar import VERI_TURLERI
from .metin import Beyan, dil_bul, html_metni

ETIKETLER = {"var": Beyan.VAR, "yok": Beyan.YOK, "inkar": Beyan.INKAR}
BASLIK = ["metin", "veri", "etiket"]


def _metinler(klasor):
    return sorted(p for p in Path(klasor).iterdir() if p.suffix.lower() in (".txt", ".html", ".htm"))


def _oku(yol):
    metin = yol.read_text(encoding="utf-8-sig")
    return html_metni(metin) if yol.suffix.lower() != ".txt" else metin


def hazirla(klasor, csv_yolu):
    """Etiket sütunu boş bir tablo oluşturur; var olan dosyanın üzerine yazmaz."""
    with open(csv_yolu, "x", encoding="utf-8-sig", newline="") as f:
        yazici = csv.writer(f, delimiter=";")
        yazici.writerow(BASLIK)
        yazici.writerows([p.name, t.ad, ""] for p in _metinler(klasor) for t in VERI_TURLERI)


def olc(klasor, csv_yolu):
    """(sayılar, hatalar) döndürür. Etiketi boş satırlar atlanır."""
    turler = {t.ad: t for t in VERI_TURLERI}
    metinler = {p.name: _oku(p) for p in _metinler(klasor)}
    sayilar, hatalar = Counter(), []
    with open(csv_yolu, encoding="utf-8-sig", newline="") as f:
        for no, satir in enumerate(csv.DictReader(f, delimiter=";"), 2):
            etiket = (satir["etiket"] or "").strip().lower().replace("â", "a").replace("ı", "i")
            if not etiket:
                sayilar["bos"] += 1
                continue
            if etiket not in ETIKETLER or satir["veri"] not in turler or satir["metin"] not in metinler:
                raise ValueError(f"{no}. satır geçersiz: {satir}")
            metin, beklenen = metinler[satir["metin"]], ETIKETLER[etiket]
            bulunan, cumle = beyan_ver(metin, turler[satir["veri"]], dil_bul(metin))
            if bulunan is beklenen:
                sonuc = "dogru"
            elif beklenen is Beyan.YOK:
                sonuc = "yanlis_eslesme"  # metinde yok, program var sandı
            elif bulunan is Beyan.YOK:
                sonuc = "kacirma"         # metinde var, program göremedi
            else:
                sonuc = "yon_hatasi"      # beyan ile inkârı karıştırdı
            sayilar[sonuc] += 1
            sayilar["gercek_yok" if beklenen is Beyan.YOK else "gercek_var"] += 1
            if sonuc != "dogru":
                hatalar.append((sonuc, satir["metin"], satir["veri"], cumle))
    return sayilar, hatalar


def _oran(pay, payda):
    return f"{pay}/{payda} (%{100 * pay / payda:.0f})" if payda else "ölçülemedi"


def main():
    for akis in (sys.stdout, sys.stderr):
        akis.reconfigure(encoding="utf-8")
    if len(sys.argv) != 4 or sys.argv[1] not in ("hazirla", "olc"):
        print(__doc__)
        return 2
    try:
        if sys.argv[1] == "hazirla":
            hazirla(*sys.argv[2:])
            print(f"Hazır: {sys.argv[3]}. Etiket sütununa var, yok veya inkar yazın.")
            return 0
        s, hatalar = olc(*sys.argv[2:])
    except (OSError, ValueError, KeyError) as hata:
        print(f"Hata: {hata}", file=sys.stderr)
        return 2
    toplam = s["gercek_var"] + s["gercek_yok"]
    print(f"Doğru: {_oran(s['dogru'], toplam)}")
    print(f"Kaçırma (metinde var, görülmedi): {_oran(s['kacirma'], s['gercek_var'])}")
    print(f"Yanlış eşleşme (metinde yok, var sanıldı): {_oran(s['yanlis_eslesme'], s['gercek_yok'])}")
    print(f"Beyan/inkâr karışması: {_oran(s['yon_hatasi'], s['gercek_var'])}")
    print(f"Etiketsiz satır: {s['bos']}")
    for hata in hatalar:
        print("  ", *hata, sep=" | ")
    return 0


if __name__ == "__main__":
    sys.exit(main())
