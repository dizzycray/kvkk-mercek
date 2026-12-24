"""Bulguları metin, JSON ve HTML olarak yazar."""
import json
from html import escape

UYARI = ("Bu rapor otomatik bir ön incelemedir, hukuki görüş değildir. İzin istenmesi, "
         "verinin gerçekten işlendiğini tek başına kanıtlamaz.")


def metin(uygulama, bulgular):
    satirlar = [f"Uygulama: {uygulama.paket}", f"Bulgu sayısı: {len(bulgular)}", ""]
    for b in bulgular:
        satirlar += [f"[{b.onem.etiket}] {b.baslik}", f"    Kanıt: {b.kanit}",
                     f"    Öneri: {b.oneri}", ""]
    return "\n".join(satirlar + [UYARI])


def json_rapor(uygulama, bulgular):
    return json.dumps({
        "paket": uygulama.paket, "izinler": sorted(uygulama.izinler),
        "bulgular": [{"kod": b.kod, "onem": b.onem.etiket, "baslik": b.baslik,
                      "kanit": b.kanit, "oneri": b.oneri} for b in bulgular],
        "uyari": UYARI}, ensure_ascii=False, indent=2)


STIL = """
body{font:16px/1.5 system-ui,sans-serif;max-width:820px;margin:40px auto;padding:0 20px;
color:#1d2529;background:#fff}
h1{font-size:26px;margin-bottom:4px}
article{border-top:1px solid #d5dbde;padding:16px 0}
h2{font-size:17px;margin:4px 0}
p{margin:4px 0}
.onem{font-size:13px;font-weight:700}
.YUKSEK{color:#a8201a}.ORTA{color:#8a5300}.DUSUK{color:#28607d}.BILGI{color:#56636a}
footer{border-top:1px solid #d5dbde;padding-top:16px;color:#56636a;font-size:14px}
"""


def html(uygulama, bulgular):
    # APK ve metin güvenilmeyen girdidir; her değer kaçışlanır.
    govde = "".join(
        f'<article><span class="onem {b.onem.name}">{b.onem.etiket}</span>'
        f"<h2>{escape(b.baslik)}</h2><p>{escape(b.kanit)}</p>"
        f"<p><strong>Öneri:</strong> {escape(b.oneri)}</p></article>" for b in bulgular)
    return (f'<!DOCTYPE html><html lang="tr"><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width">'
            f"<title>KVKK Mercek: {escape(uygulama.paket)}</title><style>{STIL}</style>"
            f"<h1>{escape(uygulama.paket)}</h1><p>{len(bulgular)} bulgu</p>{govde}"
            f"<footer>{escape(UYARI)}</footer></html>")
