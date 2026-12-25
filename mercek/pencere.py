"""Pencereli arayüz: dosyaları seç, karşılaştır, HTML raporu aç."""
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from . import rapor
from .apk import ApkHatasi
from .iso import ilgili_madde

YASA_SECENEKLERI = {"Yasa: metnin diline göre": None, "KVKK": "kvkk", "GDPR": "gdpr"}
RENKLER = {"YUKSEK": "#a8201a", "ORTA": "#8a5300", "DUSUK": "#28607d", "BILGI": "#56636a"}


class Pencere(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("KVKK Mercek")
        self.geometry("860x620")
        self.minsize(560, 420)
        self.apk_yolu, self.metin_yolu = tk.StringVar(), tk.StringVar()
        self.sonuc = None

        ust = ttk.Frame(self, padding=16)
        ust.pack(fill="x")
        ust.columnconfigure(1, weight=1)
        self._secici(ust, 0, "Uygulama", self.apk_yolu,
                     [("Android paketi", "*.apk *.xapk *.apks *.apkm")])
        self._secici(ust, 1, "Aydınlatma metni", self.metin_yolu,
                     [("Metin veya HTML", "*.txt *.html *.htm")])
        dugmeler = ttk.Frame(ust)
        dugmeler.grid(row=2, column=1, sticky="w", pady=(10, 0))
        ttk.Button(dugmeler, text="Karşılaştır", command=self.karsilastir).pack(side="left")
        self.kaydet_dugmesi = ttk.Button(dugmeler, text="HTML rapor kaydet",
                                         command=self.kaydet, state="disabled")
        self.kaydet_dugmesi.pack(side="left", padx=8)
        self.yasa = ttk.Combobox(dugmeler, values=list(YASA_SECENEKLERI), state="readonly", width=22)
        self.yasa.current(0)
        self.yasa.pack(side="left")

        alt = ttk.Frame(self, padding=(16, 0, 16, 16))
        alt.pack(fill="both", expand=True)
        self.cikti = tk.Text(alt, wrap="word", font=("Segoe UI", 11), padx=14, pady=12,
                             relief="flat", state="disabled", background="#ffffff",
                             foreground="#1d2529")
        kaydirma = ttk.Scrollbar(alt, command=self.cikti.yview)
        self.cikti.configure(yscrollcommand=kaydirma.set)
        kaydirma.pack(side="right", fill="y")
        self.cikti.pack(side="left", fill="both", expand=True)
        for ad, renk in RENKLER.items():
            self.cikti.tag_configure(ad, foreground=renk, font=("Segoe UI", 9, "bold"))
        self.cikti.tag_configure("baslik", font=("Segoe UI", 12, "bold"))
        self.cikti.tag_configure("tablo", font=("Consolas", 10), wrap="none")
        self.cikti.tag_configure("soluk", foreground="#56636a")
        self._yaz([("Bir uygulama ve aydınlatma metni seçip Karşılaştır'a basın.", "soluk")])

    def _secici(self, ust, satir, etiket, degisken, turler):
        def sec():
            yol = filedialog.askopenfilename(title=etiket, filetypes=turler)
            if yol:
                degisken.set(yol)
        ttk.Label(ust, text=etiket).grid(row=satir, column=0, sticky="w", pady=4)
        ttk.Entry(ust, textvariable=degisken).grid(row=satir, column=1, sticky="ew", padx=10)
        ttk.Button(ust, text="Seç", command=sec).grid(row=satir, column=2)

    def _yaz(self, parcalar):
        self.cikti.configure(state="normal")
        self.cikti.delete("1.0", "end")
        for metin, stil in parcalar:
            self.cikti.insert("end", metin, stil)
        self.cikti.configure(state="disabled")

    def karsilastir(self):
        from .__main__ import incele
        if not self.apk_yolu.get() or not self.metin_yolu.get():
            messagebox.showinfo("Eksik dosya", "Önce iki dosyayı da seçin.", parent=self)
            return
        try:
            self.sonuc = incele(self.apk_yolu.get(), self.metin_yolu.get(),
                                YASA_SECENEKLERI[self.yasa.get()])
        except (OSError, UnicodeDecodeError, ApkHatasi) as hata:
            self.sonuc = None
            self.kaydet_dugmesi.configure(state="disabled")
            self._yaz([(f"Dosya okunamadı: {hata}", "YUKSEK")])
            return
        uygulama, bulgular, tablo = self.sonuc
        parcalar = [(f"{uygulama.paket}\n", "baslik"), (f"{len(bulgular)} bulgu\n\n", "soluk"),
                    (rapor.tablo_metni(tablo) + "\n\n", "tablo")]
        for b in bulgular:
            parcalar += [(f"{b.onem.etiket}\n", b.onem.name), (f"{b.baslik}\n", "baslik"),
                         (f"{b.kanit}\nÖneri: {b.oneri}\n", "")]
            if ilgili_madde(b.kod):
                parcalar.append((f"İlgili ISO 27001 maddesi: {ilgili_madde(b.kod)}\n", "soluk"))
            parcalar.append(("\n", ""))
        self._yaz(parcalar + [(rapor.UYARI, "soluk")])
        self.kaydet_dugmesi.configure(state="normal")

    def kaydet(self):
        yol = filedialog.asksaveasfilename(defaultextension=".html", initialfile="rapor.html",
                                           filetypes=[("HTML", "*.html")])
        if yol:
            try:
                Path(yol).write_text(rapor.html(*self.sonuc), encoding="utf-8")
            except OSError as hata:
                messagebox.showerror("Kaydedilemedi", str(hata), parent=self)
                return
            webbrowser.open(Path(yol).as_uri())


def ac():
    Pencere().mainloop()
