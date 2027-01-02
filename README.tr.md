# Tablet Deck

[English](README.md) | **Türkçe**

Eski ya da boşta duran tabletini bilgisayarın için dokunmatik bir kumanda paneline çevir. Bilgisayarda küçük bir Windows uygulaması çalışır, tablette sadece tarayıcı açarsın.

![Ana ekran](tr/gorseller/ana.png)

**▶ Videolu anlatım:** kurulum ve tüm özellikler 6 dakikada.

[![Tanıtım videosunu YouTube'da izle](screenshots/video.png)](https://youtu.be/RoGUBXAVtbE)

## İndir

**[TabletDeck-TR.exe dosyasını indir](https://github.com/dandiqprens-c/tablet-deck/releases/latest/download/TabletDeck-TR.exe)** ve çift tıkla. Python gerekmez.

Uygulama imzalı olmadığı için Windows "Bilgisayarınızı korudu" uyarısı gösterebilir. Dosyaya güveniyorsan **Ek bilgi**, ardından **Yine de çalıştır** de.

İndirdiğin dosyanın orijinal olduğunu kontrol etmek için indirme klasöründe PowerShell'de şunu çalıştır ve sonucu karşılaştır:

```
Get-FileHash .\TabletDeck-TR.exe -Algorithm SHA256
```

v1.2.1 için SHA-256: `0774c70a1529aa7675810111c6b649de25a5ba6cd0a20b85b5927497b7a4255b`

İmzasız `.exe` çalıştırmak istemiyorsan kodu inceleyip [kaynak koddan çalıştırabilirsin](#kurulum).

Sorun yaşarsan [Issues](https://github.com/dandiqprens-c/tablet-deck/issues) sayfasına yaz; PIN, QR kod veya IP adresi görünen ekran görüntüsü paylaşma.

## Neler yapıyor?

- **Kısayol düğmeleri:** uygulama, web sitesi, tuş kombinasyonu, hazır metin ve çoklu işlem
- **Ses:** ana ses, ses çıkışı seçimi, uygulama bazında ses, mikrofon aç/kapat
- **Ekranlar (v1.2.0 ile):** bağlı ekranları görme ve Windows'taki Win+P menüsü gibi mod değiştirme: sadece bilgisayar ekranı, yinele, uzat, sadece ikinci ekran
- **Bağlantı uyarısı (v1.2.1 ile):** bilgisayar uyursa veya ağdan koparsa son güncelleme saatini gösteren bir şerit çıkar, düğmeler bağlantı gelene kadar kapanır
- **Fare ve klavye:** tabletten touchpad ve yazı yazma
- **Dosya aktarımı:** tabletten bilgisayara, bilgisayardan tablete
- **Sistem bilgisi:** işlemci, ekran kartı, RAM, disk, ağ
- **Hızlı işlemler:** "patron geldi", zamanlı kapatma, karanlık mod, ekran kapatma, ekran görüntüsü, RAM temizleme
- **Ekstralar:** hava durumu, Steam oyunları, açık pencereler, Logitech G HUB pil durumu, HP OMEN performans ve fan modu

| Fare | Sistem |
|---|---|
| ![Fare](tr/gorseller/fare.png) | ![Sistem](tr/gorseller/sistem.png) |

| Düğmeler | Gönder |
|---|---|
| ![Düğmeler](tr/gorseller/dugmeler.png) | ![Gönder](tr/gorseller/gonder.png) |

| Ekran | Bağlantı uyarısı |
|---|---|
| ![Ekran](tr/gorseller/ekran.png) | ![Bağlantı uyarısı](tr/gorseller/baglanti.png) |

## Gereksinimler

- Windows bilgisayar (Python 3 yalnızca kaynak koddan çalıştıracaksan gerekir, `.exe` için gerekmez)
- Aynı ev ağında, tarayıcısı olan bir tablet veya telefon

## Kurulum

Türkçe sürüm `tr` klasöründedir:

```
cd tr
py -m pip install -r requirements.txt
py deck_modern.pyw
```

Tek dosyalık `.exe` istersen `tr\derle.bat` dosyasına çift tıkla; sonuç `tr\dist` klasörüne çıkar.

Uygulamanın gösterdiği QR kodu tabletle okut ya da adresi tarayıcıya yaz. Windows güvenlik duvarı sorarsa yalnızca **özel ağ** için izin ver.

## Ayarlar

- Düğmeler bilgisayardaki uygulamadan eklenip düzenlenir.
- Hava durumu şehri için uygulamanın yanına, içinde şehir adı yazan bir `sehir.txt` koy (varsayılan: İstanbul).

## İsteğe bağlı özellikler

- **Menüyü göster/gizle (v1.1.0 ile):** sol menüdeki **Düzenle**'ye dokun ve kullanmadıklarının (örneğin OMEN, Steam, Fan MAX) işaretini kaldır. Seçim tabletin tarayıcısında hatırlanır.
- **RAM temizle:** bilgisayarda ücretsiz [Microsoft PC Manager](https://pcmanager.microsoft.com/) kurulu olmalı. Düğme PC Manager'ı açıp **Geliştir** düğmesine basar; Tablet Deck belleği kendisi temizlemez. PC Manager yoksa düğmeyi **Düzenle** ile gizleyebilirsin.
- **İşlemci sıcaklığı:** [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/releases) açıkken ve web sunucusu çalışırken görünür (Options → Remote Web Server → Run, port 8085). Sıcaklık gelmiyorsa yönetici olarak çalıştır. Kurmazsan diğer her şey çalışmaya devam eder.
- **Ekran kartı kullanımı ve sıcaklığı:** yalnızca NVIDIA kartlarda görünür.
- **Logitech G HUB pil durumu:** G HUB açıkken çalışır; kapalıysa ya da yüklü değilse bu alan gizlenir. Başka marka cihazların pili gösterilmez.
- **HP OMEN modları:** yalnızca OMEN Gaming Hub kurulu bilgisayarlarda çalışır. Diğer bilgisayarlarda OMEN menüsü ve "Fan MAX" düğmesi işe yaramaz; **Düzenle** ile gizleyebilirsin.
- **Alternatif:** ASUS Armoury Crate, Lenovo Vantage veya MSI Center gibi uygulamaları açmak için **Program aç** türünde bir düğme ekleyebilirsin. Bu yalnızca uygulamayı açar, modu kendisi değiştirmez.

## Güvenlik

Tablet Deck bilgisayarını uzaktan kontrol eder; fare, klavye, dosya aktarımı ve kapatma dahil.

- Yalnızca **güvendiğin ev ağında** kullan.
- Bağlantı PIN ile korunur ve art arda yanlış denemeler engellenir, ama trafik **şifresizdir** (HTTP).
- Modemden port yönlendirme yapma, internete açma.
- PIN'ini ve QR kodunu paylaşma.

## Bilinen sınırlar

- G HUB pil bilgisi, Logitech'in belgelemediği bir yerel bağlantıdan okunur; G HUB güncellemesiyle çalışmayabilir.
- OMEN özelliği yalnızca HP OMEN Gaming Hub kurulu bilgisayarlarda çalışır.

## Lisans

[MIT](LICENSE)
