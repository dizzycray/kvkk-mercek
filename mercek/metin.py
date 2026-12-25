"""Türkçe aydınlatma metnini yorumlar.

Asıl zorluk olumsuzluktur: "konumunuzu topluyoruz" ile "konumunuzu toplamıyoruz"
aynı anahtar kelimeyi içerir. Türkçede olumsuzluk fiilin içinde (-ma/-me) olduğu
için ayrı bir "değil" kelimesi aramak yetmez.
"""
import re
import unicodedata
from enum import Enum
from html.parser import HTMLParser


class Beyan(Enum):
    YOK = "metinde geçmiyor"
    VAR = "beyan edilmiş"
    INKAR = "toplanmadığı söylenmiş"


# "işlemekteyiz" (olumlu) ile "işlememekteyiz" (olumsuz) ayrımına dikkat.
OLUMSUZ_FIIL = re.compile(
    r"\b(?:topla|işle|eriş|kullan|iste|kaydet|kaydedil|sakla|al|et|edil)"
    r"(?:n|ın|in|ıl|il|nıl|nil)?"
    r"m(?:[ıiuü]yor|[ae]z|[ae]y[ıi]z|[ae]m[ae]k|[ae]y[ae]c[ae][kğ]|[ae]d[ıi]ğ[ıi]m[ıi]z)"
    r"|\beriş\w* yok|\bsöz konusu değil")
# "Rızanız olmadan toplamayız" veya "reklam amacıyla kullanmayız" tam inkâr değildir.
KOSUL = re.compile(r"\bolmadan\b|\bolmaksızın\b|\bolmadıkça\b|\bdışında\b|\bharicinde\b"
                   r"|\bsürece\b|\bama[cç]\w*|\bizinsiz\b")
MADDE = re.compile(r"\s*(?:[-*•–·▪]|\d{1,2}[.)]|[a-zçğıöşü]\))\s+")
BAGLAC = re.compile(r"\b(?:ancak|fakat|ama|lakin)\b")
CEKIMLI_FIIL_VE_VIRGUL = re.compile(
    r"(?<=[a-zçğıöşü])(?:(?<=yoruz)|(?<=[ae]r[ıi]z)|(?<=[ıiuü]r[ıiuü]z)|(?<=[ae]y[ıi]z)"
    r"|(?<=m[ae]z)|(?<=[dt][ıiuü]r)), ")


_FIIL = "collect|access|use|process|read|store|request|track|record|gather|obtain|receive|save|log|keep"
_FIIL_3 = "collected|accessed|used|processed|read|stored|requested|tracked|recorded|gathered|obtained|saved|logged|kept"
OLUMSUZ_EN = re.compile(
    rf"\b(?:(?:do|does|did|will|can) not|dont|doesnt|didnt|wont|cannot|cant|never)(?: \w+){{0,3}}? (?:{_FIIL})\b"
    rf"|\b(?:(?:is|are) (?:not|never)|isnt|arent)(?: \w+)? (?:{_FIIL_3})\b"
    rf"|\bno (?:\w+ ){{1,4}}(?:is|are) (?:{_FIIL_3})\b")
KOSUL_EN = re.compile(r"\bwithout (?:\w+ ){0,3}(?:consent|permission)|\bunless\b|\bexcept\b"
                      r"|\bother than\b|\bonly if\b|\bfor (?!any\b)|\bto (?:serve|target|show|advertise)")
YAN_CUMLE_EN = re.compile(r"\b(?:but|however|although|though)\b|, (?:and )?(?=(?:we|you|it|our)\b)")
_SIK_TR = re.compile(r"\b(?:ve|bir|için|ile|veya|bu|olarak)\b")
_SIK_EN = re.compile(r"\b(?:the|and|of|to|your|we|or)\b")


def dil_bul(metin: str) -> str:
    """Sık geçen kelimelere bakarak "tr" veya "en" döndürür."""
    kucuk = metin.lower()
    return "en" if len(_SIK_EN.findall(kucuk)) > len(_SIK_TR.findall(kucuk)) else "tr"


def sadelestir(metin: str, dil: str = "tr") -> str:
    metin = unicodedata.normalize("NFC", metin)
    if dil == "tr":
        metin = metin.replace("İ", "i").replace("I", "ı")
    metin = metin.lower()
    return re.sub(r"['’‘`]", "", metin)


def listeleri_ac(metin: str) -> str:
    """Liste başlığını her maddeye ekler.

    "Şunları toplamıyoruz:" başlığındaki olumsuzluk altındaki maddeler için de geçerlidir.
    """
    satirlar, baslik = [], ""
    for satir in metin.splitlines():
        madde = MADDE.match(satir)
        if madde and baslik:
            satir = f"{satir[madde.end():].rstrip(' .;,')} {baslik}."
        elif satir.strip():
            govde = satir.strip()
            baslik = re.split(r"[.!?;]", govde[:-1])[-1].strip() if govde.endswith(":") else ""
        satirlar.append(satir)
    return "\n".join(satirlar)


def cumleler(metin: str, dil: str = "tr") -> list[str]:
    # PDF'ten kopyalanan metinde satır ortasından bölünmüş cümleleri birleştir.
    metin = re.sub(r"(?<=[^\s.:;!?])[ \t]*\r?\n[ \t]*(?=[a-zçğıöşü])", " ", metin)
    metin = listeleri_ac(metin)
    parcalar = []
    for cumle in re.split(r"[.!?;\n]+", sadelestir(metin, dil)):
        if dil == "en":
            parcalar += YAN_CUMLE_EN.split(cumle)
            continue
        for yan in BAGLAC.split(cumle):
            parcalar += CEKIMLI_FIIL_VE_VIRGUL.split(yan)
    return [re.sub(r"\s+", " ", p).strip() for p in parcalar if p.strip()]


def beyan_bul(metin: str, kalip: str, dil: str = "tr") -> tuple[Beyan, str]:
    """Veri türü için beyan durumunu ve dayanak cümleyi döndürür.

    Metin hem beyan hem inkâr içeriyorsa inkâr öne çıkar; bu, incelenmesi
    gereken bir tutarsızlıktır.
    """
    olumsuz, kosul = (OLUMSUZ_EN, KOSUL_EN) if dil == "en" else (OLUMSUZ_FIIL, KOSUL)
    beyan = (Beyan.YOK, "")
    for cumle in cumleler(metin, dil):
        if not re.search(kalip, cumle):
            continue
        if olumsuz.search(cumle) and not kosul.search(cumle):
            return Beyan.INKAR, cumle
        if beyan[0] is Beyan.YOK:
            beyan = (Beyan.VAR, cumle)
    return beyan


def geciyor(metin: str, kalip: str, dil: str = "tr") -> bool:
    return re.search(kalip, sadelestir(metin, dil)) is not None


class _HtmlMetni(HTMLParser):
    BLOKLAR = {"p", "li", "br", "div", "tr", "td", "h1", "h2", "h3", "h4", "h5", "h6"}

    def __init__(self):
        super().__init__()
        self.parcalar, self.gizli = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.gizli += 1
        elif tag in self.BLOKLAR:
            self.parcalar.append("\n\n- " if tag == "li" else "\n\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.gizli = max(0, self.gizli - 1)
        elif tag in self.BLOKLAR:
            self.parcalar.append("\n\n")

    def handle_data(self, data):
        if not self.gizli:
            self.parcalar.append(re.sub(r"\s+", " ", data))


def html_metni(kaynak: str) -> str:
    ayristirici = _HtmlMetni()
    ayristirici.feed(kaynak)
    ayristirici.close()
    return "".join(ayristirici.parcalar)
