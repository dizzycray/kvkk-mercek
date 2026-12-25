"""Bulguları metin, JSON ve HTML olarak yazar."""
import json
from html import escape

from .iso import ilgili_madde

UYARI = ("Bu rapor otomatik bir ön incelemedir, hukuki görüş değildir. İzin istenmesi, "
         "verinin gerçekten işlendiğini tek başına kanıtlamaz. ISO maddeleri bilgi amaçlıdır, "
         "uygunluk değerlendirmesi değildir.")


KOD = {True: "var", False: "yok", None: "bakılmadı"}


def _satir(s):
    return s.ad, "var" if s.izin else "yok", KOD[s.kod], s.beyan.value, s.sonuc


BASLIKLAR = ("Veri", "İzin", "Kod", "Metin", "Sonuç")


def tablo_metni(tablo):
    satirlar = [BASLIKLAR] + [_satir(s) for s in tablo]
    boylar = [max(len(s[i]) for s in satirlar) for i in range(5)]
    return "\n".join("  ".join(h.ljust(b) for h, b in zip(s, boylar)).rstrip() for s in satirlar)


def metin(uygulama, bulgular, tablo=()):
    satirlar = [f"Uygulama: {uygulama.paket}", f"Bulgu sayısı: {len(bulgular)}", ""]
    if tablo:
        satirlar += [tablo_metni(tablo), ""]
    for b in bulgular:
        satirlar += [f"[{b.onem.etiket}] {b.baslik}", f"    Kanıt: {b.kanit}",
                     f"    Öneri: {b.oneri}"]
        if ilgili_madde(b.kod):
            satirlar.append(f"    İlgili ISO 27001 maddesi: {ilgili_madde(b.kod)}")
        satirlar.append("")
    return "\n".join(satirlar + [UYARI])


def json_rapor(uygulama, bulgular, tablo=()):
    return json.dumps({
        "paket": uygulama.paket, "izinler": sorted(uygulama.izinler),
        "ozet": [dict(zip(("veri", "izin", "kod", "metin", "sonuc"), _satir(s))) for s in tablo],
        "bulgular": [{"kod": b.kod, "onem": b.onem.etiket, "baslik": b.baslik,
                      "kanit": b.kanit, "oneri": b.oneri,
                      "iso_27001": ilgili_madde(b.kod)} for b in bulgular],
        "uyari": UYARI}, ensure_ascii=False, indent=2)


SONUC_RENGI = {"Uyumlu": "UYUMLU", "Metinde eksik": "ORTA", "Kısmen eksik": "ORTA",
               "Çelişki": "YUKSEK", "İzin yok": "BILGI"}
STIL = """
body{font:16px/1.5 system-ui,sans-serif;max-width:820px;margin:40px auto;padding:0 20px;
color:#1d2529;background:#fff}
h1{font-size:26px;margin-bottom:4px}
article{border-top:1px solid #d5dbde;padding:16px 0}
h2{font-size:17px;margin:4px 0}
p{margin:4px 0}
.tablo{overflow-x:auto;margin:20px 0 28px}
table{border-collapse:collapse;width:100%}
th,td{text-align:left;padding:8px 14px 8px 0;border-bottom:1px solid #d5dbde}
th{font-size:14px;color:#56636a}
.UYUMLU{color:#1f6b3a}
.onem{font-size:13px;font-weight:700}
.YUKSEK{color:#a8201a}.ORTA{color:#8a5300}.DUSUK{color:#28607d}.BILGI{color:#56636a}
footer{border-top:1px solid #d5dbde;padding-top:16px;color:#56636a;font-size:14px}
"""


def _iso_html(kod):
    madde = ilgili_madde(kod)
    return f"<p><strong>İlgili ISO 27001 maddesi:</strong> {escape(madde)}</p>" if madde else ""


def html(uygulama, bulgular, tablo=()):
    # APK ve metin güvenilmeyen girdidir; her değer kaçışlanır.
    govde = "".join(
        f'<article><span class="onem {b.onem.name}">{b.onem.etiket}</span>'
        f"<h2>{escape(b.baslik)}</h2><p>{escape(b.kanit)}</p>"
        f"<p><strong>Öneri:</strong> {escape(b.oneri)}</p>{_iso_html(b.kod)}</article>" for b in bulgular)
    ozet = ""
    if tablo:
        basliklar = "".join(f"<th>{b}</th>" for b in BASLIKLAR)
        satirlar = "".join(
            "<tr>" + "".join(f"<td>{escape(h)}</td>" for h in _satir(s)[:4])
            + f'<td class="{SONUC_RENGI[s.sonuc]}"><strong>{escape(s.sonuc)}</strong></td></tr>'
            for s in tablo)
        ozet = (f'<div class="tablo"><table><thead><tr>{basliklar}</tr></thead>'
                f"<tbody>{satirlar}</tbody></table></div>")
    return (f'<!DOCTYPE html><html lang="tr"><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width">'
            f"<title>KVKK Mercek: {escape(uygulama.paket)}</title><style>{STIL}</style>"
            f"<h1>{escape(uygulama.paket)}</h1><p>{len(bulgular)} bulgu</p>{ozet}{govde}"
            f"<footer>{escape(UYARI)}</footer></html>")
