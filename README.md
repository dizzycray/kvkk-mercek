# KVKK Mercek

Bir Android uygulamasının **yaptığı** ile KVKK aydınlatma metninin **söylediğini** karşılaştıran statik analiz aracı.

Örneğin metin "rehberinize erişmiyoruz" diyor ama APK `READ_CONTACTS` izni istiyorsa bunu çelişki olarak raporlar.

> **In English:** KVKK Mercek is a static analysis tool that compares what an Android app can do (permissions, bytecode, SDKs) with what its privacy notice says. It reads Turkish and English notices and looks for the items required by Article 10 of KVKK, the Turkish data protection law, or Article 13 of the GDPR. The interface and reports are in Turkish for now. Results are hints for review, not legal advice.

![KVKK Mercek penceresi: örnek uygulamada 7 bulgu](docs/pencere.png)

**Durum:** Geliştiriliyor. 12 gerçek uygulamada denendi, sonuçlar [aşağıda](#doğrulama).

## Kullanım

Python 3.10+ yeterlidir, ek paket gerekmez.

**Kurulum (isteğe bağlı):**

```
pip install git+https://github.com/dizzycray/kvkk-mercek
kvkk-mercek uygulama.apk aydinlatma.txt
```

Parametresiz `kvkk-mercek` pencereyi açar. Kurmadan kullanmak için depoyu indirip aşağıdaki yolları izleyebilirsin.

**Pencere:** `baslat.pyw` dosyasına çift tıkla, uygulamayı ve metni seç, Karşılaştır'a bas.

**Komut satırı:**

```
py -m mercek ornek/ornek.apk ornek/aydinlatma.txt --html rapor.html
```

Türkçe metin KVKK'ya, İngilizce metin GDPR'ye göre incelenir. Yasayı kendin seçmek için `--yasa kvkk` veya `--yasa gdpr` ekle. İngilizce örnek: `ornek/privacy_en.txt`.

`--json` makine tarafından okunur çıktı verir. `--esik yuksek`, yüksek önemde bulgu varsa 1 koduyla çıkar; CI hattında kullanılabilir.

## Neyi kontrol eder?

| Kod | Anlamı |
|---|---|
| `CELISKI` | Metin veriyi toplamadığını söylüyor, uygulama iznini istiyor |
| `BEYANSIZ` | İzin var, metinde hiç geçmiyor |
| `ARKA_PLAN` | Arka planda konum erişimi açıklanmamış |
| `SDK` | Analiz veya reklam SDK'sı metinde anılmıyor |
| `MD10` | KVKK md. 10'daki zorunlu unsurlardan biri bulunamadı |
| `GDPR13` | GDPR Art. 13'te istenen bilgilerden biri bulunamadı |
| `FAZLA_BEYAN` | Metinde var, uygulama izni istemiyor |

Bulguların yanında ilgili olabilecek ISO/IEC 27001:2022 Ek A maddesi de gösterilir (`iso.py`). Eşleştirme projenin kendi yorumudur, uygunluk değerlendirmesi değildir.

## Nasıl çalışır?

1. `axml.py` ikili `AndroidManifest.xml` dosyasını çözer.
2. `apk.py` izinleri ve DEX dosyalarındaki sınıf adlarını çıkarır. APK, XAPK, APKS ve APKM okur.
3. `metin.py` Türkçe metinde beyanı, inkârı ve koşullu ifadeyi ayırır ("işlemekteyiz" / "işlememekteyiz" / "rızanız olmadan işlemeyiz").
4. `kod.py` DEX bayt kodunu okuyup hassas Android sınıflarını kimin kullandığını bulur: uygulamanın kendisi mi, bir kütüphane mi?
5. `analiz.py` hepsini karşılaştırır ve her veri türü için izin, kod ve metni yan yana koyan özet tabloyu üretir, `rapor.py` sonucu yazar.

Veri türleri ve SDK listesi `kurallar.py` içindedir.

## Kuralların kaynağı

| Yasa | Bakılan madde | Resmi metin | Son kontrol |
|---|---|---|---|
| KVKK | md. 10 | [kvkk.gov.tr](https://www.kvkk.gov.tr/Icerik/6649/Personal-Data-Protection-Law) | 2026-12-25 |
| GDPR | Art. 13 | [EUR-Lex](https://eur-lex.europa.eu/eli/reg/2016/679/oj) | 2026-12-25 |

Kontrol edilen, madde numaraları ve istenen bilgilerdir. Bunları metinde arayan kalıplar projenin kendi yorumudur ve bir hukukçu tarafından incelenmemiştir.

## Sınırlar

- Hukuki görüş değildir. İzin istenmesi, verinin işlendiğini tek başına kanıtlamaz.
- "Kodda kullanan" bilgisi kodun var olduğunu gösterir, çalıştığını değil. Yansıma (reflection) ve yerel (C/C++) kod görülmez.
- GDPR denetimi yalnızca Art. 13'ün her metinde aranabilecek 7 bilgisine bakar. "Varsa" denilen bilgileri (veri koruma görevlisi, üçüncü ülkeye aktarım gibi) denetlemez.
- Metin analizi kurala dayalıdır; alışılmadık cümle yapılarını yanlış yorumlayabilir.
- Adı karıştırılmış (obfuscated) SDK'ları göremez.
- Ağ trafiğini incelemez. AAB desteklenmez.

## Doğrulama

Android emülatöründe ön yüklü gelen 12 gerçek uygulama (8–204 MB) kullanıldı:

- **İzinler:** 12 uygulamanın hepsinde Android SDK'nın `aapt2` aracıyla aynı sonuç.
- **Kodu kullanan sınıflar:** 3 uygulamada `dexdump` ile karşılaştırıldı, 402 eşleşmenin 402'si aynı.
- **Süre:** Uygulama başına 0,1–5,2 saniye.
- **Metin karşılaştırması:** İlk denemede izin ve SDK uyarılarının 13'ünden 9'u yanlış alarmdı. Nedenleri düzeltildi ve teste eklendi, 4 uyarı kaldı. Aynı uygulamalar kuralları düzeltmek için de kullanıldığından bu bağımsız bir doğruluk ölçümü değildir.

Ayrıca mağazada yayımlanan, 5 parçalı bir uygulama kendi Türkçe aydınlatma metniyle karşılaştırıldı. İlk sonuçtaki 6 SDK uyarısından 3'ü yanlıştı: SDK'lar pakette yoktu, izin yönetimi kütüphanesi yalnızca adlarına başvuruyordu. Araç artık SDK'nın kodunu pakette arıyor.

İngilizce desteği için aynı şirketin gizlilik politikasının Türkçe ve İngilizce sürümleri karşılaştırıldı: 11 veri türünün 11'inde aynı sonuç, 12 uygulamanın 12'sinde aynı izin ve SDK bulguları çıktı. Ayrıca 4 farklı İngilizce politikada yalnızca metin analizi denendi. Bu metinler kalıpları düzeltmek için de kullanıldı.

### Bağımsız ölçüm

Henüz yapılmadı. Aracı hazır: geliştirmede hiç kullanılmamış metinler bir klasöre konur, programın cevabına bakmadan elle etiketlenir, sonra kaçırma ve yanlış eşleşme oranları ölçülür.

```
py -m mercek.olcum hazirla metinler etiketler.csv
py -m mercek.olcum olc metinler etiketler.csv
```

## Test

```
py -m unittest
```

`ornek/` içindeki uygulama ve metin kurgusaldır. Örnek APK `py ornek/derle.py` ile yeniden üretilebilir (Android SDK ve JDK gerekir).

## Lisans

[MIT](LICENSE)
