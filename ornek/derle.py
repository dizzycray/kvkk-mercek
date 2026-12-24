"""Örnek APK'yı Android SDK ile üretir: py ornek/derle.py

Gerçek SDK'ları indirmemek için yalnızca aynı paket adını taşıyan boş sınıflar derlenir.
APK imzasızdır; telefona kurulmaz, sadece analiz edilir.
"""
import os
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

BURASI = Path(__file__).parent
SDK = Path(os.environ.get("ANDROID_HOME") or Path(os.environ["LOCALAPPDATA"]) / "Android/Sdk")
SINIFLAR = {"com.google.firebase.analytics": "FirebaseAnalytics", "com.facebook": "FacebookSdk"}
# Rehberi okuyan bir sınıf: "kodda iz var" bulgusunu göstermek için.
REHBER = """package com.ornek.kampusyemek;
public class Rehber {
    public static android.database.Cursor oku(android.content.ContentResolver c) {
        return android.provider.ContactsContract.Contacts.getLookupUri(c, null) == null
            ? null : c.query(null, null, null, null, null);
    }
}"""


def calistir(*komut):
    subprocess.run([str(k) for k in komut], check=True)


araclar = sorted((SDK / "build-tools").iterdir())[-1]
android_jar = sorted((SDK / "platforms").iterdir())[-1] / "android.jar"
with tempfile.TemporaryDirectory() as gecici:
    g = Path(gecici)
    shutil.copy(BURASI / "AndroidManifest.xml", g)
    javalar = []
    for paket, sinif in SINIFLAR.items():
        dosya = g / "src" / paket.replace(".", "/") / f"{sinif}.java"
        dosya.parent.mkdir(parents=True)
        dosya.write_text(f"package {paket}; public class {sinif} {{}}")
        javalar.append(dosya)
    rehber = g / "src" / "Rehber.java"
    rehber.write_text(REHBER)
    javalar.append(rehber)
    calistir("javac", "-source", "17", "-target", "17", "-Xlint:-options", "-cp", android_jar, "-d", g / "cls", *javalar)
    calistir("java", "-cp", araclar / "lib" / "d8.jar", "com.android.tools.r8.D8",
             "--min-api", "26", "--lib", android_jar, "--output", g, *(g / "cls").rglob("*.class"))
    calistir(araclar / "aapt2", "link", "--manifest", g / "AndroidManifest.xml",
             "-I", android_jar, "-o", g / "ornek.apk")
    with zipfile.ZipFile(g / "ornek.apk", "a", zipfile.ZIP_DEFLATED) as z:
        z.write(g / "classes.dex", "classes.dex")
    shutil.copy(g / "ornek.apk", BURASI / "ornek.apk")
print("Hazır:", BURASI / "ornek.apk")
