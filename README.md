# Network Programming Projects

Ağ programlama dersi kapsamında Python ile geliştirilmiş temel protokol ve soket uygulamaları.

## Kurulum

Gereksinim: Python 3.10+

```bash

pip install -r requirements.txt

```

## Projeler

**1.dns/** 

Root sunucudan başlayarak iteratif alan adı çözümleyen (hosts ve TTL önbellek destekli) DNS resolver.

Çalıştırma: 

```bash

python3 dns/resolver.py

```

**2.ftp/**  

Çoklu istemci , pasif mod , dosya indirme ve yükleme  destekli FTP sunucu ve CLI istemci.

Çalıştırma: 

```bash 

python3 ftp/server.py ve python3 ftp/client.py

```

**3.http/**  

WebSocket tabanlı çok oyunculu sayı tahmin oyunu sunucusu ve HTML istemcisi.

Çalıştırma: 

```bash

python3 http/server.py ardından http/client.html dosyasını tarayıcıda açın.

```

**4.mail/** 

SMTP ile ekli e-posta gönderimi, POP3 ile indirme/SQLite kaydı ve IMAP ile üstveri sorgulama yapan terminal istemcisi.

Kurulum: mail/.env.example dosyasını mail/.env olarak kopyalayıp hesap bilgilerinizi girin.

Çalıştırma: 

```bash

cd mail && python3 main.py

```

**5.socket/**  

Ham TCP/UDP soket uygulamaları:

intro/: Temel TCP istemci-sunucu mesajlaşma.

mastermind/: TCP üzerinden sıra tabanlı 2 oyunculu sayı tahmin oyunu.

2b_message/: TCP ve UDP paket kaybı / performans karşılaştırma testi.