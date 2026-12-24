# KVKK Mercek

Bir Android uygulamasının **yaptığı** ile KVKK aydınlatma metninin **söylediğini** karşılaştıran statik analiz aracı.

Örneğin metin "rehberinize erişmiyoruz" diyor ama APK `READ_CONTACTS` izni istiyorsa bunu çelişki olarak raporlar.

![KVKK Mercek penceresi: örnek uygulamada 7 bulgu](docs/pencere.png)

**Durum:** Geliştiriliyor. Örnek uygulama ve gerçek aydınlatma metinleriyle denendi; yayımlanmış uygulamalarla uçtan uca deneme sürüyor.

## Kullanım

Python 3.10+ yeterlidir, ek paket gerekmez.

**Pencere:** `baslat.pyw` dosyasına çift tıkla, uygulamayı ve metni seç, Karşılaştır'a bas.

**Komut satırı:**

```
py -m mercek ornek/ornek.apk ornek/aydinlatma.txt --html rapor.html
```

`--json` makine tarafından okunur çıktı verir. `--esik yuksek`, yüksek önemde bulgu varsa 1 koduyla çıkar; CI hattında kullanılabilir.

## Neyi kontrol eder?

| Kod | Anlamı |
|---|---|
| `CELISKI` | Metin veriyi toplamadığını söylüyor, uygulama iznini istiyor |
| `BEYANSIZ` | İzin var, metinde hiç geçmiyor |
| `ARKA_PLAN` | Arka planda konum erişimi açıklanmamış |
| `SDK` | Analiz veya reklam SDK'sı metinde anılmıyor |
| `MD10` | KVKK md. 10'daki zorunlu unsurlardan biri bulunamadı |
| `FAZLA_BEYAN` | Metinde var, uygulama izni istemiyor |

## Nasıl çalışır?

1. `axml.py` ikili `AndroidManifest.xml` dosyasını çözer.
2. `apk.py` izinleri ve DEX dosyalarındaki sınıf adlarını çıkarır. APK, XAPK, APKS ve APKM okur.
3. `metin.py` Türkçe metinde beyanı, inkârı ve koşullu ifadeyi ayırır ("işlemekteyiz" / "işlememekteyiz" / "rızanız olmadan işlemeyiz").
4. `analiz.py` ikisini karşılaştırır, izinle ilgili Android sınıflarının kodda geçip geçmediğine bakar, `rapor.py` sonucu yazar.

Veri türleri ve SDK listesi `kurallar.py` içindedir.

## Sınırlar

- Hukuki görüş değildir. İzin istenmesi, verinin işlendiğini tek başına kanıtlamaz.
- "Kodda iz var" ifadesi sınıfın kodda geçtiğini söyler, çalıştığını değil. Kütüphaneler de bu izi bırakabilir.
- Metin analizi kurala dayalıdır; alışılmadık cümle yapılarını yanlış yorumlayabilir.
- Adı karıştırılmış (obfuscated) SDK'ları göremez.
- Ağ trafiğini incelemez. AAB desteklenmez.

## Test

```
py -m unittest
```

`ornek/` içindeki uygulama ve metin kurgusaldır. Örnek APK `py ornek/derle.py` ile yeniden üretilebilir (Android SDK ve JDK gerekir).
