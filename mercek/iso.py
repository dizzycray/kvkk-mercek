"""Bulguların ilgili olduğu ISO/IEC 27001:2022 Ek A maddeleri.

Bu bir uygunluk değerlendirmesi değildir; yalnızca okuyucuya nereye bakacağını söyler.
"""

ISO_MADDELERI = {
    "CELISKI": "A.5.34 Mahremiyet ve kişisel verilerin korunması",
    "BEYANSIZ": "A.5.34 Mahremiyet ve kişisel verilerin korunması",
    "ARKA_PLAN": "A.5.34 Mahremiyet ve kişisel verilerin korunması",
    "MD10": "A.5.31 Yasal, düzenleyici ve sözleşmesel gereklilikler",
    "GDPR13": "A.5.31 Yasal, düzenleyici ve sözleşmesel gereklilikler",
    "SDK": "A.5.19 Tedarikçi ilişkilerinde bilgi güvenliği",
}

def ilgili_madde(kod: str) -> str:
    """Bulgu kodunun ISO maddesini döndürür; eşleşme yoksa boş metin."""
    return ISO_MADDELERI.get(kod, "")
